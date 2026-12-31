import { useEffect, useState } from "react";
import { Check, Copy, UserPlus } from "lucide-react";
import { Button } from "./button";
import { confirmAction } from "./dialog";
import { count, title, when } from "./format";
import { Table } from "./table";

const modules = { commerce: "E-commerce", crm: "CRM", supply: "Supply chain" };
const prices: Record<string, string> = { Starter: "₹0", Professional: "₹1,499", Enterprise: "₹7,999" };

export function Settings({ user, setUser, api, task }: any) {
  const owner = user.role === "owner";
  return (
    <div className="narrow">
      <section className="glass panel">
        <h2>Workspace</h2>
        {!owner && <p>Only the workspace owner can change these.</p>}
        <form onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          task(async () => setUser(await api("settings", { name: f.get("name"), modules: f.getAll("modules") })), "Workspace saved");
        }}>
          <label>Name<input name="name" defaultValue={user.name} maxLength={80} required readOnly={!owner} /></label>
          <div className="choices" role="group" aria-label="Modules">
            {Object.entries(modules).map(([k, v]) => (
              <label key={k} className="choice"><input type="checkbox" name="modules" value={k} defaultChecked={user.modules.includes(k)} disabled={!owner} /><span><b>{v}</b></span></label>
            ))}
          </div>
          <small>Switching a module off hides it. Its records are kept.</small>
          {owner && <div className="row end"><Button>Save changes</Button></div>}
        </form>
      </section>
      <section className="glass panel">
        <h2>Your password</h2>
        <form onSubmit={(e) => {
          e.preventDefault();
          const form = e.currentTarget;
          task(async () => { await api("password", Object.fromEntries(new FormData(form))); form.reset(); }, "Password changed");
        }}>
          <input type="hidden" autoComplete="username" value={user.email} readOnly />
          <label>Current password<input type="password" name="current" required autoComplete="current-password" /></label>
          <label>New password<input type="password" name="new" required minLength={8} autoComplete="new-password" /><small>At least 8 characters</small></label>
          <div className="row end"><Button variant="outline">Change password</Button></div>
        </form>
      </section>
      <section className="glass panel">
        <h2>Other devices</h2>
        <p>Signed in on a shared computer? Sign out everywhere except here.</p>
        <Button variant="outline" onClick={() => task(() => api("signout-others", {}), "Signed out on all other devices")}>Sign out other devices</Button>
      </section>
    </div>
  );
}
export function Team({ user, api, task }: any) {
  const [team, setTeam] = useState<any>(), [link, setLink] = useState(""), [copied, setCopied] = useState(false);
  const owner = user.role === "owner";
  const load = async () => setTeam(await api("team"));
  useEffect(() => { task(load); }, []);
  if (!team) return null;
  return (
    <>
      <section className="glass panel">
        <div className="panel-head">
          <div><h2>People in {user.name}</h2><p>Everyone can import, review and edit. The owner manages people, plan and settings.</p></div>
          {owner && <Button onClick={() => task(async () => { const r = await api("team/invite", {}); setLink(location.origin + "/signup?invite=" + encodeURIComponent(r.token)); setCopied(false); await load(); })}><UserPlus size={17} />Create invite link</Button>}
        </div>
        {link && (
          <div className="note invite" role="status">
            <label>Send this link to one person. It works once, for 7 days, and is shown only now.<input readOnly value={link} onFocus={(e) => e.target.select()} /></label>
            <Button variant="outline" onClick={() => navigator.clipboard.writeText(link).then(() => setCopied(true)).catch(() => {})}>{copied ? <Check size={17} /> : <Copy size={17} />}{copied ? "Copied" : "Copy link"}</Button>
          </div>
        )}
        <ul className="plain people">
          {team.members.map((m: any) => (
            <li key={m.email}>
              <i aria-hidden="true">{m.email[0].toUpperCase()}</i>
              <span><b>{m.email}{m.email === user.email ? " (you)" : ""}</b><small>{title(m.role)}{m.joined ? ", joined " + when(m.joined) : ""}</small></span>
              {owner && m.email !== user.email && (
                <Button variant="danger" onClick={async () => {
                  if (await confirmAction({ title: "Remove " + m.email + "?", text: "They are signed out and lose access to this workspace. Their past work stays.", yes: "Remove person" }))
                    task(async () => { await api("team/remove", { email: m.email }); await load(); }, "Person removed");
                }}>Remove</Button>
              )}
            </li>
          ))}
        </ul>
      </section>
      {team.invites.length > 0 && (
        <section className="glass panel">
          <h2>Open invites</h2>
          <ul className="plain">
            {team.invites.map((x: any) => (
              <li key={x.id}><span>Unused link, ends {when(x.expires)}</span><Button variant="outline" onClick={() => task(async () => { await api("team/cancel", { id: x.id }); setLink(""); await load(); }, "Invite cancelled")}>Cancel invite</Button></li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
export function Log({ api, task }: any) {
  const [items, setItems] = useState<any[]>();
  useEffect(() => { task(async () => setItems(await api("activity"))); }, []);
  if (!items) return null;
  return (
    <section className="glass panel">
      {items.length ? (
        <ol className="log">{items.map((x, i) => (
          <li key={i}><b>{x.what}</b>{x.file && <span> in {x.file}</span>}<small>{x.by ? x.by + ", " : ""}{when(x.at)}</small></li>
        ))}</ol>
      ) : <p className="empty">Imports, approvals and rollbacks will be listed here.</p>}
    </section>
  );
}
export function Plans({ user, metrics, setMetrics, api, task }: any) {
  const limit = metrics.limits[metrics.plan];
  return (
    <>
      <section className="glass panel">
        <h2>{count(metrics.used)} of {count(limit)} records used</h2>
        <div className="meter" role="meter" aria-label="Records used" aria-valuemin={0} aria-valuemax={limit} aria-valuenow={metrics.used}><i style={{ width: Math.min(100, (metrics.used / limit) * 100) + "%" }} /></div>
        <p>You are on {metrics.plan}. Imported rows and records you add by hand both count.</p>
      </section>
      <div className="plans">
        {Object.entries(metrics.limits).map(([k, v]: any) => {
          const now = k === metrics.plan, small = metrics.used > v;
          return (
            <section key={k} className={"glass panel plan" + (now ? " plan-main" : "")}>
              <h2>{k}</h2>
              <p className="price">{prices[k]}<span> a month</span></p>
              <p><b>{count(v)}</b> records</p>
              <Button variant={now ? "outline" : "default"} disabled={now || small || user.role !== "owner"} onClick={() => task(async () => setMetrics(await api("plan", { plan: k })), "Plan changed to " + k)}>
                {now ? "Your plan" : small ? "Too small for your records" : "Switch to " + k}
              </Button>
            </section>
          );
        })}
      </div>
      <p className="center">This is a demo. No payment is taken.{user.role !== "owner" ? " Only the owner can change the plan." : ""}</p>
    </>
  );
}
export function Monitor({ metrics }: any) {
  const names: Record<string, string> = { gemini: "Gemini", groq: "Groq", openrouter: "OpenRouter" };
  return (
    <>
      <div className="providers">
        {metrics.providers.map((p: any) => (
          <section key={p.provider} className="glass panel">
            <div className="panel-head"><h2>{names[p.provider] || title(p.provider)}</h2><span className={"status " + (p.configured ? "status-applied" : "")}>{p.configured ? "Connected" : "Not connected"}</span></div>
            {p.calls ? (
              <dl className="mini"><div><dt>Calls</dt><dd>{count(p.calls)}</dd></div><div><dt>Worked</dt><dd>{p.success}</dd></div><div><dt>Average time</dt><dd>{(p.avg_ms / 1000).toFixed(1)} s</dd></div><div><dt>Tokens</dt><dd>{count(p.tokens)}</dd></div></dl>
            ) : <p>{p.configured ? "No calls yet." : "Add a key to use it as a backup."}</p>}
          </section>
        ))}
      </div>
      <section className="glass panel">
        <h2>Recent AI calls</h2>
        <Table empty="Calls appear here after you use AI on a file." rows={metrics.calls.map(({ id, created, ...x }: any) => ({ time: when(created), ...x }))} headings={{ ms: "Milliseconds" }} />
      </section>
    </>
  );
}
