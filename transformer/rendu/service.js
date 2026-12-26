// service.js : sert les fichiers du projet au navigateur de rendu, en local, le temps du rendu seulement. routes : { '/prefixe/': dossier }. Rend l'adresse.
const http = require('http'), fs = require('fs'), path = require('path');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' };
module.exports = routes => new Promise(ok => { const s = http.createServer((q, a) => {
  const u = decodeURIComponent(q.url.split('?')[0]), r = Object.keys(routes).find(k => u.startsWith(k)), f = r && path.join(routes[r], path.normalize('/' + u.slice(r.length)));
  if (!f || !fs.existsSync(f) || !fs.statSync(f).isFile()) { a.writeHead(404); return a.end(); }
  a.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream', 'content-length': fs.statSync(f).size, 'cache-control': 'no-store' }); fs.createReadStream(f).pipe(a);
}); s.listen(0, '127.0.0.1', () => { s.unref(); ok('http://127.0.0.1:' + s.address().port); }); });
