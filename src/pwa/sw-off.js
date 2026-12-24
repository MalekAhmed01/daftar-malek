// The off switch of sw.js: copy this file over sw.js and publish. It takes the worker and the page it kept off each device the next time
// the notebook is opened there; other copies (/test/, /beta/) have their own. The page registers it again on every load, which does no harm.
const CACHE = "daftar-offline:" + new URL("./", self.location).pathname;
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(caches.delete(CACHE).catch(() => {}).then(() => self.registration.unregister())));
