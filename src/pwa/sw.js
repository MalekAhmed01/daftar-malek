// The notebook opens with no network (#42). The same file sits next to every copy's index.html (/, /test/, /beta/, a preview).
// It answers only for its own page, its own icons and manifest, and the fonts. Everything else (the data calls, the other copies
// under this folder, the new-version check) goes to the network as if there were no worker.
// The page is network first: online nothing changes; the kept copy is used only when the server cannot be reached,
// answers with an error, or has not sent the whole page within WAIT ms. So a deploy needs no version number here.
// To switch it off for everyone, publish sw-off.js under this file's name: deleting the file is not enough.
const HOME = new URL("./", self.location).href, WAIT = 4000;
const CACHE = "daftar-offline:" + new URL(HOME).pathname;   // the storage is shared by the whole site: one cache per copy
const ASSETS = ["manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"].map(f => HOME + f);
// an address that became src/pwa/moved.html: what is kept stays the notebook, because the main address may not have been opened on this device yet
const moved = async res => (await res.text()).slice(0, 1000).includes('name="daftar-moved"');
// that page is small and comes at once, also on a line too weak for the page it sends to: it is shown in place of a kept notebook only when that one has arrived
const reached = () => fetch(new URL("../", HOME), { cache: "no-cache" }).then(async res => { await res.blob(); return res.ok; }).catch(() => false);
const FONTS = ["https://fonts.googleapis.com/", "https://fonts.gstatic.com/"];

self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(async c => {
  const res = await fetch(new Request(HOME, { cache: "reload" }));
  if (!res.ok) throw new Error("no page");                                       // without the page there is nothing to install
  if (!await moved(res.clone())) await c.put(HOME, res);
  await Promise.allSettled(ASSETS.map(u => c.add(new Request(u, { cache: "reload" }))));
  await self.skipWaiting();
})));
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));

self.addEventListener("fetch", e => {
  const r = e.request, url = r.url.split(/[?#]/)[0], mine = url === HOME || url === HOME + "index.html";
  if (r.method !== "GET") return;
  // the worker must never be the reason the page does not open: when the browser's cache storage fails, go to the network
  const answer = (p, req) => e.respondWith(p.catch(() => fetch(req)));
  if (r.mode === "navigate") { if (mine) answer(page(e), r); }
  else if (mine) answer(check(e), r);                                           // the new-version check: keep what it saw, so «حدّث» gets it
  else if (ASSETS.includes(r.url)) answer(kept(e, r.url, r), r);
  else if (url.startsWith(HOME + "vendor/")) answer(kept(e, r.url, r), r);   // pdf.js and CodeMirror: a folder per version, kept for offline reading
  // cors, not the page's no-cors request: an opaque answer cannot be checked, and costs much more storage
  else if (FONTS.some(f => r.url.startsWith(f))) answer(kept(e, r.url, new Request(r.url, { mode: "cors", credentials: "omit" })), r);
});

const later = (ms, v) => new Promise(ok => setTimeout(() => ok(v), ms));
// the cache and the copy kept in it, or {} when the browser's storage fails or does not answer (Safari's can stall)
const look = key => Promise.race([caches.open(CACHE).then(async c => ({ c, old: await c.match(key, { ignoreVary: true }) })).catch(() => ({})), later(1500, {})]);
const keep = (e, c, key, res) => e.waitUntil(c.put(key, res).catch(() => {}));   // full storage: the answer still reaches the page

async function page(e) {
  const raw = fetch(e.request, { cache: "no-cache" });                          // first: nothing the storage does may delay it
  const store = look(HOME);
  const net = raw.then(async res => {
    const { c, old } = await store;
    if (old && res.status >= 400) return old.clone();                            // a server error, too many requests, or a bad publish (404)
    if (!res.ok || res.redirected) return res;
    // with a kept copy, take the new page only when all of it has arrived: a connection that stops half way shows the kept one
    const full = old ? new Response(await res.blob(), { status: res.status, statusText: res.statusText, headers: res.headers }) : res;
    if (old && await moved(full.clone()) && !await reached()) return old.clone();
    if (c) { const copy = full.clone(); e.waitUntil(moved(full.clone()).then(m => m || c.put(HOME, copy)).catch(() => {})); }   // full storage: the answer still reaches the page
    return full;
  });
  e.waitUntil(net.catch(() => {}));                                              // a slow answer still updates the kept page
  const { old } = await store;
  if (!old) return net;
  return Promise.race([net.catch(() => old.clone()), later(WAIT).then(() => old.clone())]);
}
async function check(e) {
  const res = await fetch(e.request);
  if (res.ok) { const copy = res.clone(); e.waitUntil(moved(res.clone()).then(async m => { const { c } = m ? {} : await look(HOME); return c && c.put(HOME, copy); }).catch(() => {})); }
  return res;
}
// icons, manifest and fonts: the kept one at once, refreshed for next time
async function kept(e, key, req) {
  const { c, old } = await look(key);
  const net = fetch(req).then(res => { if (res.ok && c) keep(e, c, key, res.clone()); return res; });
  if (!old) return net;
  e.waitUntil(net.catch(() => {}));
  return old;
}
