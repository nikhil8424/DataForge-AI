"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "../ui/api";
import { desktop } from "../ui/format";
import Workspace from "../ui/workspace";
export default function Page() {
  const router = useRouter();
  const [user, setUser] = useState<any>();
  const [error, setError] = useState("");
  useEffect(() => {
    api("me").then(setUser).catch((e) => (e.status === 401 ? router.replace("/login") : setError(e.message)));
  }, [router]);
  if (error) return <main className="loading"><p className="error" role="alert">{error}</p></main>;
  if (!user) return <main className="loading" role="status">Opening your workspace…</main>;
  return (
    <Workspace
      user={user}
      setUser={setUser}
      api={api}
      logout={() => api("auth/logout", {}).finally(() => router.replace(desktop ? "/login" : "/"))}
    />
  );
}
