// Static server for the built web app with /api proxy to the API (guide capture only).
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const root = process.env.GUIDE_WEB_DIST || 'source/apps/web/dist';
const apiPort = Number(process.env.GUIDE_API_PORT || 3300);
const mime = {'.html':'text/html','.js':'text/javascript','.css':'text/css','.png':'image/png','.svg':'image/svg+xml','.webmanifest':'application/manifest+json','.json':'application/json','.woff2':'font/woff2'};
http.createServer((req, res) => {
  if (req.url.startsWith('/api/')) {
    const p = http.request({host:'127.0.0.1', port:apiPort, path:req.url.slice(4), method:req.method, headers:req.headers},
      r => { res.writeHead(r.statusCode, r.headers); r.pipe(res); });
    p.on('error', e => { res.writeHead(502); res.end(String(e)); }); req.pipe(p); return;
  }
  let f = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) f = path.join(root, 'index.html');
  res.writeHead(200, {'content-type': mime[path.extname(f)] || 'application/octet-stream'});
  fs.createReadStream(f).pipe(res);
}).listen(3302, '127.0.0.1', () => console.log('guide web serving on 3302'));
