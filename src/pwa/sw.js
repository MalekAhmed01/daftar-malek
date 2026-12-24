// The notebook opens with no network (#42). The same file sits next to every copy's index.html (/, /test/, /beta/, a preview).
// It answers only for its own page, its own icons and manifest, and the fonts. Everything else (the data calls, the other copies
// under this folder, the new-version check) goes to the network as if there were no worker.
// The page is network first: online nothing changes; the kept copy is used only when the server cannot be reached,
// answers 5xx or 429, or has not sent the whole page within WAIT ms. So a deploy needs no version number here.
// To switch it off for everyone, publish a sw.js that calls self.registration.unregister(): deleting the file is not enough.
const HOME = new URL("./", self.location).href, WAIT = 4000;
const CACHE = "daftar-offline:" + new URL(HOME).pathname;   // the storage is shared by the whole site: one cache per copy
const ASSETS = ["manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"].map(f => HOME + f);
const FONTS = ["https://fonts.googleapis.com/", "https://fonts.gstatic.com/"];

self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(async c => {
  await c.add(new Request(HOME, { cache: "reload" }));                          // without the page there is nothing to install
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
  // cors, not the page's no-cors request: an opaque answer cannot be checked, and costs much more storage
  else if (FONTS.some(f => r.url.startsWith(f))) answer(kept(e, r.url, new Request(r.url, { mode: "cors", credentials: "omit" })), r);
});

const keep = (e, c, key, res) => e.waitUntil(c.put(key, res).catch(() => {}));   // full storage: the answer still reaches the page

async function page(e) {
  const c = await caches.open(CACHE), old = await c.match(HOME, { ignoreVary: true });
  const net = fetch(e.request, { cache: "no-cache" }).then(async res => {
    if (old && (res.status >= 500 || res.status === 429)) return old.clone();
    if (!res.ok || res.redirected) return res;
    // with a kept copy, take the new page only when all of it has arrived: a connection that stops half way shows the kept one
    const full = old ? new Response(await res.blob(), { status: res.status, statusText: res.statusText, headers: res.headers }) : res;
    keep(e, c, HOME, full.clone());
    return full;
  });
  if (!old) return net;
  e.waitUntil(net.catch(() => {}));                                              // a slow answer still updates the kept page
  return Promise.race([net.catch(() => old.clone()), new Promise(ok => setTimeout(() => ok(old.clone()), WAIT))]);
}
async function check(e) {
  const res = await fetch(e.request);
  if (res.ok) { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(HOME, copy)).catch(() => {})); }
  return res;
}
// icons, manifest and fonts: the kept one at once, refreshed for next time
async function kept(e, key, req) {
  const c = await caches.open(CACHE), old = await c.match(key, { ignoreVary: true });
  const net = fetch(req).then(res => { if (res.ok) keep(e, c, key, res.clone()); return res; });
  if (!old) return net;
  e.waitUntil(net.catch(() => {}));
  return old;
}
