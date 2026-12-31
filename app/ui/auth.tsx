"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ShieldCheck, Undo2, UserCheck } from "lucide-react";
import { api } from "./api";
import { Brand } from "./brand";
import { Button } from "./button";
import { ThemeButton } from "./theme";

const modules = {
  commerce: ["E-commerce", "Products, suppliers, prices, stock"],
  crm: ["CRM", "Customers, leads, sales pipeline"],
  supply: ["Supply chain", "Warehouses, orders, shipments"],
};
export function Auth({ signup }: { signup: boolean }) {
  const router = useRouter();
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [invite, setInvite] = useState(""),
    [company, setCompany] = useState("");
  useEffect(() => {
    const token = signup ? new URLSearchParams(location.search).get("invite") : "";
    if (!token) {
      api("me").then(() => router.replace("/workspace")).catch(() => {});
      return;
    }
    setInvite(token);
    api("invite/" + encodeURIComponent(token))
      .then((x) => setCompany(x.company))
      .catch((e) => setError(e.message));
  }, [signup, router]);
  return (
    <main className="auth">
      <div className="auth-top"><Brand /><ThemeButton /></div>
      <div className="auth-grid">
        <form
          className="glass auth-card"
          onSubmit={async (e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            setBusy(true);
            setError("");
            try {
              await api("auth/" + (signup ? "signup" : "login"), {
                ...Object.fromEntries(f),
                modules: f.getAll("modules"),
                ...(invite ? { invite } : {}),
              });
              router.replace("/workspace");
            } catch (x: any) {
              setError(x.message);
              setBusy(false);
            }
          }}
        >
          <h1>{!signup ? "Welcome back" : invite ? "Join " + (company || "a workspace") : "Create your workspace"}</h1>
          <p>
            {!signup
              ? "Log in to continue cleaning your data."
              : invite
                ? "Your team shares the same files, fixes and records."
                : "Free for up to 1,000 records. No card needed."}
          </p>
          {signup && !invite && (
            <label>Company name<input name="name" required maxLength={80} autoComplete="organization" /></label>
          )}
          <label>Work email<input required type="email" name="email" autoComplete="email" /></label>
          <label>
            Password
            <input type="password" required minLength={8} name="password" autoComplete={signup ? "new-password" : "current-password"} />
            {signup && <small>At least 8 characters</small>}
          </label>
          {signup && !invite && (
            <fieldset className="choices">
              <legend>What do you work with?</legend>
              {Object.entries(modules).map(([k, [name, about]]) => (
                <label key={k} className="choice">
                  <input type="checkbox" name="modules" value={k} defaultChecked />
                  <span><b>{name}</b><small>{about}</small></span>
                </label>
              ))}
            </fieldset>
          )}
          {error && <p className="error" role="alert">{error}</p>}
          <Button disabled={busy}>{busy ? "One moment…" : !signup ? "Log in" : invite ? "Join workspace" : "Create workspace"}</Button>
          <p className="center">
            {signup ? <>Already have an account? <Link href="/login">Log in</Link></> : <>New here? <Link href="/signup">Create a workspace</Link></>}
          </p>
        </form>
        <ul className="promises">
          <li><UserCheck /><span><b>You approve every change</b>Nothing in your data changes until you say yes.</span></li>
          <li><Undo2 /><span><b>Every import can be undone</b>Your original file is always kept.</span></li>
          <li><ShieldCheck /><span><b>Personal details are masked</b>Emails, phone numbers and customer names are hidden before AI sees your data.</span></li>
        </ul>
      </div>
    </main>
  );
}
