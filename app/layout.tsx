import "@fontsource-variable/onest/index.css";
import "@fontsource-variable/jetbrains-mono/index.css";
import "./style.css";
import type { Metadata, Viewport } from "next";

export const metadata: Metadata = {
  title: { default: "DataForge-AI: clean business data you can trust", template: "%s · DataForge-AI" },
  description:
    "Upload messy spreadsheets. AI finds the mistakes, you approve the fixes, and clean data goes straight to work.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1 };

const theme = `try{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t}catch(e){}`;

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <script dangerouslySetInnerHTML={{ __html: theme }} />
        <div className="ambient" aria-hidden="true"><i /><i /><i /></div>
        {children}
      </body>
    </html>
  );
}
