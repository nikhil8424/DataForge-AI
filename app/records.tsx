import {Insights} from "./insights"
import { useState, useEffect } from "react";
import { Button } from "./button";
import { Table } from "./workspace";
export function Records({ api, domain, schema, task }: any) {
  const [entity, choose] = useState(Object.keys(schema)[0]),
    [rows, set] = useState<any[]>([]),
    [q, search] = useState(""),
    [item, select] = useState<any>(),
    [editing, edit] = useState(false);
  const [errors,showErrors]=useState<any>({})
  useEffect(()=>showErrors({}),[item])
  const url = "records/" + domain + "/" + entity;
  const refresh = async () => {
    set(await api(url));
  };
  useEffect(() => {
    select(null);
    set([]);

    task(refresh);
  }, [entity]);
  const results = rows.filter((r) =>
    Object.values(r.values).join(" ").toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <>
      <section>
        {Object.keys(schema).map((k) => (
          <Button
            key={k}
            variant={entity === k ? "default" : "outline"}
            onClick={() => {search("");choose(k)}}
          >
            {k}
          </Button>
        ))}
      </section>
      <section>
        <div className="line">
          <h2>
            {entity} · {results.length}
          </h2>
          <input
            placeholder="Search records"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
          <Button
            onClick={() => {
              select({ values: {} });
              edit(true);
            }}
          >
            Add record
          </Button>
        </div>
        <Table
          rows={results.map((x) => x.values)}
          action={(_, i) => (
            <Button
              onClick={() => {
                select(results[i]);
                edit(false);
              }}
            >
              Details
            </Button>
          )}
        />
      </section>
      <Insights api={api} domain={domain} entity={entity} rows={rows} choose={choose} search={search}/>
      {item && (
        <section>
          <h2>
            {editing ? "Edit" : "Details"} · {entity}
          </h2>
          <form
            key={item.id || "new"}
            onSubmit={(e) => {
              e.preventDefault();
              const values = Object.fromEntries(new FormData(e.currentTarget));
              task(async () => {
                try{await api(url, { id: item.id, values });}catch(e:any){if(e.fields){showErrors(e.fields);return}throw e}
                select(null);
                await refresh();
              });
            }}
          >
            {schema[entity].map((k: string) => (
              <label className="line" key={k}>
                {k}
                <input
                  readOnly={!editing}
                  defaultValue={item.values[k]}
                  name={k}
                />
{errors[k]&&<span className="error">{errors[k]}</span>}</label>
            ))}
            {entity === "customers" &&
              !editing &&
              rows
                .filter(
                  (x) =>
                    x.id !== item.id &&
                    item.values.email.trim() &&
                    x.values.email.trim().toLowerCase() ===
                      item.values.email.trim().toLowerCase(),
                )
                .map((x) => (
                  <div key={x.id}>
                    <p>
                      Same email · {x.values.name}, {x.values.city}. Keep
                      current values and fill gaps from this record.
                    </p>
                    <Button
                      type="button"
                      onClick={() =>
                        task(async () => {
                          if(!confirm("Merge the matching customer into this record?"))return; await api("merge", {
                            keep: item.id,
                            other: x.id,
                            approved: true,
                          });
                          select(null);
                          await refresh();
                        })
                      }
                    >
                      Approve merge
                    </Button>
                  </div>
                ))}
            {editing ? (
              <Button>Save</Button>
            ) : (
              <Button
                type="button"
                onClick={(e) => {
                  e.preventDefault();
                  edit(true);
                }}
              >
                Edit
              </Button>
            )}
            <Button
              type="button"
              variant="outline"
              onClick={() => select(null)}
            >
              Close
            </Button>
          </form>
        </section>
      )}
    </>
  );
}
