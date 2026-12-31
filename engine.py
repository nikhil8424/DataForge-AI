from clean import *
from gateway import Paused
from langgraph.graph import StateGraph, START, END
from decimal import Decimal


def detect(rows, cfg):
    issues = []
    seen = {}
    numeric = {}
    rules = cfg["rules"]
    for n, row in enumerate(rows):
        for f, raw in row.items():
            v = raw.strip()

            def flag(reason, new="", conf=0, merge=None):
                issues.append(
                    dict(
                        row=n,
                        field=f,
                        old=raw,
                        new=new,
                        reason=reason,
                        confidence=conf,
                        merge=merge,
                        sensitive=f in rules["financial"] or merge is not None,
                        decision="Pending",
                    )
                )

            if not v:
                flag("Missing · needs review")
            elif f in rules["positive"]:
                match = re.fullmatch(
                    r"(?:inr\s*|₹\s*)?(\d+(?:\.\d+)?)\s*(k|quintals?|kg)?",
                    v.replace(",", ""),
                    re.I,
                )
                if not match or (
                    f in rules["financial"]
                    and (match[2] or "").lower() not in ["", "k"]
                ):
                    flag("Invalid number or unit · needs review")
                    continue
                unit = (match[2] or "").lower()
                number = Decimal(match[1]) * (
                    1000 if unit == "k" else 100 if unit.startswith("quintal") else 1
                )
                if number > 10**15 or (not number and f in rules["financial"]):
                    flag("Impossible amount · needs review")
                else:
                    numeric.setdefault(f, []).append((n, float(number)))
                    if raw != str(number):
                        flag(
                            "Convert to kg" if f == "quantity" else "Normalize number",
                            str(number),
                            0.99,
                        )
            elif f == "email":
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
                    flag("Invalid email · needs review")
                elif v.lower() in seen:
                    first = seen[v.lower()]
                    flag(
                        f"Duplicate email · merge into row {first + 1}", v, 0.99, first
                    )
                else:
                    seen[v.lower()] = n
                    if raw != v.lower():
                        flag("Normalize email", v.lower(), 1)
            elif raw != v:
                flag("Trim spaces", v, 1)
            elif f == "product" and re.search(r"\b(iphn|blk)\b", v, re.I):
                flag("Product abbreviation · needs review")
    for f, pairs in numeric.items():
        if len(pairs) < 8:
            continue
        series = pd.Series([v for _, v in pairs])
        lo, hi = series.quantile([0.25, 0.75])
        for i, v in pairs:
            if not lo - 1.5 * (hi - lo) <= v <= hi + 1.5 * (hi - lo):
                issues.append(
                    dict(
                        row=i,
                        field=f,
                        old=rows[i][f],
                        new="",
                        reason="Statistical outlier · needs review",
                        confidence=0,
                        merge=None,
                        sensitive=True,
                        decision="Pending",
                    )
                )
    return issues


from privacy import masked,protect,restore,personal
from collections import defaultdict,Counter

def mapping_ai(s,r):
    headers=list(r["stats"])
    names={row[h] for row in r["rows"][:3] for h in headers if personal.search(h)}
    columns={}
    for i,h in enumerate(headers):
        match=r["mapping"][h]
        field=match["value"] if match["confidence"]>=.9 and not personal.search(h) else ""
        columns[str(i)]=dict(header=safe_header(h),examples=[protect(row[h],field,names)[0] for row in r["rows"][:3]],**r["stats"][h])
    for d in decide(s,"Schema",dict(fields=r["fields"],columns=columns),r["mode"]):
        if d.key.isdigit() and int(d.key)<len(headers) and d.value in r["fields"]:
            h=headers[int(d.key)]
            if r["mapping"][h]["confidence"]<1:r["mapping"][h]=d.model_dump()

def enrich(s,r,agent):
    groups=defaultdict(list)
    rows=r["rows"]
    names={row.get("name","") for row in rows}
    known={(x["row"],x["field"]):x for x in r["issues"]}
    if agent=="Semantic Cleaning":
        for i,row in enumerate(rows):
            for f in ("product","category","address","city","supplier","company","warehouse","role","course","stage","status"):
                old=row.get(f,"")
                if not old.strip() or old.strip().casefold() in {"n/a","null","-","na"}:continue
                prior=known.get((i,f))
                if prior and prior.get("new"):continue
                if len(old)>200:continue
                val,tokens=protect(old,f,names)
                groups[(f,val)].append((i,tokens))
    elif agent=="Anomaly":
        for f in domains[r["domain"]]["rules"]["positive"]:
            pairs=[]
            for i,row in enumerate(rows):
                item=known.get((i,f),{})
                raw=item.get("new") or row.get(f,"")
                try:v=float(raw)
                except ValueError:continue
                if abs(v)<1e15:pairs.append((i,v))
            if len(pairs)<3:continue
            series=pd.Series([v for i,v in pairs])
            mid=float(series.median())
            q1,q3=map(float,series.quantile([.25,.75]))
            for i,v in pairs:
                if v>q3+1.5*(q3-q1) or v<q1-1.5*(q3-q1) or (mid>0 and v>=3*mid):
                    groups[(f,v,mid,q1,q3)].append((i,{}))
    elif agent=="Duplicate Matching":
        for x in r["issues"]:
            if x["merge"] is None:continue
            a,b=rows[x["row"]],rows[x["merge"]]
            groups[(x["field"],round(fuzz.ratio(a.get("name",""),b.get("name",""))),bool(a.get("email")) and a.get("email")==b.get("email"),bool(a.get("phone")) and a.get("phone")==b.get("phone"))].append((x["row"],{}))
    elif agent=="Fix Planner":
        if r["mode"]!="High Accuracy":return
        for x in r["issues"]:
            if x.get("type")=="Text" and x["field"]!="address":
                groups[(x["field"],protect(x["old"],x["field"],names)[0],protect(x["new"],x["field"],names)[0])].append((x["row"],{}))
    keys=list(groups)
    for start in range(0,len(keys),45):
        batch=keys[start:start+45]
        labels={"Anomaly":["field","value","median","normal_q1","normal_q3"],"Duplicate Matching":["field","name_similarity","same_email","same_phone"],"Fix Planner":["field","original","proposal"]}.get(agent,["field","text"])
        data={str(j):dict(zip(labels,k)) for j,k in enumerate(batch)}
        for d in decide(s,agent,dict(values=data),r["mode"]):
            if not d.key.isdigit() or int(d.key)>=len(batch):continue
            k=batch[int(d.key)]
            f=k[0]
            for i,tokens in groups[k]:
                x=known.get((i,f))
                old=rows[i][f]
                if agent in ["Semantic Cleaning","Fix Planner"]:
                    new=restore(d.value,tokens)
                    if not new.strip() or new==old or new.casefold() in {"none","null","unchanged","n/a"}:continue
                    if not x:
                        x=dict(row=i,field=f,old=old,sensitive=False,decision="Pending",merge=None)
                        known[i,f]=x
                        r["issues"].append(x)
                    x.update(type="Text",new=new,reason=d.reason,confidence=d.confidence)
                else:
                    if not x:
                        x=dict(row=i,field=f,old=old,sensitive=True,decision="Pending",merge=None,type="Anomaly",new="",reason="",confidence=0)
                        known[i,f]=x
                        r["issues"].append(x)
                    x["reason"]+=" · "+d.reason

def run_graph(s, r, job):
    nodes = ["Orchestrator"]
    if job == "schema":
        nodes += ["Schema"]
    if job == "analyze":
        nodes += [
            "Anomaly",
            "Semantic Cleaning",
            "Duplicate Matching",
            "Fix Planner",
            "Validator",
            "Reporter",
        ]
    if job == "script":
        nodes += ["Code Generator"] if r.get("repair") or r["mode"]=="High Accuracy" else ["Code Generator","Code Reviewer"]

    def process(name, state):
        if name in r.get("completed",[]):return {"done":name}
        if hasattr(s,"progress"):s.progress("Running "+name)
        if name == "Schema":
            mapping_ai(s, r)
        elif name == "Validator":
            r["found"]=len(r["issues"])
            r["score"] = quality(r["rows"], r["issues"])
        elif name == "Reporter":
            if r["issues"]:
                result = decide(
                    s,
                    name,
                    dict(
                        task="Summarize quality",
                        score=r["score"],
                        issues=dict(Counter(x.get("type",x["reason"].split(" · ")[0]) for x in r["issues"])),fixed=0,
                        schema=r["fields"],
                    ),
                    r["mode"],
                )
                r["report"] = " ".join(x.reason for x in result)
        elif name.startswith("Code"):
            from sandbox import generate

            generate(s, r, name)
        elif name != "Orchestrator":
            enrich(s, r, name)
        r.setdefault("completed",[]).append(name)
        if hasattr(s,"progress"):s.progress("Finished "+name)
        return {"done": name}

    graph = StateGraph(dict)
    prev = START
    for name in nodes:
        graph.add_node(name, lambda state, n=name: process(n, state))
        graph.add_edge(prev, name)
        prev = name
    graph.add_edge(prev, END)
    graph.compile().invoke({})
