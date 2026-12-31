import {test,expect} from "@playwright/test"
import {randomUUID} from "node:crypto"
import fs from "node:fs"
test("workspace through rollback",async({page})=>{
 const live=process.env.OMNI_FINAL==="1"
 const click=async(name:string)=>page.getByRole("button",{name,exact:true}).first().click({timeout:20000})
 const errors:string[]=[]
 page.on("request",r=>{if(r.url().includes("undefined"))errors.push("missing id")})
 page.on("dialog",d=>d.accept())
 await page.goto("/")
 await page.locator('[name=name]').fill("Review Lab")
 await page.locator('[name=email]').fill(randomUUID()+"@example.invalid")
 await page.locator('[name=password]').fill(randomUUID())
 await click("Create workspace")
 await click("Import data")
 await page.locator('[name=entity]').selectOption("products")
 if(live)await page.locator('[name=mode]').selectOption("Balanced")
 await page.locator('[type=file]').setInputFiles(live?"browser/check.csv":{name:"trial.csv",mimeType:"text/csv",buffer:Buffer.from("sku,product,price,category\nTEST-42,Notebook,INR 3k,Paper")})
 await click("Upload and profile")
 const action=async(name:string)=>{
 const done=page.waitForResponse(r=>r.url().includes("/api/run/")&&r.status()===200)
 await click(name);await done
 }
 if(live){await action("Suggest with AI");await expect(page.getByText("Confirm and analyze")).toBeVisible()}
 await expect(page.locator(".line select")).toHaveCount(4)
 const mapping=await page.locator('.line select').evaluateAll(els=>els.map(x=>(x as HTMLSelectElement).value))
 console.log("Mapping",mapping);expect(mapping).toEqual(["sku","product","price","category"])
 await action("Confirm and analyze")
 await expect(page.locator("textarea")).toBeVisible()
 if(live){
  for(const lang of ["SQL","Python"]){
   await page.locator('[name=language]').selectOption(lang)
   await page.locator('[name=request]').fill("Convert monetary amounts to plain rupees and normalize product capitalization")
   await action("Generate with AI")
   await expect(page.locator('textarea')).toBeVisible()
   console.log(lang,await page.locator("textarea").inputValue().then(t=>t.length),await page.locator(".error").allTextContents())
   await click("Test on copy")
   await expect(page.locator("fieldset")).toBeEnabled()
  }
 }else{
 await action("Approve")
 await action("Test on copy")
 }
 if(live){
  for(const value of ["45000","1500","150000"]){
   const field=page.locator('input[name=new][value="'+value+'"]').first()
   if(await field.count()){await field.locator("..").getByRole("button",{name:"Approve",exact:true}).click();await expect(page.locator('fieldset')).toBeEnabled()}
  }
 }
 await action("Apply approved fixes and load data")
 const download=page.waitForEvent("download")
 await page.getByText("Download clean CSV").click()
 const csv=fs.readFileSync(await (await download).path(),"utf8")
 console.log(csv)
 await click("E-commerce")
 await click("products")
 await expect(page.getByRole("cell",{name:live?"A1":"TEST-42",exact:true})).toBeVisible()
 await click("Runs"); await click("Open")
 await action("Roll back import")
 await expect(page.locator("textarea")).toBeVisible()
 expect(errors).toEqual([])
 expect(csv).toContain(live?"150000":"3000")
})
