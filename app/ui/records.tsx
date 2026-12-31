import { useEffect, useRef, useState } from "react";
import { Plus, Search } from "lucide-react";
import { Button } from "./button";
import { confirmAction } from "./dialog";
import { title } from "./format";
import { Insights } from "./insights";
import { Table } from "./table";

export function Records({ api, domain, schema, task, go }: any) {
  const [entity, choose] = useState(Object.keys(schema)[0]),
    [rows, setRows] = useState<any[]>([]),
    [loaded, setLoaded] = useState(false),
    [q, search] = useState(""),
    [item, select] = useState<any>(),
    [editing, edit] = useState(false),
    [limit, setLimit] = useState(50),
    [errors, showErrors] = useState<any>({});
  const box = useRef<HTMLDialogElement>(null);
  const url = "records/" + domain + "/" + entity;
  const refresh = async () => { setRows(await api(url)); setLoaded(true); };
  useEffect(() => { select(null); setRows([]); setLoaded(false); setLimit(50); task(refresh); }, [entity]);
  useEffect(() => {
    showErrors({});
    if (item) { if (!box.current?.open) box.current?.showModal(); } else box.current?.close();
  }, [item]);
  const results = rows.filter((r) => Object.values(r.values).join(" ").toLowerCase().includes(q.toLowerCase()));
  const twins = item?.id && entity === "customers" && !editing
    ? rows.filter((x) => x.id !== item.id && item.values.email.trim() && x.values.email.trim().toLowerCase() === item.values.email.trim().toLowerCase())
    : [];
  return (
    <>
      <div className="tabs" role="group" aria-label="Record types">
        {Object.keys(schema).map((k) => (
          <button type="button" key={k} aria-pressed={entity === k} onClick={() => { search(""); choose(k); }}>{k}</button>
        ))}
      </div>
      <section className="glass panel">
        <div className="panel-head">
          <h2 className="cap">{entity} · {results.length}</h2>
          <div className="row">
            <label className="search"><Search size={17} aria-hidden="true" /><input aria-label="Search records" placeholder="Search" value={q} onChange={(e) => search(e.target.value)} /></label>
            <Button onClick={() => { select({ values: {} }); edit(true); }}><Plus size={17} />Add record</Button>
          </div>
        </div>
        {!loaded ? <p className="empty">Loading…</p> : !rows.length ? (
          <div className="empty"><p>No {entity} yet. Import a file, or add one by hand.</p><Button variant="outline" onClick={() => go("import")}>Import a file</Button></div>
        ) : (
          <Table
            rows={results.slice(0, limit).map((x) => Object.fromEntries(schema[entity].map((k: string) => [k, x.values[k]])))}
            empty={`Nothing matches “${q}”.`}
            action={(_, i) => <Button variant="outline" onClick={() => { edit(false); select(results[i]); }}>Details</Button>}
          />
        )}
        {results.length > limit && <div className="row center"><Button variant="outline" onClick={() => setLimit(limit + 100)}>Show more</Button></div>}
      </section>
      <Insights api={api} domain={domain} entity={entity} rows={rows} choose={choose} search={search} />
      <dialog ref={box} className="dialog glass" aria-labelledby="record-title" onClose={() => select(null)}>
        {item && (
          <form
            key={item.id || "new"}
            onSubmit={(e) => {
              e.preventDefault();
              const values = Object.fromEntries(new FormData(e.currentTarget));
              task(async () => {
                try {
                  await api(url, { id: item.id, values });
                } catch (x: any) {
                  if (x.fields) return showErrors(x.fields);
                  throw x;
                }
                select(null);
                await refresh();
              }, "Record saved");
            }}
          >
            <h2 id="record-title">{!item.id ? "Add to " : editing ? "Edit " : ""}{!item.id || editing ? entity : title(entity) + " details"}</h2>
            {schema[entity].map((k: string) => (
              <label key={k}>{title(k)}
                <input readOnly={!editing} defaultValue={item.values[k]} name={k} aria-invalid={!!errors[k]} />
                {errors[k] && <span className="field-error">{errors[k]}</span>}
              </label>
            ))}
            {twins.map((x) => (
              <div className="note" key={x.id}>
                <p>{x.values.name || "Another customer"} uses the same email.</p>
                <Button type="button" variant="outline" onClick={async () => {
                  if (!(await confirmAction({ title: "Merge these customers?", text: "This record is kept. Its empty boxes are filled from the other one, which is then removed.", yes: "Merge customers" }))) return;
                  task(async () => { await api("merge", { keep: item.id, other: x.id, approved: true }); select(null); await refresh(); }, "Customers merged");
                }}>Merge into this record</Button>
              </div>
            ))}
            <div className="row end">
              <Button type="button" variant="outline" onClick={() => select(null)}>Close</Button>
              {editing ? <Button key="save">Save</Button> : <Button key="edit" type="button" onClick={() => edit(true)}>Edit</Button>}
            </div>
          </form>
        )}
      </dialog>
    </>
  );
}
