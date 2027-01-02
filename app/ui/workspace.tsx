"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { Activity, Boxes, CloudUpload, Contact, FileCode2, Files, Layers, LayoutDashboard, LogOut, Menu, Settings as Gear, ShoppingBag, Sparkles, Users, X } from "lucide-react";
import { Log, Monitor, Plans, Settings, Team } from "./account";
import { Brand } from "./brand";
import { Button } from "./button";
import { ConfirmHost } from "./dialog";
import { label, online } from "./format";
import { useLiquid } from "./liquid";
import { Overview } from "./overview";
import { Records } from "./records";
import { Run } from "./run";
import { Runs } from "./runs";
import { ThemeButton } from "./theme";
import { Upload } from "./upload";

const names: Record<string, string> = {
  overview: "Overview", import: "Import data", runs: "Runs", studio: "Script Studio", monitor: "AI monitor",
  plans: "Plans", team: "Team", activity: "Activity", settings: "Settings", run: "Review",
};
const icons: Record<string, any> = {
  overview: LayoutDashboard, import: CloudUpload, runs: Files, studio: FileCode2, monitor: Sparkles, plans: Layers,
  team: Users, activity: Activity, settings: Gear, commerce: ShoppingBag, crm: Contact, supply: Boxes,
};
const samples: Record<string, string> = { commerce: "products", crm: "customers", supply: "orders" };

export default function Workspace({ user, setUser, api, logout }: any) {
  const [route, setRoute] = useState("overview"),
    [runs, setRuns] = useState<any[]>([]),
    [loaded, setLoaded] = useState(false),
    [catalog, setCatalog] = useState<any>({}),
    [run, setRun] = useState<any>(),
    [metrics, setMetrics] = useState<any>(),
    [busy, setBusy] = useState(0),
    [error, setError] = useState(""),
    [toast, setToast] = useState(""),
    [menu, setMenu] = useState(false);
  const [page, id] = route.split("/");
  const heading = useRef<HTMLHeadingElement>(null);
  const { ref: bar, filter } = useLiquid<HTMLElement>(12, 50);

  const task = useCallback(async (fn: () => Promise<any>, done?: string) => {
    setBusy((n) => n + 1);
    setError("");
    try {
      await fn();
      if (done) setToast(done);
    } catch (e: any) {
      if (e.status === 401) location.assign("/login");
      setError(e.message);
      scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setBusy((n) => n - 1);
    }
  }, []);
  const load = async () => {
    const [c, r] = await Promise.all([api("catalog"), api("runs")]);
    setCatalog(c);
    setRuns(r);
    setLoaded(true);
  };
  const go = (to: string) => {
    setMenu(false);
    if (location.hash === "#/" + to) return;
    location.hash = "/" + to;
  };
  const open = (key: string) => go("run/" + key);

  useEffect(() => {
    const read = () => {
      const to = location.hash.replace(/^#\/?/, "") || "overview";
      const p = to.split("/")[0];
      setRoute(names[p] || icons[p] ? to : "overview");
      setError("");
      scrollTo(0, 0);
      heading.current?.focus({ preventScroll: true });
    };
    read();
    addEventListener("hashchange", read);
    return () => removeEventListener("hashchange", read);
  }, []);
  useEffect(() => { task(load); }, [user.modules.join()]);
  useEffect(() => {
    document.title = (page === "run" ? run?.name || "Review" : names[page] || label(page)) + " · DataForge-AI";
  }, [page, run?.name]);
  useEffect(() => {
    if (page === "plans" || page === "monitor") task(async () => setMetrics(await api("metrics")));
    if (page === "run" && id) {
      if (run?.id !== id) setRun(undefined);
      task(async () => setRun(await api("run/" + id)));
    }
  }, [page, id]);
  // Follow background work quietly, without blocking or flickering the page.
  useEffect(() => {
    if (page !== "run" || run?.status !== "Queued") return;
    const timer = setTimeout(async () => {
      try {
        const next = await api("run/" + run.id);
        setRun((now: any) => (now?.id === next.id ? next : now));
        if (next.status !== "Queued") setRuns(await api("runs"));
      } catch {
        setRun((now: any) => (now ? { ...now } : now));
      }
    }, 1500);
    return () => clearTimeout(timer);
  }, [page, run]);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(""), 4000);
    return () => clearTimeout(timer);
  }, [toast]);

  const done: Record<string, string> = { apply: "Clean data loaded", rollback: "Import undone" };
  const act = (name: string, data: any = {}) =>
    task(async () => {
      await api("action/" + run.id + "/" + name, data);
      setRun(await api("run/" + run.id));
      setRuns(await api("runs"));
      if (done[name]) scrollTo({ top: 0, behavior: "smooth" });
    }, done[name]);
  const send = (data: FormData) =>
    task(async () => {
      const r = await api("upload", data);
      setRuns(await api("runs"));
      open(r.id);
    });
  const trySample = () =>
    task(async () => {
      const domain = user.modules[0], entity = samples[domain];
      const file = await (await fetch("/sample-" + entity + ".csv")).blob();
      const f = new FormData();
      f.set("domain", domain);
      f.set("entity", entity);
      f.set("mode", "Rules only");
      f.set("file", file, "sample-" + entity + ".csv");
      const r = await api("upload", f);
      setRuns(await api("runs"));
      open(r.id);
    });

  const groups: [string, string[]][] = [
    ["", ["overview"]],
    ["Clean", ["import", "runs", "studio"]],
    ["Your data", user.modules],
    ["Account", ["team", "activity", "monitor", "plans", "settings"]],
  ];
  const known = page === "run" || names[page] || user.modules.includes(page);
  const scripts = runs.filter((r) => r.status === "Review");
  return (
    <div className="shell">
      <aside className={"glass side" + (menu ? " open" : "")}>
        <div className="side-top"><Brand href="/workspace" /><button type="button" className="icon-button only-phone" aria-label="Close menu" onClick={() => setMenu(false)}><X size={20} /></button></div>
        <nav aria-label="Workspace">
          {groups.map(([g, items]) => (
            <div key={g}>
              {g && <small>{g}</small>}
              {items.map((p) => {
                const Icon = icons[p];
                const on = page === p || (p === "runs" && page === "run");
                return <button type="button" key={p} aria-current={on ? "page" : undefined} onClick={() => go(p)}><Icon size={18} aria-hidden="true" />{names[p] || label(p)}</button>;
              })}
            </div>
          ))}
        </nav>
        <div className="me"><span><b>{user.name}</b><small>{user.email}</small></span><button type="button" className="icon-button" aria-label="Sign out" title="Sign out" onClick={logout}><LogOut size={18} /></button></div>
      </aside>
      {menu && <button type="button" className="scrim" aria-label="Close menu" onClick={() => setMenu(false)} />}
      <main className="work">
        <header className="topbar glass liquid" ref={bar as any}>
          <button type="button" className="icon-button only-phone" aria-label="Open menu" onClick={() => setMenu(true)}><Menu size={20} /></button>
          <h1 ref={heading} tabIndex={-1}>{names[page] || label(page)}</h1>
          <div className="row">
            <ThemeButton />
            {page !== "import" && page !== "run" && <Button variant={page === "overview" && !runs.length ? "outline" : "default"} onClick={() => go("import")}><CloudUpload size={17} />Import data</Button>}
          </div>
        </header>
        {filter}
        <div className={"busy" + (busy ? " on" : "")} role="progressbar" aria-label="Loading" aria-hidden={!busy} />
        {error && <p className="error" role="alert">{error}</p>}
        <fieldset disabled={busy > 0} className="page" aria-busy={busy > 0}>
          {page === "overview" && <Overview runs={runs} loaded={loaded} open={open} go={go} trySample={trySample} />}
          {page === "runs" && loaded && <section className="glass panel"><Runs runs={runs} open={open} /></section>}
          {page === "studio" && loaded && (
            <section className="glass panel">
              <h2>Clean a whole file with a script</h2>
              <p>Open a file that is ready to review. Script Studio is below its findings. Write {online ? "SQL" : "SQL or Python"}, or ask AI to write it, then test it on a copy.</p>
              <Runs runs={scripts} open={open} empty="No file is ready for a script. Import one and match its columns first." />
            </section>
          )}
          {page === "import" && loaded && <Upload catalog={catalog} first={user.modules[0]} send={send} api={api} />}
          {page === "run" && (run ? <Run key={run.id} run={run} setRun={setRun} act={act} go={go} /> : !error && <section className="glass panel skeleton" role="status">Opening your file…</section>)}
          {user.modules.includes(page) && catalog[page] && <Records key={page} domain={page} schema={catalog[page]} api={api} task={task} go={go} />}
          {page === "monitor" && metrics && <Monitor metrics={metrics} />}
          {page === "plans" && metrics && <Plans user={user} metrics={metrics} setMetrics={setMetrics} api={api} task={task} />}
          {page === "team" && <Team user={user} api={api} task={task} />}
          {page === "activity" && <Log api={api} task={task} />}
          {page === "settings" && <Settings user={user} setUser={setUser} api={api} task={task} />}
          {!known && <section className="glass panel"><h2>This module is switched off</h2><p>The owner can switch it on in Settings.</p></section>}
        </fieldset>
      </main>
      <div className="toast" role="status">{toast && <span className="glass">{toast}</span>}</div>
      <ConfirmHost />
    </div>
  );
}
