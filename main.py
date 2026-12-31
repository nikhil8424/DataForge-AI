import hashlib, hmac, secrets, time
from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import JSONResponse
from db import *
app=FastAPI()
def require(ok,msg="Invalid input",status=400):
    if not ok:raise HTTPException(status,msg)
@app.middleware("http")
async def guard(req,call_next):
    if req.method!="GET" and req.headers.get("x-omni")!="1":
        return JSONResponse({"detail":"Missing request header"},403)
    response=await call_next(req)
    response.headers["Cache-Control"]="no-store"
    return response
def connection():
    with engine.begin() as conn:yield conn
def password(p,salt):
    return hashlib.pbkdf2_hmac("sha256",p.encode(),salt.encode(),600000).hex()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
class Store:
    def __init__(self,c,company):
        self.c,self.company=c,company
    def scope(self,kind):
        return and_(objects.c.company==self.company,objects.c.kind==kind)
    def save(self,kind,data,id=None):
        if id:
            require(self.c.execute(objects.update().where(self.scope(kind),objects.c.id==id).values(body=data)).rowcount,"Missing record",404)
        else:
            id=uid()
            self.c.execute(objects.insert().values(id=id,company=self.company,kind=kind,body=data,created=time.time()))
        return id
    def all(self,kind):
        return [dict(r.body,id=r.id,created=r.created) for r in self.c.execute(select(objects).where(self.scope(kind)).order_by(objects.c.created.desc()))]
    def get(self,kind,id,lock=False):
        q=select(objects.c.body).where(self.scope(kind),objects.c.id==id)
        data=self.c.scalar(q.with_for_update() if lock else q)
        require(data is not None,"Missing record",404)
        return data
    def profile(self,lock=False):return self.get("profile",self.company,lock)
def current(req:Request,c=Depends(connection)):
    company=c.scalar(select(sessions.c.company).where(sessions.c.token==digest(req.cookies.get("sid","")),sessions.c.expires>time.time()))
    require(company,"Sign in",401)
    return Store(c,company)
S=Depends(current)
@app.post("/api/auth/{action}")
def auth(action:str,d:dict,res:Response,req:Request,c=Depends(connection)):
    if action=="logout":
        c.execute(sessions.delete().where(sessions.c.token==digest(req.cookies.get("sid",""))))
        res.delete_cookie("sid")
        return {}
    email=str(d.get("email","")).strip().lower()
    p=str(d.get("password",""))
    require("@" in email and 8<=len(p)<=256,"Use an email and at least 8 password characters")
    if action=="signup":
        modules=d.get("modules",[])
        require(d.get("name","").strip() and modules and set(modules)<=set(["commerce","crm","supply"]),"Enter company and select modules")
        company=uid()
        try:c.execute(users.insert().values(email=email,secret=password(p,company),company=company))
        except exc.IntegrityError:raise HTTPException(409,"Email already registered")
        c.execute(objects.insert().values(company=company,id=company,kind="profile",created=time.time(),body=dict(name=d["name"],modules=modules,plan="Starter")))
    else:
        u=c.execute(select(users).where(users.c.email==email)).first()
        require(u and hmac.compare_digest(password(p,u.company),u.secret),"Invalid credentials",401)
        company=u.company
    token=secrets.token_urlsafe(40)
    c.execute(sessions.insert().values(company=company,token=digest(token),expires=time.time()+86400))
    res.set_cookie("sid",token,httponly=True,samesite="strict",max_age=86400)
    return Store(c,company).profile()
@app.get("/api/me")
def me(s=S):return s.profile()
from clean import *
from fastapi import UploadFile,Form
def catalog(s):
    modules=s.profile()["modules"]
    return {d:v["entities"] for d,v in domains.items() if d in modules or d not in ["commerce","crm","supply"]}
@app.get("/api/catalog")
def choices(s=S):return catalog(s)
def summary(r):
    return {k:v for k,v in r.items() if k in ["id","created","name","domain","entity","score","status","count","found","fixed","mode","estimate","error"]}
@app.get("/api/runs")
def runs(s=S):return list(map(summary,s.all("run")))
@app.get("/api/run/{id}")
def detail(id:str,s=S):
    r=s.get("run",id)
    return dict(r,rows=r["rows"][:10])
@app.post("/api/upload")
def upload(file:UploadFile,domain:str=Form(),entity:str=Form(),mode:str=Form("Rules only"),s=S):
    profile=s.profile(True)
    require(entity in catalog(s).get(domain,{}))
    raw=file.file.read(10000001)
    try:rows=parse(file.filename,raw)
    except Exception:raise HTTPException(400,"Use a nonempty CSV or Excel file under 10 MB with up to 100 columns")
    require(len(rows)+sum(r["count"] for r in s.all("run"))<=limits[profile["plan"]],"Plan record limit exceeded")
    fields=domains[domain]["entities"][entity]
    profile_data=stats(rows)
    score=round(100*(1-sum(x["missing"] for x in profile_data.values())/(len(rows)*len(profile_data))),1)
    source=s.save("source",dict(raw=base64.b64encode(raw).decode(),name=file.filename))
    r=dict(name=file.filename,domain=domain,entity=entity,fields=fields,source=source,mode=mode,rows=rows,count=len(rows),stats=profile_data,score=score,status="Mapping",mapping=mapping(rows[0],fields,domains[domain]),estimate=0 if mode=="Rules only" else (12 if mode=="High Accuracy" else 8))
    return dict(id=s.save("run",r))
@app.get("/api/original/{id}")
def original(id:str,s=S):
    src=s.get("source",s.get("run",id)["source"])
    return Response(base64.b64decode(src["raw"]),media_type="application/octet-stream")
from engine import *
from fastapi import BackgroundTasks
def work(company,id):
    with engine.begin() as conn:
        s=Store(conn,company)
        r=s.get("run",id,True)
        if r["status"]!="Queued":return
        try:
            run_graph(s,r,r["job"])
            r.update(status="Mapping" if r["job"]=="schema" else "Review",error="")
        except Paused as e:r.update(status="Paused",error=str(e))
        except Exception as e:r.update(status="Paused",error="Job failed: "+type(e).__name__)
        s.save("run",r,id)
def queue(s,r,id,job,tasks):
    r.update(status="Queued",job=job,error="")
    tasks.add_task(work,s.company,id)
@app.post("/api/action/{id}/{action}")
def change(id:str,action:str,d:dict,tasks:BackgroundTasks,s=S):
    r=s.get("run",id,True)
    status=r["status"]
    if action=="resume" and status in ["Paused","Queued"]:queue(s,r,id,r["job"],tasks)
    elif action=="local" and status=="Paused":
        r.update(status="Mapping" if r["job"]=="schema" else "Review",error="",mode="Rules only")
    elif action=="schema" and status=="Mapping":queue(s,r,id,"schema",tasks)
    elif action=="confirm" and status=="Mapping":
        m=d["mapping"]
        values=[v for v in m.values() if v]
        require(values and set(m)==set(r["mapping"]) and len(values)==len(set(values)) and set(values)<=set(r["fields"]),"Choose a distinct target for each mapped column")
        rows=mapped(r["rows"],m,r["fields"])
        issues=detect(rows,domains[r["domain"]])
        prior={(x["field"],x["old"]):x["new"] for x in reversed(s.all("approved:"+r["entity"]))}
        for i in issues:
            if (i["field"],i["old"]) in prior and i["old"] and not i["sensitive"]:
                i.update(new=prior[i["field"],i["old"]],confidence=1,reason="Previously approved")
        r.update(rows=rows,confirmed=m,issues=issues,found=len(issues),score=quality(rows,issues),status="Review")
        if r["mode"]!="Rules only" and issues:queue(s,r,id,"analyze",tasks)
    elif action=="decide" and status=="Review":
        for k,v in d.items():
            require(k.isdigit() and int(k)<len(r["issues"]))
            item=r["issues"][int(k)]
            require(v["decision"] in ["Approved","Rejected","Pending"])
            if len(d)>1:require(not item["sensitive"] and item["confidence"]>=.9 and v["new"]==item["new"])
            if v["decision"]=="Approved":require(str(v["new"]).strip() or item["merge"] is not None,"Provide a verified replacement first")
            item.update(decision=v["decision"],new=str(v["new"]))
    else:advanced(s,r,id,action,d,tasks)
    s.save("run",r,id)
    return summary(r)
def advanced(*args):raise HTTPException(409,"Unavailable action")
