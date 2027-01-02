import Link from "next/link";
import { desktop } from "./format";
export function Mark() {
  return (
    <svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true">
      <rect width="32" height="32" rx="10" fill="var(--accent)" />
      <path d="M8 11h11a5 5 0 0 1 0 10H8" fill="none" stroke="var(--on-accent)" strokeWidth="3" strokeLinecap="round" />
      <path d="M8 16h9" stroke="var(--on-accent)" strokeOpacity=".6" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}
export function Brand({ href = desktop ? "/workspace" : "/" }: { href?: string }) {
  return (
    <Link href={href} className="brand">
      <Mark /> DataForge-AI
    </Link>
  );
}
