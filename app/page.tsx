"use client";
import Workspace from "./workspace";
import { useState, useEffect } from "react";
async function api(path: string, data?: any) {
  const upload = data instanceof FormData;
  const r = await fetch("/api/" + path, {
    method: data ? "POST" : "GET",
    headers: {
      "x-omni": "1",
      ...(!upload ? { "content-type": "application/json" } : {}),
    },
    body: data ? (upload ? data : JSON.stringify(data)) : undefined,
  });
  const result = await r.json();
  if (!r.ok) {const fields=result.detail;throw Object.assign(Error(typeof fields==="string"?fields:"Check the highlighted fields."),{fields:typeof fields==="object"?fields:null})}
  return result;
}
const modules = { commerce: "E-commerce", crm: "CRM", supply: "Supply chain" };
export default function Home() {
  const [user, set] = useState<any>(),
    [signup, toggle] = useState(true),
    [error, err] = useState(""),
    [busy, wait] = useState(false);
  useEffect(() => {
    api("me")
      .then(set)
      .catch(() => set(null));
  }, []);
  if (user === undefined) return <p>Loading workspace…</p>;
  if (user)
    return (
      <Workspace
        user={user}
        api={api}
        logout={() => api("auth/logout", {}).then(() => set(null))}
      />
    );
  return (
    <main className="min-h-screen grid place-items-center">
      <form
        className="bg-white shadow-xl p-10 rounded-2xl w-[min(440px,95vw)]"
        onSubmit={async (e) => {
          e.preventDefault();
          let f = new FormData(e.currentTarget);
          wait(true);
          try {
            set(
              await api("auth/" + (signup ? "signup" : "login"), {
                ...Object.fromEntries(f),
                modules: f.getAll("modules"),
              }),
            );
          } catch (e: any) {
            err(e.message);
          } finally {
            wait(false);
          }
        }}
      >
        <b className="text-indigo-600">◈ OmniData AI</b>
        <h1>{signup ? "Create your workspace" : "Welcome back"}</h1>
        {signup && <input name="name" required placeholder="Company name" />}
        <input required type="email" name="email" placeholder="Work email" />
        <input
          type="password"
          required
          minLength={8}
          name="password"
          placeholder="Password · 8+ characters"
        />
        {signup &&
          Object.entries(modules).map(([k, v]) => (
            <label key={k}>
              <input type="checkbox" name="modules" value={k} defaultChecked />{" "}
              {v}
            </label>
          ))}
        <p role="alert">{error}</p>
        <button disabled={busy}>
          {busy ? "Working…" : signup ? "Create workspace" : "Sign in"}
        </button>
        <button type="button" onClick={() => toggle(!signup)}>
          {signup ? "Already registered? Sign in" : "Create account"}
        </button>
      </form>
    </main>
  );
}
