// Test address: pages come from the running app, API calls go to the throwaway test server.
import http from "node:http";
http
  .createServer((req, res) => {
    const port = req.url.startsWith("/api/") ? 8012 : 3000;
    const up = http.request({ host: "127.0.0.1", port, path: req.url, method: req.method, headers: req.headers }, (r) => {
      res.writeHead(r.statusCode, r.headers);
      r.pipe(res);
    });
    up.on("error", () => res.writeHead(502).end());
    req.pipe(up);
  })
  .listen(3012, "127.0.0.1");
