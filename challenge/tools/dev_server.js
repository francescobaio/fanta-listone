/* Local preview: node challenge/tools/dev_server.js, then open http://localhost:3000.
 * Serves public/ and the API with an in-memory database; voting is always open. */
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const lib = require("../api/_lib.js");
const { memoryRedis } = require("./memory_redis.js");

process.env.CHALLENGE_ALWAYS_OPEN = "1";
lib.redis = memoryRedis();
const routes = { "/api/state": require("../api/state.js"), "/api/vote": require("../api/vote.js") };
const PUBLIC = path.join(__dirname, "..", "public");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".png": "image/png" };
const PORT = Number(process.env.PORT || 3000);

http.createServer((req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  const handler = routes[url.pathname];
  if (handler) {
    let raw = "";
    req.on("data", (chunk) => { raw += chunk; });
    req.on("end", () => {
      req.query = Object.fromEntries(url.searchParams);
      req.body = raw ? JSON.parse(raw) : {};
      res.status = (code) => { res.statusCode = code; return res; };
      res.json = (body) => { res.setHeader("Content-Type", "application/json"); res.end(JSON.stringify(body)); };
      handler(req, res);
    });
    return;
  }
  const name = url.pathname === "/" ? "index.html" : path.normalize(url.pathname);
  /* Like cleanUrls on Vercel: /cambi serves cambi.html. */
  const file = path.join(PUBLIC, path.extname(name) ? name : `${name}.html`);
  if (!file.startsWith(PUBLIC) || !fs.existsSync(file)) { res.statusCode = 404; return res.end("not found"); }
  res.setHeader("Content-Type", TYPES[path.extname(file)] || "application/octet-stream");
  fs.createReadStream(file).pipe(res);
}).listen(PORT, () => console.log(`http://localhost:${PORT}`));
