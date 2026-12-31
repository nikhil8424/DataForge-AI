import { ArrowRight, CheckCircle2, Circle, CloudUpload, Sparkles } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Button } from "./button";
import { count, label, maxMB } from "./format";
import { Runs } from "./runs";

function Bars({ data }: { data: [string, number][] }) {
  const top = Math.max(1, ...data.map((x) => x[1]));
  return (
    <ul className="bars">
      {data.map(([name, n]) => (
        <li key={name}><span>{name}</span><i><b style={{ width: (n / top) * 100 + "%" }} /></i><strong>{count(n)}</strong></li>
      ))}
    </ul>
  );
}
export function Overview({ runs, loaded, open, go, trySample }: any) {
  const analyzed = runs.filter((r: any) => r.analyzed);
  const applied = runs.filter((r: any) => r.status === "Applied");
  const total = (k: string) => runs.reduce((a: number, r: any) => a + (r[k] || 0), 0);
  const tally = (pick: (r: any) => Record<string, number>) => {
    const all: Record<string, number> = {};
    for (const r of analyzed) for (const [k, n] of Object.entries(pick(r))) all[k] = (all[k] || 0) + Number(n);
    return Object.entries(all).filter((x) => x[1]).sort((a, b) => b[1] - a[1]).slice(0, 7);
  };
  const types = tally((r) => r.types || {});
  const modules = tally((r) => ({ [label(r.domain)]: r.found || 0 }));
  const next = runs.find((r: any) => r.status !== "Applied");
  if (!loaded) return <section className="glass panel skeleton" role="status">Loading your workspace…</section>;
  if (!applied.length) {
    const steps = [
      [runs.length > 0, "Import a file", `CSV or Excel, up to ${maxMB} MB.`],
      [analyzed.length > 0, "Match the columns", "Tell the app what each column means."],
      [false, "Approve the fixes", "Then your clean data is ready to use."],
    ] as const;
    return (
      <>
        <section className="glass panel welcome">
          <div>
            <h2>{runs.length ? "You are nearly there" : "Clean your first file"}</h2>
            <p>{runs.length ? "Finish this file to see your first clean records." : "It takes about two minutes. Use your own file, or try ours with mistakes already in it."}</p>
            <div className="row">
              {next ? (
                <Button onClick={() => open(next.id)}>Continue {next.name} <ArrowRight size={17} /></Button>
              ) : (
                <>
                  <Button onClick={() => go("import")}><CloudUpload size={17} /> Import a file</Button>
                  <Button variant="outline" onClick={trySample}><Sparkles size={17} /> Try the sample file</Button>
                </>
              )}
            </div>
          </div>
          <ol className="checklist">
            {steps.map(([done, name, about]) => (
              <li key={name} className={done ? "done" : ""}>
                {done ? <CheckCircle2 aria-label="Done" /> : <Circle aria-label="To do" />}
                <span><b>{name}</b><small>{about}</small></span>
              </li>
            ))}
          </ol>
        </section>
        {runs.length > 0 && <section className="glass panel"><h2>Your files</h2><Runs runs={runs} open={open} /></section>}
      </>
    );
  }
  const trend = analyzed.slice(0, 20).reverse().map((r: any, i: number) => ({
    n: i + 1, name: r.name, before: r.before, after: r.status === "Applied" ? r.score : null,
  }));
  return (
    <>
      {next && (
        <section className="glass panel nudge">
          <p><b>{next.name}</b> is waiting for you{next.pending ? `: ${count(next.pending)} findings to review` : ""}.</p>
          <Button onClick={() => open(next.id)}>Continue <ArrowRight size={17} /></Button>
        </section>
      )}
      <section className="glass panel stats">
        <div className="score">
          <strong>{applied[0].score}%</strong>
          <span>Quality of your latest clean file, up from {applied[0].before}%</span>
        </div>
        <dl>
          <div><dt>Records imported</dt><dd>{count(total("count"))}</dd></div>
          <div><dt>Issues found</dt><dd>{count(total("found"))}</dd></div>
          <div><dt>Fixes applied</dt><dd>{count(total("fixed"))}</dd></div>
          <div><dt>Need a look</dt><dd>{count(total("pending"))}</dd></div>
        </dl>
      </section>
      <div className="two">
        <section className="glass panel">
          <h2>What was wrong</h2>
          {types.length ? <Bars data={types} /> : <p className="empty">No issues found so far.</p>}
        </section>
        {(trend.length > 1 || modules.length > 1) && <section className="glass panel">
          {trend.length > 1 ? (
            <>
              <h2>Quality, file by file</h2>
              <p className="legend"><span className="key-before">Before</span><span className="key-after">After</span></p>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={trend} margin={{ left: -18, right: 8, top: 8 }}>
                  <CartesianGrid stroke="var(--line)" vertical={false} />
                  <XAxis dataKey="n" stroke="var(--muted)" tickLine={false} fontSize={12} />
                  <YAxis domain={[0, 100]} unit="%" stroke="var(--muted)" tickLine={false} axisLine={false} fontSize={12} />
                  <Tooltip
                    contentStyle={{ background: "var(--solid)", border: "1px solid var(--line)", borderRadius: 12, color: "var(--ink)" }}
                    labelFormatter={(_, p) => p?.[0]?.payload?.name || ""}
                    formatter={(v: any) => v + "%"}
                  />
                  <Line isAnimationActive={false} name="Before" dataKey="before" stroke="var(--muted)" strokeWidth={2} strokeDasharray="4 4" dot={{ r: 3 }} />
                  <Line isAnimationActive={false} name="After" dataKey="after" stroke="var(--good)" strokeWidth={2.5} dot={{ r: 4 }} connectNulls />
                </LineChart>
              </ResponsiveContainer>
            </>
          ) : (
            <><h2>Issues by module</h2><Bars data={modules} /></>
          )}
        </section>}
      </div>
      <section className="glass panel">
        <div className="panel-head"><h2>Recent files</h2>{runs.length > 5 && <Button variant="outline" onClick={() => go("runs")}>See all</Button>}</div>
        <Runs runs={runs.slice(0, 5)} open={open} />
      </section>
    </>
  );
}
