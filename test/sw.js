// The notebook opens with no network (#42). The same file sits next to every copy's index.html (/, /test/, /beta/, a preview).
// It answers only for its own page, its own icons and manifest, and the fonts. Everything else (the data calls, the other copies
// under this folder, the new-version check) goes to the network as if there were no worker.
// A kept page opens at once; the new one is fetched behind it and shown on the next open, or after «حدّث» on the new-version bar.
// So a deploy needs no version number here. With no kept page it comes from the network. When the kept page cannot be brought up
// to date (the address has moved, or there is no room for the new page), or it is older than FRESH, the next open asks the network first, and shows the kept page
// if that fails or has not sent the whole page within WAIT ms.
// To switch it off for everyone, publish sw-off.js under this file's name: deleting the file is not enough.
const HOME = new URL("./", self.location).href, WAIT = 4000;
// a page kept longer ago can be many versions old, and it writes to the same account as today's
const FRESH = 7 * 864e5;
const recent = res => Date.now() - Date.parse(res.headers.get("date")) < FRESH;   // no date: not recent
const CACHE = "daftar-offline:" + new URL(HOME).pathname;   // the storage is shared by the whole site: one cache per copy
// kept beside the page: "ask the network first next time". askNow says the same when there is no room even for that, while this worker lives.
const ASK = HOME + "ask-first";
let askNow = false;
const ASSETS = ["manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"].map(f => HOME + f);
// an address that became src/pwa/moved.html: what is kept stays the notebook, because the main address may not have been opened on this device yet
const moved = async res => (await res.text()).slice(0, 1000).includes('name="daftar-moved"');
// that page is small and comes at once, also on a line too weak for the page it sends to: it is shown in place of a kept notebook only when that one has arrived
const reached = () => fetch(new URL("../", HOME), { cache: "no-cache" }).then(async res => { await res.blob(); return res.ok; }).catch(() => false);
const FONTS = ["https://fonts.googleapis.com/", "https://fonts.gstatic.com/"];

self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(async c => {
  const res = await fetch(new Request(HOME, { cache: "reload" }));
  if (!res.ok) throw new Error("no page");                                       // without the page there is nothing to install
  if (await moved(res.clone())) await askFirst(c);
  else { await c.put(HOME, res); await c.delete(ASK); }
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

// a press on a notification (67_session_alert.js) shows this copy's page, and opens it when it is closed
self.addEventListener("notificationclick", e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(l => {
    const mine = l.find(c => [HOME, HOME + "index.html"].includes(c.url.split(/[?#]/)[0]));
    return mine ? mine.focus() : self.clients.openWindow(HOME);
  }));
});

const later = (ms, v) => new Promise(ok => setTimeout(() => ok(v), ms));
// the cache and the copy kept in it, or {} when the browser's storage fails or does not answer (Safari's can stall)
const look = key => Promise.race([caches.open(CACHE).then(async c => ({ c, old: await c.match(key, { ignoreVary: true }), ask: await c.match(ASK) })).catch(() => ({})), later(1500, {})]);
const keep = (e, c, key, res) => e.waitUntil(c.put(key, res).catch(() => {}));   // full storage: the answer still reaches the page

const askFirst = c => { askNow = true; return c.put(ASK, new Response("")).catch(() => {}); };
// what a good answer for the page changes on the device. The old page is never dropped: with no network it is all there is.
async function note(c, res, gone) {
  if (gone) return askFirst(c);
  try { await c.put(HOME, res); } catch (_) { return askFirst(c); }              // no room
  askNow = false;
  await c.delete(ASK);
}
async function page(e) {
  const raw = fetch(e.request, { cache: "no-cache" });                          // first: nothing the storage does may delay it
  const store = look(HOME);
  const net = raw.then(async res => {
    const { c, old } = await store;
    if (old && res.status >= 400) return old.clone();                            // a server error, too many requests, or a bad publish (404)
    if (old && (res.type === "opaqueredirect" || res.redirected)) e.waitUntil(askFirst(c));   // the server sends to another address
    if (!res.ok || res.redirected || !c) return res;
    // with a kept copy, take the new page only when all of it has arrived: a connection that stops half way keeps the old one
    const full = old ? new Response(await res.blob(), { status: res.status, statusText: res.statusText, headers: res.headers }) : res;
    const copy = full.clone(), gone = moved(full.clone());
    e.waitUntil(gone.then(m => note(c, copy, m)).catch(() => {}));
    if (old && await gone && !await reached()) return old.clone();
    return full;
  });
  e.waitUntil(net.catch(() => {}));                                              // the answer still updates the kept page
  const { old, ask } = await store;
  if (!old) return net;
  if (!ask && !askNow && recent(old)) return old.clone();
  return Promise.race([net.catch(() => old.clone()), later(WAIT).then(() => old.clone())]);
}
// the new-version check: what it saw is kept before the page hears of it, so that «حدّث» opens it (on a slow line the page waits 1.5 s at most)
async function check(e) {
  const res = await fetch(e.request);
  if (res.ok && !res.redirected) {
    const copy = res.clone(), gone = moved(res.clone());
    const saved = Promise.all([look(HOME), gone]).then(([{ c }, m]) => c && note(c, copy, m)).catch(() => {});
    e.waitUntil(saved);
    await Promise.race([saved, later(1500)]);
  }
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
