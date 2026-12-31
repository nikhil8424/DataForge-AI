import { useEffect, useState } from "react";
import { count, title } from "./format";
const group = (list: any[], key: string): [string, any[]][] => {
  const all = new Map<string, any[]>();
  for (const v of list) {
    const k = v[key] || "Not set";
    if (!all.has(k)) all.set(k, []);
    all.get(k)!.push(v);
  }
  return Array.from(all.entries());
};
export function Insights({ api, domain, entity, rows, choose, search }: any) {
  const [other, setOther] = useState<any>({});
  useEffect(() => {
    let current = true;
    const tables = domain === "supply" ? ["orders", "shipments"] : domain === "commerce" ? ["prices", "inventory"] : ["leads", "pipeline"];
    Promise.all(tables.map(async (t) => [t, (await api("records/" + domain + "/" + t)).map((x: any) => x.values)]))
      .then((v) => current && setOther(Object.fromEntries(v)))
      .catch(() => current && setOther({ error: true }));
    return () => { current = false; };
  }, [domain, entity, rows]);
  if (other.error) return <p className="error">Related records did not load. Open this page again.</p>;
  if (!Object.keys(other).length) return null;
  const jump = (table: string, text: string) => { choose(table); search(text); };
  const board = (name: string, list: any[], key: string, value: string, target: string, empty: string) => (
    <section className="glass panel">
      <h2>{name}</h2>
      {list.length ? (
        <div className="board">
          {group(list, key).map(([k, items]) => (
            <div key={k}>
              <h3>{title(k)} <span>{items.length}</span></h3>
              {items.slice(0, 12).map((x, i) => (
                <button type="button" key={i} onClick={() => jump(target, x[value])}><b>{x[value] || "Unnamed"}</b><small>{x.amount ? "₹" + count(+x.amount) : x.status || ""}</small></button>
              ))}
              {items.length > 12 && <small>and {items.length - 12} more</small>}
            </div>
          ))}
        </div>
      ) : <p className="empty">{empty}</p>}
    </section>
  );
  if (domain === "crm")
    return <>{board("Sales pipeline", other.pipeline, "stage", "deal", "pipeline", "Add deals to see them by stage.")}{board("Leads by status", other.leads, "status", "name", "leads", "No leads yet.")}</>;
  if (domain === "supply") {
    const received = other.shipments.filter((x: any) => x.warehouse && /^[0-9.]+$/.test(x.quantity) && /delivered|received/i.test(x.status));
    return (
      <>
        {board("Orders by status", other.orders, "status", "order", "orders", "No orders yet.")}
        {board("Shipments by order", other.shipments, "order", "order", "orders", "No shipments yet.")}
        <section className="glass panel">
          <h2>Received by warehouse</h2>
          {received.length ? <ul className="plain">{group(received, "warehouse").map(([k, v]) => <li key={k}><span>{k}</span><b>{count(v.reduce((n, x) => n + Number(x.quantity), 0))} kg</b></li>)}</ul> : <p className="empty">Delivered shipments with a warehouse and weight show up here.</p>}
        </section>
      </>
    );
  }
  const low = other.inventory.filter((x: any) => x.stock.trim() && Number(x.stock) < 10);
  const quotes = group(other.prices.filter((x: any) => x.price && Number.isFinite(+x.price)).map((x: any) => ({ ...x, key: x.sku + " · " + x.currency })), "key");
  return (
    <div className="two">
      <section className="glass panel">
        <h2>Low stock, under 10 units</h2>
        {low.length ? <ul className="plain">{low.map((x: any, i: number) => <li key={i}><button type="button" className="link" onClick={() => jump("inventory", x.sku)}>{x.sku}</button><span>{x.warehouse}</span><b>{x.stock} left</b></li>)}</ul> : <p className="empty">Nothing is running low.</p>}
      </section>
      <section className="glass panel">
        <h2>Compare supplier prices</h2>
        {quotes.length ? (
          <ul className="plain">{quotes.map(([k, v]) => (
            <li key={k}><button type="button" className="link" onClick={() => jump("products", v[0].sku)}>{k}</button>
              <span>{[...v].sort((a, b) => a.price - b.price).map((x, i) => <span key={i} className={i || v.length < 2 ? "" : "best"}>{x.supplier || "Supplier not set"} {count(+x.price)}{i || v.length < 2 ? "" : " (lowest)"}<br /></span>)}</span></li>
          ))}</ul>
        ) : <p className="empty">Import a price list to compare suppliers.</p>}
      </section>
    </div>
  );
}
