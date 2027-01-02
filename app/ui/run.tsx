import { useState } from "react";
import { Check, Download, FileText, Printer, Undo2 } from "lucide-react";
import { Button } from "./button";
import { confirmAction } from "./dialog";
import { aiNames, count, label, online, title, when } from "./format";
import { Review } from "./review";
import { Quality } from "./runs";
import { Table } from "./table";

const steps = ["Upload", "Match columns", "Review fixes", "Use clean data"];
function Steps({ run }: any) {
  const now = run.status === "Applied" ? 4 : run.status === "Review" || run.confirmed ? 2 : 1;
  return (
    <ol className="progress" aria-label="Progress">
      {steps.map((s, i) => (
        <li key={s} className={i < now ? "done" : i === now ? "now" : ""} aria-current={i === now ? "step" : undefined}>
          <i>{i < now ? <Check size={14} aria-label="Done" /> : i + 1}</i>{s}
        </li>
      ))}
    </ol>
  );
}
function Studio({ run, act }: any) {
  const [scriptAI, allowAI] = useState(false);
  const changes = run.issues.filter((x: any) => x.reason === "Script preview");
  return (
    <details className="glass panel studio" open={!!run.script || !!run.request || undefined}>
      <summary><h2>Script Studio</h2><span>Optional. Clean the whole file with {online ? "SQL" : "SQL or Python"}.</span></summary>
      <form
        key={run.script}
        onSubmit={(e) => {
          e.preventDefault();
          act((e.nativeEvent as SubmitEvent).submitter?.id || "test", Object.fromEntries(new FormData(e.currentTarget)));
        }}
      >
        <div className="studio-ask">
          <label>Language<select name="language" defaultValue={run.language || "SQL"}><option>SQL</option>{!online && <option>Python</option>}</select></label>
          <label>What should change?<input name="request" placeholder="For example: make all product names title case" defaultValue={run.request} /></label>
        </div>
        {run.mode === "Rules only" && (
          <label className="check"><input type="checkbox" name="script_ai" value="yes" checked={scriptAI} onChange={(e) => allowAI(e.target.checked)} /> Let AI write the script (uses 2 or 3 AI calls)</label>
        )}
        <label>Script<textarea name="script" spellCheck={false} defaultValue={run.script || "SELECT * FROM data"} /></label>
        <small>It runs on a copy, with no internet. Keep the row order and column names the same.</small>
        <div className="row">
          <Button id="generate" variant="outline" disabled={run.mode === "Rules only" && !scriptAI}>Generate with AI</Button>
          <Button id="test" variant="outline">Test on copy</Button>
          {run.script && <a download={run.language === "SQL" ? "clean.sql" : "clean.py"} href={"data:text/plain;charset=utf-8," + encodeURIComponent(run.script)}>Download script</a>}
        </div>
      </form>
      {run.preview !== undefined && <p className="note" role="status">{run.preview} script changes across {run.affected ?? 0} rows. Approve them in the review list above.</p>}
      {run.preview > 0 && <Table rows={changes.slice(0, 50).map((x: any) => ({ row: x.row + 1, column: x.field, before: x.old, after: x.new }))} />}
    </details>
  );
}
export function Run({ run, setRun, act, api, go }: any) {
  const mapping = Object.entries(run.mapping) as [string, any][];
  const twice = (v: string) => !!v && mapping.filter(([, m]) => m.value === v).length > 1;
  const approved = (run.issues || []).filter((x: any) => x.decision === "Approved").length;
  const ai = (run.ai || []).map((p: string) => aiNames[p] || p).join(" and ");
  return (
    <>
      <section className="glass panel run-top">
        <div className="panel-head">
          <div>
            <h2>{run.name}</h2>
            <p>{label(run.domain)}, {title(run.entity)} · {count(run.count)} rows · {run.mode}{ai && " · AI used: " + ai}{run.reviewer ? (run.reviewer.startsWith("cross") ? " · second check by another AI" : " · checked twice by the same AI") : ""}</p>
          </div>
          {run.confirmed && <Quality before={run.status === "Applied" ? run.before : run.score} after={run.status === "Applied" ? run.score : undefined} />}
        </div>
        <Steps run={run} />
        <div className="row links">
          <a download={run.name} href={"/api/original/" + run.id}>Original file</a>
          {run.confirmed && <a target="_blank" rel="noopener" href={"/api/report/" + run.id + "/print"}>Print / Save as PDF</a>}
          <a download="quality-report.json" href={"/api/report/" + run.id}>Download quality report</a>
        </div>
      </section>
      {run.error && <p className="error" role="alert">{run.error}</p>}
      {run.status === "Applied" && (
        <section className="glass panel finished">
          <h2>Your clean data is ready</h2>
          <p>
            {count(run.fixed)} {run.fixed === 1 ? "fix" : "fixes"} applied.{" "}
            {run.remaining ? `${count(run.remaining)} values still need a person to look at them.` : "Nothing else needs attention."}
          </p>
          <div className="row">
            {["commerce", "crm", "supply"].includes(run.domain) && <Button onClick={() => go(run.domain)}>See the records</Button>}
            <Button asChild variant="outline"><a href={"/api/download/" + run.id + "/" + run.version} download="clean.csv"><Download size={17} />Download clean CSV</a></Button>
            <Button
              variant="danger"
              onClick={async () => {
                if (await confirmAction({ title: "Undo this import?", text: "The records it added are removed and the file goes back to review. Your original file stays safe.", yes: "Undo import" })) act("rollback");
              }}
            ><Undo2 size={17} />Roll back import</Button>
          </div>
        </section>
      )}
      {["Queued", "Paused"].includes(run.status) && (
        <section className="glass panel working" aria-live="polite">
          {run.status === "Queued" ? (
            <><div className="orb" aria-hidden="true" /><h2>{run.progress || "Working on your file"}</h2><p>{run.using ? aiNames[run.using] + " is working on this step. " : ""}You can leave this page. The work continues in the background.</p></>
          ) : (
            <>
              <h2>AI is paused</h2>
              <p>The reason is shown above. Try again, or carry on with the results from the built-in rules.</p>
              <div className="row"><Button onClick={() => act("resume")}>Resume</Button><Button variant="outline" onClick={() => act("local")}>Continue with local results</Button></div>
            </>
          )}
        </section>
      )}
      {run.status === "Mapping" && (
        <section className="glass panel">
          <div className="panel-head">
            <div><h2>What does each column mean?</h2><p>We matched what we could. Fix anything that looks wrong, or skip a column.</p></div>
            {run.mode !== "Rules only" && <Button variant="outline" onClick={() => act("schema")}>Suggest with AI</Button>}
          </div>
          {mapping.map(([k, m]) => (
            <div className="line match" key={k}>
              <div>
                <b>{k}</b>
                <small>{run.stats[k].missing ? count(run.stats[k].missing) + " blank, " : ""}{count(run.stats[k].unique)} different values{run.rows[0]?.[k] ? `, like “${String(run.rows[0][k]).slice(0, 40)}”` : ""}</small>
              </div>
              {twice(m.value) ? <span className="field-error">Used twice</span> : <span className={m.value ? "sure" : "sure low"}>{m.value ? Math.round(m.confidence * 100) + "% sure" : "Skipped"}</span>}
              <select aria-label={"Meaning of " + k} value={m.value} onChange={(e) => setRun({ ...run, mapping: { ...run.mapping, [k]: { ...m, value: e.target.value, confidence: 1 } } })}>
                <option value="">Skip</option>
                {run.fields.map((x: string) => <option key={x} value={x}>{title(x)}</option>)}
              </select>
            </div>
          ))}
          <div className="row end">{mapping.some(([, m]) => twice(m.value)) && <span className="field-error">Give each column its own meaning.</span>}<Button disabled={mapping.some(([, m]) => twice(m.value))} onClick={() => act("confirm", { mapping: Object.fromEntries(mapping.map(([k, m]) => [k, m.value])) })}>Confirm and analyze</Button></div>
        </section>
      )}
      {run.status === "Review" && (
        <>
          <Review run={run} act={act} />
          <Studio run={run} act={act} />
          <section className="glass panel apply">
            <p><b>{approved} {approved === 1 ? "fix" : "fixes"} approved.</b> Everything else stays as it was. You can undo this later.</p>
            <Button onClick={() => act("apply")}>Apply approved fixes and load data</Button>
          </section>
        </>
      )}
      <details className="glass panel" open={run.status === "Mapping" || run.status === "Applied" || undefined}>
        <summary><h2>{run.status === "Applied" ? "Clean data" : "Your file"}</h2><span>First {run.rows.length} rows</span></summary>
        <Table rows={run.rows} />
      </details>
      {run.audit?.length > 0 && (
        <details className="glass panel">
          <summary><h2>History</h2><span>{run.audit.length} {run.audit.length === 1 ? "event" : "events"}</span></summary>
          <Table
            rows={run.audit.map((a: any) => ({ time: when(a.created), action: title(a.action), by: a.by || "—", score: a.score + "%" }))}
            action={(_, i) => run.audit[i].version && <a download="version.csv" href={"/api/download/" + run.id + "/" + run.audit[i].version}>CSV</a>}
          />
        </details>
      )}
    </>
  );
}
