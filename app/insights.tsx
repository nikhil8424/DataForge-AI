import {useState,useEffect} from "react"
export function Insights({api,domain,entity,rows,choose,search}:any){
 const [other,set]=useState<any>({})
 useEffect(()=>{let current=true;const tables=domain==="supply"?["orders","shipments"]:domain==="commerce"?["prices","inventory"]:["leads","pipeline"]
 Promise.all(tables.map(async t=>[t,(await api("records/"+domain+"/"+t)).map((x:any)=>x.values)])).then(v=>{if(current)set(Object.fromEntries(v))}).catch(()=>set({error:true}))
 return ()=>{current=false}},[domain,entity,rows])
 const data=rows.map((r:any)=>r.values)
 const group=(list:any[],key:string)=>list.reduce((a:any,v:any)=>{let k=v[key]||"Unassigned";(a[k]??=[]).push(v);return a},Object.create(null))
 function board(list:any[],key:string,value:string,target:string){
 return <div className="board">{Object.entries(group(list,key)).map(([k,items]:any)=><div key={k}><b>{k} · {items.length}</b>{items.slice(0,12).map((x:any,i:number)=><p key={i}><button type="button" className="outlineButton" onClick={()=>{choose(target);search(x[value])}}>{x[value]||"Unnamed"}</button> {x.amount||x.status||""}</p>)}</div>)}</div>
 }
 if(other.error)return <p className="error">Related records unavailable. Reopen the module.</p>
 if(!Object.keys(other).length)return <p>Loading related records…</p>
 if(domain==="crm")return <section><h2>Sales pipeline</h2>{other.pipeline.length?board(other.pipeline,"stage","deal","pipeline"):<p>Add deals to see their stages.</p>}<h2>Leads by status</h2>{other.leads.length?board(other.leads,"status","name","leads"):<p>No leads yet.</p>}</section>
 if(domain==="supply"){
 const kg=other.shipments.filter((x:any)=>x.warehouse&&/^[0-9.]+$/.test(x.quantity)&&/delivered|received/i.test(x.status))
 return <section>{entity==="warehouses"&&<><h2>Stock by warehouse (kg)</h2>{data.map((x:any,i:number)=><p key={i}>{x.warehouse} · {x.stock||"Not recorded"} kg</p>)}</>}<h2>Orders by status</h2>{other.orders.length?board(other.orders,"status","order","orders"):<p>No orders yet.</p>}<h2>Shipments by order</h2>{other.shipments.length?board(other.shipments,"order","order","orders"):<p>No shipments yet.</p>}<h2>Received by warehouse</h2>{kg.length?Object.entries(group(kg,"warehouse")).map(([k,v]:any)=><p key={k}>{k} · {v.reduce((n:number,x:any)=>n+Number(x.quantity),0)} kg received</p>):<p>No received shipments with a warehouse and mass.</p>}</section>
 }
 const low=other.inventory.filter((x:any)=>x.stock.trim()&&Number(x.stock)<10)
 return <section><h2>Low stock · under 10 units</h2>{low.length?low.map((x:any,i:number)=><button key={i} className="outlineButton" onClick={()=>{choose("inventory");search(x.sku)}}>{x.sku} · {x.warehouse} · {x.stock}</button>):<p>No low-stock entries.</p>}<h2>Supplier price comparison</h2>{other.prices.length?Object.entries(group(other.prices.filter((x:any)=>x.price&&Number.isFinite(+x.price)).map((x:any)=>({...x,key:x.sku+" · "+x.currency})),"key")).map(([k,v]:any)=><p key={k}><button className="outlineButton" onClick={()=>{choose("products");search(v[0].sku)}}>{k}</button>{v.sort((a:any,b:any)=>a.price-b.price).map((x:any)=>[x.supplier,x.price].join(" ")).join(" / ")}</p>):<p>Add price quotes with the same SKU and currency.</p>}</section>
}
