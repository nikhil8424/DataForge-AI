"use client";
import {Review} from "./review"
import { useState, useEffect } from "react";
import {
  LayoutDashboard,
  Database,
  CloudUpload,
  FileCode2,
  Activity,
  Layers,
  LogOut,
  History,
  ChevronRight,
  Boxes,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Records } from "./records";
import { Button } from "./button";
const title = (x: string) =>
  x.replaceAll("_", " ").replace(/^./, (a) => a.toUpperCase());
const label = (x: string) =>
  (({ commerce: "E-commerce", crm: "CRM", supply: "Supply chain" }) as any)[
    x
  ] || title(x);
export function Table({
  rows,
  action,
}: {
  rows: any[];
  action?: (r: any, i: number) => any;
}) {
  if (!rows.length) return <p className="empty">No records yet</p>;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {Object.keys(rows[0]).map((k) => (
              <th key={k}>{title(k)}</th>
            ))}
            {action && <th>Actions</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {Object.keys(rows[0]).map((k) => (
                <td key={k}>{String(r[k] ?? "—")}</td>
              ))}
              {action && <td>{action(r, i)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export default function Workspace({ user, api, logout }: any) {
  const [page, nav] = useState("Overview"),
    [runs, setRuns] = useState<any[]>([]),
    [catalog, cat] = useState<any>({}),
    [domain, dom] = useState(user.modules[0]),
    [run, setRun] = useState<any>(),
    [busy, wait] = useState(false),
    [error, err] = useState(""),
    [file, key] = useState(""),
    [mode, setMode] = useState("Rules only");
  const [scriptAI,allowAI]=useState(false)
  const [metrics, setMetrics] = useState<any>();
  useEffect(() => {
    if (["Plans", "AI monitor"].includes(page))
      task(async () => setMetrics(await api("metrics")));
  }, [page]);
  const load = async () => {
    cat(await api("catalog"));
    setRuns(await api("runs"));
  };
  async function task(fn: () => Promise<any>) {
    wait(true);
    err("");
    try {
      await fn();
    } catch (e: any) {
      err(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    task(load);
  }, []);
  async function open(id: string) {
    if(run?.id!==id)allowAI(false)
    setRun(await api("run/" + id));
    nav("Review");
  }
  useEffect(() => {
    if (page !== "Review" || run?.status !== "Queued") return;
    const timer = setTimeout(
      () =>
        task(async () => {
          await open(run.id);
          await load();
        }),
      2500,
    );
    return () => clearTimeout(timer);
  }, [page, run]);
  const act = (name: string, data: any = {}) =>
    task(async () => {
      await api("action/" + run.id + "/" + name, data);
      await open(run.id);
      await load();
    });
  const go = (p: string) => {
    err("");
    nav(p);
  };
  const analyzed=runs.filter(r=>r.analyzed)
  const breakdown=(field:string)=>{const counts:Record<string,number>={};for(const r of analyzed){for(const [key,n] of Object.entries(field==="module"?{[r.domain]:r.found}:r.types||{}))counts[key]=(counts[key]||0)+Number(n)}return Object.entries(counts).map(([key,count])=>({[field]:key,issues:count}))}
  const total = (k: string) => runs.reduce((a, r) => a + (r[k] || 0), 0);
  const links = [
    ["Overview", LayoutDashboard],
    ["Import data", CloudUpload],
    ["Runs", History],
    ["Script Studio", FileCode2],
    ["AI monitor", Activity],
    ["Plans", Layers],
    ...user.modules.map((x: string) => [x, Boxes]),
  ];
  const list = (
    <section>
      <h2>Recent runs</h2>
      <Table
        rows={runs.map((r) => ({
          file: r.name,
          module: label(r.domain),
          records: r.count,
          score: r.score + (r.status==="Mapping"?"% complete":"% quality"),
          status: r.status,
        }))}
        action={(_, i) => (
          <Button onClick={() => task(() => open(runs[i].id))}>
            Open <ChevronRight size={14} />
          </Button>
        )}
      />
    </section>
  );
  return (
    <div className="shell">
      <aside>
        <strong>
          <Database /> OmniData AI
        </strong>
        <small>WORKSPACE</small>
        {links.map(([p, Icon]) => (
          <button
            key={p}
            className={page === p ? "active" : ""}
            onClick={() => go(p)}
          >
            <Icon size={17} />
            {label(p)}
          </button>
        ))}
        <button onClick={logout}>
          <LogOut size={16} /> Sign out
        </button>
      </aside>
      <article>
        <header>
          <div>
            <small>{user.name} / Workspace</small>
            <h1>{label(page)}</h1>
          </div>
          <Button onClick={() => go("Import data")}>
            <CloudUpload size={17} /> Import data
          </Button>
        </header>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {busy && <progress />}
        <fieldset disabled={busy}>
          {page === "Overview" && (
            <>
              <div className="cards">
                {Object.entries({
                  "Records imported": total("count"),
                  "Latest quality":analyzed.length?analyzed[0].score+"%":"—","Waiting for review":total("pending"),
                  "Issues found": total("found"),
                  "Fixes applied": total("fixed"),
                }).map(([k, v]) => (
                  <section key={k}>
                    {k}
                    <h1>{v}</h1>
                  </section>
                ))}
              </div>
              <section>
                <h2>Quality before and after</h2><Table rows={analyzed.slice(0,10).map(r=>({file:r.name,before:r.before+"%",after:r.status==="Applied"?r.score+"%":"Pending"}))}/>
                <div className="cards"><Table rows={breakdown("type")}/><Table rows={breakdown("module")}/></div>
                <h2>Data quality by run</h2>
                {analyzed.length ? (
                  <ResponsiveContainer width="100%" height={210}>
                    <AreaChart data={analyzed.slice(0, 20).reverse()}>
                      <XAxis dataKey="name" />
                      <YAxis domain={[0, 100]} />
                      <Tooltip />
                      <Area
                        dataKey="score"
                        stroke="#4959dc"
                        fill="#e6eaff"
                        dot
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="empty">
                    <Database className="mx-auto mb-3" /> Import a file to see
                    your first quality score.
                  </div>
                )}
              </section>
              {list}
            </>
          )}
          {(page === "Runs" || page === "Script Studio") && list}
          {page === "Import data" && (
            <section>
              <h2>New dataset</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const data = new FormData(e.currentTarget);
                  task(async () => {
                    const r = await api("upload", data);
                    await load();
                    await open(r.id);
                  });
                }}
              >
                Domain
                <select
                  name="domain"
                  value={domain}
                  onChange={(e) => dom(e.target.value)}
                >
                  {Object.keys(catalog).map((d) => (
                    <option value={d} key={d}>
                      {label(d)}
                    </option>
                  ))}
                </select>
                Dataset
                <select name="entity">
                  {Object.keys(catalog[domain] || {}).map((k) => (
                    <option key={k} value={k}>
                      {title(k)}
                    </option>
                  ))}
                </select>
                <div>
                  Sample files ·{" "}
                  {Object.keys(catalog[domain] || {}).map((x) => (
                    <a
                      className="mr-3"
                      key={x}
                      download={x + ".csv"}
                      href={"/api/sample/" + domain + "/" + x}
                    >
                      {x}
                    </a>
                  ))}
                </div>
                Mode
                <select
                  name="mode"
                  value={mode}
                  onChange={(e) => setMode(e.target.value)}
                >
                  {["Rules only", "Fast", "Balanced", "High Accuracy"].map(
                    (x) => (
                      <option key={x}>{x}</option>
                    ),
                  )}
                </select>
                <p>
                  Estimated initial AI calls ·{" "}
                  {mode === "Rules only"
                    ? 0
                    : mode === "High Accuracy"
                      ? 12
                      : 8}
                  . Batch sizes, retries and cache hits can change usage.
                </p>
                <input
                  type="file"
                  required
                  name="file"
                  accept=".csv,.xlsx,.xls"
                  onChange={(e) => key(e.target.value)}
                />
                <Button disabled={!file}>Upload and profile</Button>
              </form>
            </section>
          )}
          {page === "Review" && run && (
            <>
              <section>
                <h2>
                  {run.name} · {run.score}% {run.confirmed?"quality":"completeness"}
                </h2>
                <p>
                  {run.status === "Applied"
                    ? "Clean version"
                    : "Source preview"}{" "}
                  · {run.count} rows · {run.status} · {run.mode} {run.reviewer} ·{" "}
                  <a download={run.name} href={"/api/original/" + run.id}>
                    Original file
                  </a>
                </p>
                <a target="_blank" rel="noopener" className="mr-4" href={"/api/report/"+run.id+"/print"}>Print / Save as PDF</a><a download="quality-report.json" href={"/api/report/"+run.id}>Download quality report</a><Table rows={run.rows} />
              </section>
              {run.status === "Mapping" && (
                <section>
                  <h2>Confirm columns</h2>
                  <p>
                    Completeness measures filled cells. Match each source
                    column or skip it.
                  </p>
                  {Object.entries(run.mapping).map(([k, m]: any) => (
                    <div className="line" key={k}>
                      <b>{k}</b>
                      <span>
                        {run.stats[k].missing} missing · {run.stats[k].unique}{" "}
                        unique
                      </span>
                      <span>{Math.round(m.confidence * 100)}%</span>
                      <select
                        value={m.value}
                        onChange={(e) =>
                          setRun({
                            ...run,
                            mapping: {
                              ...run.mapping,
                              [k]: { ...m, value: e.target.value },
                            },
                          })
                        }
                      >
                        <option value="">Skip</option>
                        {run.fields.map((x: string) => (
                          <option key={x}>{x}</option>
                        ))}
                      </select>
                    </div>
                  ))}
                </section>
              )}
              {run.error && <p className="error">{run.error}</p>}
              {run.status === "Mapping" && (
                <section>
                  {run.mode !== "Rules only" && (
                    <Button variant="outline" onClick={() => act("schema")}>
                      Suggest with AI
                    </Button>
                  )}
                  <Button
                    onClick={() =>
                      act("confirm", {
                        mapping: Object.fromEntries(
                          Object.entries(run.mapping).map(([k, m]: any) => [
                            k,
                            m.value,
                          ]),
                        ),
                      })
                    }
                  >
                    Confirm and analyze
                  </Button>
                </section>
              )}
              {["Queued", "Paused"].includes(run.status) && (
                <section>
                  <Button onClick={() => task(() => open(run.id))}>
                    Refresh
                  </Button>
                  {run.status==="Paused"?<Button onClick={()=>act("resume")}>Resume</Button>:<p role="status">{run.progress}</p>}
                  {run.status === "Paused" && (
                    <Button onClick={() => act("local")}>
                      Continue with local results
                    </Button>
                  )}
                </section>
              )}
              {run.status==="Review"&&<Review run={run} act={act}/>}
{run.status === "Review" && (
                <section>
                  <h2>Script Studio</h2>
                  <form
                    key={run.script}
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      act(
                        (e.nativeEvent as SubmitEvent).submitter?.id || "test",
                        Object.fromEntries(f),
                      );
                    }}
                  >
                    <select
                      name="language"
                      defaultValue={run.language || "SQL"}
                    >
                      <option>SQL</option>
                      <option>Python</option>
                    </select>
                    <input
                      name="request"
                      placeholder="Describe a cleaning change"
                      defaultValue={run.request}
                    />
                    {run.mode==="Rules only"&&<label><input type="checkbox" name="script_ai" value="yes" checked={scriptAI} onChange={e=>allowAI(e.target.checked)}/> Enable AI for scripts only (2 calls plus a possible repair)</label>}
                      <textarea
                      name="script"
                      defaultValue={run.script || "SELECT * FROM data"}
                      placeholder="SELECT from data or define clean(rows)"
                    />
                    <p>
                      Python runs in Docker. SQL uses a temporary DuckDB copy.
                      Keep row order and column names.
                    </p>
                    <div>
                      <Button
                        id="generate"
                        disabled={run.mode === "Rules only"&&!scriptAI}
                      >
                        Generate with AI
                      </Button>
                      <Button id="test">Test on copy</Button>
                      {run.script && (
                        <a
                          download={
                            run.language === "SQL" ? "clean.sql" : "clean.py"
                          }
                          href={
                            "data:text/plain;charset=utf-8," +
                            encodeURIComponent(run.script)
                          }
                        >
                          Download script
                        </a>
                      )}
                    </div>
                  </form>
                  {run.preview !== undefined && (
                    <p>{run.preview} script changes across {run.affected??0} rows. Inspect before approving.</p>
                  )}
                  {run.preview>0&&<Table rows={run.issues.filter((x:any)=>x.reason==="Script preview").slice(0,50).map((x:any)=>({row:x.row+1,column:x.field,before:x.old,after:x.new}))}/>}
                  <Button onClick={() => act("apply")}>
                    Apply approved fixes and load data
                  </Button>
                  <p>
                    Other cells stay unchanged. A merge keeps the first record’s
                    nonempty values.
                  </p>
                </section>
              )}
              {run.status === "Applied" && (
                <section>
                  <h2>Version saved · {run.remaining} issues remain</h2>
                  <a
                    href={"/api/download/" + run.id + "/" + run.version}
                    download="clean.csv"
                  >
                    Download clean CSV
                  </a>{" "}
                  <Button onClick={() => {if(confirm("Remove imported records and restore the pre-import review?"))act("rollback")}}>
                    Roll back import
                  </Button>
                </section>
              )}
              {run.audit?.length > 0 && (
                <section>
                  <h2>Audit history</h2>
                  <Table
                    rows={run.audit.map((a: any) => ({
                      time: new Date(a.created * 1000).toLocaleString(),
                      action: a.action,
                      score: a.score,
                      version: a.version,
                    }))}
                    action={(x) =>
                      x.version && (
                        <a
                          download="version.csv"
                          href={"/api/download/" + run.id + "/" + x.version}
                        >
                          CSV
                        </a>
                      )
                    }
                  />
                </section>
              )}
            </>
          )}
          {user.modules.includes(page) && catalog[page] && (
            <Records
              key={page}
              domain={page}
              schema={catalog[page]}
              api={api}
              task={task}
            />
          )}
          {page === "AI monitor" && metrics && (
            <>
              <section>
                <h2>Provider usage</h2>
                <Table rows={metrics.providers} />
              </section>
              <section>
                <h2>Recent calls</h2>
                <Table
                  rows={metrics.calls.map(({ id, created, ...x }: any) => ({
                    time: new Date(created * 1000).toLocaleString(),
                    ...x,
                  }))}
                />
              </section>
            </>
          )}
          {page === "Plans" && metrics && (
            <>
              <section>
                <h2>
                  {metrics.plan} · {metrics.used.toLocaleString()} records used
                </h2>
                <p>
                  Demo plans. Uploaded rows and manually added records count
                  toward your limit. No payment is collected.
                </p>
              </section>
              <div className="cards">
                {Object.entries(metrics.limits).map(([k, v]: any) => (
                  <section key={k}>
                    <h2>{k}</h2>
                    <p>{v.toLocaleString()} records</p>
                    <Button
                      disabled={k === metrics.plan || metrics.used > v}
                      onClick={() =>
                        task(async () =>
                          setMetrics(await api("plan", { plan: k })),
                        )
                      }
                    >
                      {k === metrics.plan ? "Current plan" : "Switch · demo"}
                    </Button>
                  </section>
                ))}
              </div>
            </>
          )}
        </fieldset>
      </article>
    </div>
  );
}
