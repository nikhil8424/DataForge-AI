import {useState,useMemo} from "react"
import {Button} from "./button"
export function Review({run,act}:any){
 const [type,T]=useState(""),[field,F]=useState(""),[status,S]=useState(""),[page,P]=useState(0)
 const all=useMemo(()=>run.issues.map((x:any,i:number)=>({...x,i,type:x.type||(x.merge!=null?"Duplicate":x.reason.split(" · ")[0])})),[run])
 const entries=useMemo(()=>{
 const groups=new Map<string,any[]>()
 for(const x of all){
 if((type&&type!==x.type)||(field&&field!==x.field)||(status&&status!==x.decision))continue
 const key=x.field+" · "+x.type
 if(!groups.has(key))groups.set(key,[])
 groups.get(key)!.push(x)
 }
 return Array.from(groups.entries()).flatMap(([key,items])=>items.map(x=>({key,items,x})))
 },[all,type,field,status])
 const start=Math.min(page*25,Math.max(0,Math.floor((entries.length-1)/25)*25))
 const batch=(xs:any[])=>act("decide",Object.fromEntries(xs.map(x=>[x.i,{decision:"Approved",new:x.new}])))
 const allowed=(x:any)=>!(/\[private\]|\[\[P\d+\]\]/i.test(x.new))&&!x.sensitive&&x.merge==null&&x.decision==="Pending"&&x.new
 const high=entries.map((v:any)=>v.x).filter((x:any)=>allowed(x)&&x.confidence>=.9)
 const filter=(key:string,value:string,set:any)=><select aria-label={key} value={value} onChange={e=>{P(0);set(e.target.value)}}><option value="">All {key==="field"?"columns":key==="type"?"types":"statuses"}</option>{Array.from(new Set<string>(all.map((x:any)=>x[key]))).map(v=><option key={v}>{v}</option>)}</select>
 return <section><h2>Review {run.issues.length} findings</h2><p>{run.report}</p>
 <div className="line">{filter("type",type,T)}{filter("field",field,F)}{filter("decision",status,S)}
 <Button disabled={!high.length} onClick={()=>batch(high)}>Approve high confidence ({high.length})</Button></div>
 <div className="line"><Button variant="outline" disabled={!start} onClick={()=>P(start/25-1)}>Previous</Button>{entries.length? (start+1)+"–"+Math.min(start+25,entries.length)+" of "+entries.length:"No matching issues"}<Button variant="outline" disabled={start+25>=entries.length} onClick={()=>P(start/25+1)}>Next</Button></div>
 {entries.slice(start,start+25).map(({key,items,x}:any,j:number)=>{
 const group=!j||key!==entries[start+j-1].key
 const safe=group?items.filter(allowed):[]
 const merge=x.merge!=null
 return <div key={x.i}>{group&&<div className="line group"><b>{key} ({items.length})</b>{safe.length>1&&<Button onClick={()=>batch(safe)}>Approve group ({safe.length})</Button>}</div>}
 <div className="finding"><b>Row {x.row+1} · {x.field} · {x.decision}</b><p>{x.reason} · {Math.round(x.confidence*100)}% {x.sensitive?" · Individual approval required":""}</p>
 {merge&&x.pair&&<div className="comparison">{x.pair.map((r:any,i:number)=><div key={i}><b>{i?"Merge from":"Keep"}</b>{Object.entries(r).map(([k,v]:any)=><p key={k}>{k} · {v}</p>)}</div>)}</div>}
 <form className="line" onSubmit={e=>{e.preventDefault();if(merge&&!confirm("Merge these records? Nonempty values on the first record take priority."))return;act("decide",{[x.i]:{decision:"Approved",new:merge?x.old:new FormData(e.currentTarget).get("new")}})}}>
 {!merge&&<><del>{x.old||"Blank"}</del> → <input name="new" key={x.new} defaultValue={x.new} placeholder="Needs review" required/></>}
 <div><Button>{merge?"Merge":"Approve"}</Button><Button variant="outline" type="button" onClick={()=>act("decide",{[x.i]:{decision:"Rejected",new:x.new}})}>Reject</Button></div></form></div></div>})}</section>
}
