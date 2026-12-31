export async function api(path: string, data?: any) {
  const upload = data instanceof FormData;
  let r: Response;
  try {
    r = await fetch("/api/" + path, {
      method: data ? "POST" : "GET",
      headers: { "x-omni": "1", ...(!upload ? { "content-type": "application/json" } : {}) },
      body: data ? (upload ? data : JSON.stringify(data)) : undefined,
    });
  } catch {
    throw Error("Cannot reach the server. Check that DataForge-AI is running, then try again.");
  }
  let result: any = null;
  try {
    result = await r.json();
  } catch {}
  if (r.ok) return result;
  const detail = result?.detail;
  const fields = detail && typeof detail === "object" && !Array.isArray(detail) ? detail : null;
  throw Object.assign(
    Error(
      typeof detail === "string"
        ? detail
        : fields
          ? "Check the highlighted fields."
          : "The server had a problem. Try again in a moment.",
    ),
    { fields, status: r.status },
  );
}
