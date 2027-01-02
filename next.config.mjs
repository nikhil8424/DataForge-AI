const desktop = !!process.env.OMNI_DESKTOP;
export default {
  env: { NEXT_PUBLIC_ONLINE: process.env.VERCEL ? "1" : "", NEXT_PUBLIC_DESKTOP: desktop ? "1" : "" },
  // The Windows app has no Node.js, so its pages are plain files. See build-exe.ps1.
  ...(desktop && { output: "export", distDir: ".next-desktop" }),
  async rewrites() {
    if (process.env.VERCEL || desktop) return [];
    return [
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8000/api/:path*",
      },
    ];
  },
};
