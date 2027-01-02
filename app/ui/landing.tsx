"use client";
import Link from "next/link";
import { ArrowRight, Boxes, Check, Contact, FileCode2, History, ShieldCheck, ShoppingBag, Undo2, UserCheck, Users } from "lucide-react";
import { maxMB } from "./format";
import { Brand } from "./brand";
import { Button } from "./button";
import { Lens } from "./lens";
import { useLiquid } from "./liquid";
import { ThemeButton } from "./theme";

const steps = [
  ["Upload a file", "Drop in a CSV or Excel sheet. Your original is stored untouched."],
  ["Match the columns", "“Rate” becomes price, “Town” becomes city. Correct anything that looks wrong."],
  ["Review the fixes", "See each old and new value with a reason. Approve one, a group, or none."],
  ["Use the clean data", "Approved rows load into your product, customer or order screens."],
];
const modules = [
  [ShoppingBag, "E-commerce", "One catalogue from many suppliers. Compare supplier prices and spot low stock."],
  [Contact, "CRM", "Find duplicate customers, bad phone numbers and misspelt cities before you call or email."],
  [Boxes, "Supply chain", "Grams, quintals and tonnes become kilograms. Track orders and shipments by warehouse."],
] as const;
const plans = [
  ["Starter", "₹0", "1,000", ["All three modules", "AI suggestions", "Undo any import"]],
  ["Professional", "₹1,499", "25,000", ["Everything in Starter", "25 times more records", "Room for monthly supplier files"]],
  ["Enterprise", "₹7,999", "1,00,000", ["Everything in Professional", "The highest record limit", "Room for several branches"]],
] as const;
const faq = [
  ["Will AI change my data without asking?", "No. AI only suggests. Prices, merges and script changes each need their own approval, and you can undo the whole import."],
  ["What does the AI see?", "Emails, phone numbers and customer names are masked first. Product names, categories, cities and numbers are sent so they can be checked. The masking can miss details in unusual columns, so use sample data in this demo."],
  ["What happens when the answer isn’t in the file?", "It is marked “needs review”. A missing phone number stays missing until you fill it in."],
  ["Which files can I use?", `CSV and Excel files up to ${maxMB} MB and 100 columns.`],
  ["Can I use my own Claude or ChatGPT?", "Yes, when you run DataForge-AI on your own computer. It finds Claude Code or Codex there and uses it with your own account, so no key is needed. The website cannot do this, because a website cannot start programs on your computer."],
  ["Can I use it without AI?", "Yes. “Rules only” mode fixes prices, units, dates and known spellings without making any AI calls."],
];
export function Landing() {
  const { ref, filter } = useLiquid<HTMLElement>(14, 60);
  return (
    <div className="site">
      <header className="site-nav glass liquid" ref={ref as any}>
        <Brand />
        <nav aria-label="Main">
          <a href="#how">How it works</a>
          <a href="#modules">Modules</a>
          <a href="#pricing">Pricing</a>
          <a href="#questions">Questions</a>
        </nav>
        <div className="row">
          <ThemeButton />
          <Link className="nav-login" href="/login">Log in</Link>
          <Button asChild><Link href="/signup">Start free</Link></Button>
        </div>
      </header>
      {filter}
      <main>
        <section className="hero">
          <h1>Messy data in.<br />Trusted data out.</h1>
          <p>DataForge-AI finds the mistakes in your spreadsheets, suggests each fix with a reason, and changes nothing until you approve.</p>
          <div className="row center">
            <Button asChild className="big"><Link href="/signup">Clean your first file <ArrowRight size={18} /></Link></Button>
            <Button asChild variant="outline" className="big"><a href="#how">See how it works</a></Button>
          </div>
          <Lens />
        </section>

        <section id="how" className="band">
          <h2>From upload to usable in four steps</h2>
          <ol className="steps">
            {steps.map(([t, d]) => <li key={t}><b>{t}</b><p>{d}</p></li>)}
          </ol>
        </section>

        <section id="modules" className="band split">
          <div>
            <h2>Clean data that goes straight to work</h2>
            <p>Other tools hand you back a file. Here, approved rows open in a working module where your team can search, edit and add to them.</p>
            <p>Finance, real estate, recruitment and education files can be cleaned and exported with ready templates.</p>
          </div>
          <div className="module-list">
            {modules.map(([Icon, t, d]) => (
              <div key={t} className="glass"><Icon aria-hidden="true" /><div><h3>{t}</h3><p>{d}</p></div></div>
            ))}
          </div>
        </section>

        <section className="band control">
          <h2>AI suggests. People decide.</h2>
          <div className="control-grid">
            <p><UserCheck /><b>Approval on every change</b>Money and merges are always approved one by one.</p>
            <p><Undo2 /><b>Undo a whole import</b>Go back to the review as if it never ran.</p>
            <p><FileCode2 /><b>Scripts tested on a copy</b>Scripts run on a copy of your file, with no internet.</p>
            <p><History /><b>A record of who did what</b>Every approval, import and rollback is logged.</p>
            <p><ShieldCheck /><b>Personal details masked</b>Contact details are hidden before AI is used.</p>
            <p><Users /><b>One workspace for the team</b>Invite people with a private link.</p>
          </div>
        </section>

        <section className="band proof">
          <p className="figure">0 wrong fixes<span>in 130 suggestions</span></p>
          <p>
            We tested the built-in rules on 360 made-up rows with 240 planted mistakes. They found 221 of them, and all 130 fixes they suggested were right.
            They also flagged 30 correct values for a second look, which is why you always get the final say.
          </p>
        </section>

        <section id="pricing" className="band">
          <h2>Pay for the records you clean</h2>
          <p>Planned monthly prices. This is a demo, so no payment is taken.</p>
          <div className="plans">
            {plans.map(([name, price, records, list]) => (
              <div key={name} className={"glass plan" + (name === "Professional" ? " plan-main" : "")}>
                <h3>{name}</h3>
                <p className="price">{price}<span> a month</span></p>
                <p><b>{records}</b> records</p>
                <ul>{list.map((x) => <li key={x}><Check size={17} />{x}</li>)}</ul>
                <Button asChild variant={name === "Professional" ? "default" : "outline"}><Link href="/signup">{name === "Starter" ? "Start free" : "Try " + name}</Link></Button>
              </div>
            ))}
          </div>
        </section>

        <section id="questions" className="band faq">
          <h2>Questions people ask</h2>
          <div>{faq.map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}</div>
        </section>

        <section className="band last">
          <h2>Bring your messiest spreadsheet.</h2>
          <Button asChild className="big"><Link href="/signup">Create a free workspace <ArrowRight size={18} /></Link></Button>
        </section>
      </main>
      <footer><Brand /><p>A college GenAI project on automated data cleaning. Use sample data only.</p></footer>
    </div>
  );
}
