import {test,expect} from "@playwright/test"
import {randomUUID} from "node:crypto"
import fs from "node:fs"
test("workspace through rollback",async({page})=>{
 const replay=process.env.OMNI_REPLAY_SQL==="1"
 const sqlOnly=process.env.OMNI_SQL_CHECK==="1"
 const live=process.env.OMNI_FINAL==="1"
 const click=async(name:string)=>page.getByRole("button",{name,exact:true}).first().click({timeout:60000})
 const errors:string[]=[]
 page.on("response",async r=>{
 if(r.url().includes('/api/run/')&&r.status()===200&&live){
 try{const x=await r.json();if(x.status==="Review")console.log("Review result",x.language,x.preview,x.error||"ok",x.issues.filter((i:any)=>i.reason!=="Script preview").map((i:any)=>[i.field,i.new,i.reason].join(":")).join(" | ").slice(0,650))
 if(x.status==="Paused")console.log("Paused")
 }catch{}
 }
 if(r.url().includes("/action/"))console.log("Action",r.url().split("/").pop(),r.status())
 })
 page.on("request",r=>{if(r.url().includes("undefined"))errors.push("missing id")})
 await page.goto("/signup")
 await page.locator('[name=name]').fill("Review Lab")
 await page.locator('[name=email]').fill(randomUUID()+"@example.invalid")
 await page.locator('[name=password]').fill(randomUUID())
 await click("Create workspace")
 await click("Import data")
 await page.locator('[name=entity]').selectOption("products")
 if(live&&!sqlOnly)await page.locator('[name=mode]').selectOption("Balanced")
 await page.locator('[type=file]').setInputFiles((live||replay)?"browser/check.csv":{name:"trial.csv",mimeType:"text/csv",buffer:Buffer.from("sku,product,price,category\nTEST-42,Notebook,INR 3k,Paper")})
 await click("Upload and profile")
 const action=async(name:string)=>{
 const final=page.waitForResponse(async response=>{
 if(!response.url().includes("/api/run/")||!response.ok())return false
 try{return (await response.json()).status!=="Queued"}catch{return false}
 },{timeout:180000})
 await click(name)
 if(name==="Roll back import")await click("Undo import")
 await final
 await expect(page.locator("fieldset")).toBeEnabled()
 }
 if(live&&!sqlOnly&&process.env.OMNI_SCRIPT_CHECK!=="1"){await action("Suggest with AI");await expect(page.getByText("Confirm and analyze").or(page.getByText("Resume",{exact:true}))).toBeVisible()
 if(await page.getByText("Resume",{exact:true}).count())await action("Continue with local results")}
 await expect.poll(()=>page.locator('.line select').evaluateAll(els=>els.map(x=>(x as HTMLSelectElement).value)),{timeout:60000}).toEqual(["sku","product","price","category"])
 console.log("All four mappings confirmed")
 await action("Confirm and analyze")
 await expect(page.locator("details.studio").or(page.getByRole("button",{name:"Resume",exact:true}))).toBeVisible()
 if(await page.getByRole("button",{name:"Resume",exact:true}).count())await action("Continue with local results")
 if(await page.locator("details.studio").count())await page.locator("details.studio > summary").click()
 if(live){
  if(sqlOnly)await page.locator("[name=script_ai]").check()
  await expect(page.locator("#generate")).toBeEnabled()
  for(const lang of (sqlOnly?["SQL"]:["SQL","Python"])){
   await page.locator('[name=language]').selectOption(lang)
   await page.locator('[name=request]').fill("Convert monetary amounts to plain rupees and normalize product capitalization")
   await action("Generate with AI")
   await expect(page.locator('textarea')).toBeVisible()
   await expect(page.locator("#test")).toBeEnabled()
   console.log(lang,await page.locator("textarea").inputValue().then(t=>t.length),await page.locator(".error").allTextContents())
   const response=page.waitForResponse(r=>r.url().endsWith("/test"))
   await click("Test on copy")
   const tested=await response
   console.log(lang,"sandbox status",tested.status()); if(!tested.ok())errors.push(lang+" test failed")
   await expect(page.locator("fieldset")).toBeEnabled()
  }
 }else if(replay){
  const source=fs.readFileSync("browser/generated-preview.sql","utf8").trim()
  await page.locator("textarea").fill(source)
  await action("Test on copy")
  await expect(page.getByText(/script changes across 3 rows/)).toBeVisible()
  console.log("Saved Gemini SQL passed on the three source rows")
 }else if(!live){
 await action("Approve")
 await action("Test on copy")
 }
 if(live||replay){
  for(const value of ["45000","1500","150000"]){
   const field=page.locator('input[name=new][value="'+value+'"]').first()
   if(await field.count()){
  const done=page.waitForResponse(r=>r.url().endsWith('/api/runs'))
  await field.locator("..").getByRole("button",{name:"Approve",exact:true}).click();await done; await expect(page.locator("fieldset")).toBeEnabled()
  }
  }
 }
 await action("Apply approved fixes and load data")
 const download=page.waitForEvent("download")
 await page.getByText("Download clean CSV").click()
 const csv=fs.readFileSync(await (await download).path(),"utf8")
 console.log(csv)
 await click("E-commerce")
 await click("products")
 await expect(page.getByRole("cell",{name:(live||replay)?"A1":"TEST-42",exact:true})).toBeVisible()
 await click("Runs"); await click("Open")
 await action("Roll back import")
 await expect(page.locator("details.studio").or(page.getByRole("button",{name:"Resume",exact:true}))).toBeVisible()
 if(await page.getByRole("button",{name:"Resume",exact:true}).count())await action("Continue with local results")
 expect(errors).toEqual([])
 for(const v of ((live||replay)?["45000","1500","150000"]:["3000"]))expect(csv).toContain(","+v+",")
})
