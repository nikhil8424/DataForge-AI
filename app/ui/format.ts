// The hosted version accepts smaller uploads. Only the developer version has Docker for Python scripts.
export const online = process.env.NEXT_PUBLIC_ONLINE === "1";
export const desktop = process.env.NEXT_PUBLIC_DESKTOP === "1";
export const languages = online || desktop ? ["SQL"] : ["SQL", "Python"];
export const maxMB = online ? 4 : 10;
export const title = (x: string) => x === "sku" ? "SKU" : x.replaceAll("_", " ").replace(/^./, (a) => a.toUpperCase());
export const label = (x: string) =>
  ({ commerce: "E-commerce", crm: "CRM", supply: "Supply chain" } as Record<string, string>)[x] || title(x);
export const count = (n: number) => Number(n || 0).toLocaleString("en-IN");
export const when = (seconds: number) =>
  new Date(seconds * 1000).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
export const aiNames: Record<string, string> = { claude: "Claude", codex: "ChatGPT", gemini: "Gemini", groq: "Groq", openrouter: "OpenRouter" };
export const statusText: Record<string, string> = {
  Mapping: "Match columns",
  Queued: "Working",
  Paused: "Paused",
  Review: "Ready to review",
  Applied: "Applied",
};
