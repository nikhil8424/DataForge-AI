import fs from "node:fs"
import {expect,test} from "@playwright/test"
import {randomUUID} from "node:crypto"


for(const mode of ["Balanced","High Accuracy"]){
 test(mode+" • preserve the customer through approval, scripts, export and rollback",async({page})=>{
  test.skip(process.env.OMNI_CHECK_MODES!=="1","Explicit final provider check only")
  const btn=(name:string)=>page.getByRole("button",{name,exact:true}).first()
  const click=async(name:string)=>btn(name).click({timeout:40000})
  const act=async(name:string)=>{
    let posted=false
    const mark=(res:any)=>{if(res.url().includes("/api/action/")&&res.ok())posted=true}
    page.on("response",mark)
    const final=page.waitForResponse(async res=>{
      if(!posted||!res.url().includes("/api/run/")||!res.ok())return false
      try{return (await res.json()).status!=="Queued"}catch{return false}
    },{timeout:120000})
    await click(name)
    if(name==="Roll back import")await click("Undo import")
    const result=await (await final).json()
    page.off("response",mark)
    expect(result.status).not.toBe("Paused")
    expect(result.error||"").toBe("")
    await expect(page.locator("fieldset")).toBeEnabled()
    return result
  }
  await page.goto("/signup")
  await page.locator("[name=name]").fill("Synthetic QA")
  await page.locator("[name=email]").fill(randomUUID()+"@example.invalid")
  await page.locator("[name=password]").fill(randomUUID())
  await click("Create workspace")
  const ai=mode==="Balanced"?"Claude":"Gemini"
  if(ai==="Gemini"){
   await click("Settings")
   await page.locator("[name=ai]").selectOption("web")
   await expect(page.getByText("AI choice saved")).toBeVisible()
  }
  await click("Import data")
  await page.locator("[name=domain]").selectOption("crm")
  await page.locator("[name=entity]").selectOption("customers")
  await page.locator("[name=mode]").selectOption(mode)
  await expect(page.getByText("Checked by "+ai)).toBeVisible()
  await page.locator("[type=file]").setInputFiles({name:"addresses.csv",mimeType:"text/csv",buffer:Buffer.from("Name,Email,City,Phone\nMira Test,CUSTOMER@EXAMPLE.ORG,Bangalore,9876543210\n")})
  await click("Upload and profile")
  const mapped=await act("Suggest with AI")
  if(mode==="High Accuracy")expect(mapped.reviewer).toBe("same-provider review")
  await expect(page.getByText("AI used: "+ai)).toBeVisible()
  await expect(page.locator(".line select")).toHaveCount(4)
  const checked=await act("Confirm and analyze")
  expect(checked.mode).toBe(mode)
  expect(checked.issues.some((x:any)=>x.field==="email"&&x.new==="customer@example.org")).toBeTruthy()
  await page.locator("details.studio > summary").click()
  await page.locator("textarea").fill("SELECT name, email, city, phone FROM data")
  expect((await act("Test on copy")).preview).toBe(0)
  await page.locator("[name=language]").selectOption("Python")
  await page.locator("textarea").fill("def clean(rows):\n    return [dict(row) for row in rows]")
  expect((await act("Test on copy")).preview).toBe(0)
  const approved=await act("Approve high confidence (1)")
  expect(approved.issues.find((x:any)=>x.field==="email").decision).toBe("Approved")
  await page.getByLabel("decision",{exact:true}).selectOption("Pending")
  await act("Approve")
  await act("Apply approved fixes and load data")
  const dl=page.waitForEvent("download")
  await page.getByText("Download clean CSV").click()
  const csv=fs.readFileSync(await (await dl).path(),"utf8")
  expect(csv).toContain("customer@example.org,Bengaluru")
  expect(csv).not.toMatch(/\[private\]|\[\[P\d+\]\]/i)
  const pdf=page.waitForEvent("popup")
  await page.getByText("Print / Save as PDF").click()
  const report=await pdf
  await expect(report.getByRole("heading",{name:"Data quality report"})).toBeVisible()
  expect(await report.locator("progress").count()).toBeGreaterThan(2)
  await expect(report.locator("body")).toContainText("customer@example.org")
  const bytes=await report.pdf({format:"A4",printBackground:true})
  expect(bytes.subarray(0,4).toString()).toBe("%PDF")
  fs.writeFileSync("test-results/"+mode.replaceAll(" ","-")+"-print.pdf",bytes)
  console.log(mode,"print bytes",bytes.length)
  await report.close()
  await click("CRM")
  await expect(page.getByRole("cell",{name:"customer@example.org",exact:true})).toBeVisible()
  await click("Runs");await click("Open");await act("Roll back import")
  await click("CRM")
  await expect(page.getByText("customers · 0",{exact:true})).toBeVisible()
 })
}
