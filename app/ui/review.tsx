import { useMemo, useState } from "react";
import { ArrowRight, Check, X } from "lucide-react";
import { Button } from "./button";
import { title } from "./format";
import { confirmAction } from "./dialog";

export function Review({ run, act }: any) {
  const [type, setType] = useState(""), [field, setField] = useState(""), [status, setStatus] = useState(""), [page, setPage] = useState(0);
  const all = useMemo(() => run.issues.map((x: any, i: number) => ({ ...x, i, type: x.type || (x.merge != null ? "Duplicate" : x.reason.split(" · ")[0]) })), [run]);
  const entries = useMemo(() => {
    const groups = new Map<string, any[]>();
    for (const x of all) {
      if ((type && type !== x.type) || (field && field !== x.field) || (status && status !== x.decision)) continue;
      const key = x.field + " · " + x.type;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key)!.push(x);
    }
    return Array.from(groups.entries()).flatMap(([key, items]) => items.map((x) => ({ key, items, x })));
  }, [all, type, field, status]);
  const start = Math.min(page * 25, Math.max(0, Math.floor((entries.length - 1) / 25) * 25));
  const batch = (xs: any[]) => act("decide", Object.fromEntries(xs.map((x) => [x.i, { decision: "Approved", new: x.new }])));
  const allowed = (x: any) => !/\[private\]|\[\[P\d+\]\]/i.test(x.new) && !x.sensitive && x.merge == null && x.decision === "Pending" && x.new;
  const high = entries.map((v: any) => v.x).filter((x: any) => allowed(x) && x.confidence >= 0.9);
  const decided = all.filter((x: any) => x.decision !== "Pending").length;
  const filter = (key: string, value: string, set: any, every: string) => (
    <select aria-label={key} value={value} onChange={(e) => { setPage(0); set(e.target.value); }}>
      <option value="">{every}</option>
      {Array.from(new Set<string>(all.map((x: any) => x[key]))).map((v) => <option key={v}>{v}</option>)}
    </select>
  );
  if (!all.length)
    return <section className="glass panel"><h2>No problems found</h2><p>Every value passed the checks. You can load this file as it is.</p></section>;
  return (
    <section className="glass panel">
      <div className="panel-head">
        <div>
          <h2>Review {all.length} {all.length === 1 ? "finding" : "findings"}</h2>
          <p>{decided} of {all.length} decided. Anything you leave undecided stays as it was.</p>
        </div>
        <Button disabled={!high.length} onClick={() => batch(high)}>Approve high confidence ({high.length})</Button>
      </div>
      <div className="meter" aria-hidden="true"><i style={{ width: (decided / all.length) * 100 + "%" }} /></div>
      {run.report && <p className="note">{run.report}</p>}
      <div className="filters">
        {filter("type", type, setType, "All problems")}
        {filter("field", field, setField, "All columns")}
        {filter("decision", status, setStatus, "All statuses")}
      </div>
      {!entries.length && <p className="empty">No findings match these filters.</p>}
      {entries.slice(start, start + 25).map(({ key, items, x }: any, j: number) => {
        const group = !j || key !== entries[start + j - 1].key;
        const safe = group ? items.filter(allowed) : [];
        const merge = x.merge != null;
        return (
          <div key={x.i}>
            {group && (
              <div className="group">
                <h3>{title(x.field)}: {x.type} <span>{items.length}</span></h3>
                {safe.length > 1 && <Button variant="outline" onClick={() => batch(safe)}>Approve group ({safe.length})</Button>}
              </div>
            )}
            <div className={"finding finding-" + x.decision.toLowerCase()}>
              <div className="finding-about">
                <b>Row {x.row + 1}</b>
                <span className={"decision decision-" + x.decision.toLowerCase()}>{x.decision}</span>
                <p>{x.reason}. {Math.round(x.confidence * 100)}% sure.{x.sensitive ? " Needs its own approval." : ""}</p>
              </div>
              {merge && x.pair && (
                <div className="comparison">
                  {x.pair.map((r: any, i: number) => (
                    <div key={i}>
                      <h4>{i ? "Merge from" : "Keep"}</h4>
                      <dl>{Object.entries(r).map(([k, v]: any) => <div key={k}><dt>{title(k)}</dt><dd>{v || "blank"}</dd></div>)}</dl>
                    </div>
                  ))}
                </div>
              )}
              <form
                className={merge ? "decide merge" : "decide"}
                onSubmit={async (e) => {
                  e.preventDefault();
                  const value = merge ? x.old : new FormData(e.currentTarget).get("new");
                  if (merge && !(await confirmAction({ title: "Merge these two records?", text: "The first record is kept. Its empty boxes are filled from the second one.", yes: "Merge records" }))) return;
                  act("decide", { [x.i]: { decision: "Approved", new: value } });
                }}
              >
                {!merge && (
                  <>
                    <del>{x.old || "blank"}</del>
                    <ArrowRight size={17} aria-label="becomes" />
                    <input name="new" key={x.new} aria-label={"New " + x.field + " for row " + (x.row + 1)} defaultValue={x.new} placeholder="Type the right value" required />
                  </>
                )}
                <Button variant="soft"><Check size={16} />{merge ? "Merge" : "Approve"}</Button>
                <Button variant="outline" type="button" onClick={() => act("decide", { [x.i]: { decision: "Rejected", new: x.new } })}><X size={16} />Reject</Button>
              </form>
            </div>
          </div>
        );
      })}
      {entries.length > 25 && (
        <div className="row spread pager">
          <Button variant="outline" disabled={!start} onClick={() => setPage(start / 25 - 1)}>Previous</Button>
          <span>{start + 1} to {Math.min(start + 25, entries.length)} of {entries.length}</span>
          <Button variant="outline" disabled={start + 25 >= entries.length} onClick={() => setPage(start / 25 + 1)}>Next</Button>
        </div>
      )}
    </section>
  );
}
