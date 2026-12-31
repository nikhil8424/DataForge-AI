export default {
  env: { NEXT_PUBLIC_ONLINE: process.env.VERCEL ? "1" : "" },
  async rewrites() {
    if (process.env.VERCEL) return [];
    return [
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8000/api/:path*",
      },
    ];
  },
};
