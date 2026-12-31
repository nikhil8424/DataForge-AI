import type { Metadata } from "next";
import { Landing } from "./ui/landing";
export const metadata: Metadata = {};
export default function Home() {
  return <Landing />;
}
