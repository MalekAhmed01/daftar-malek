/* ===== opens with no network (#42) ===== */
/* the worker is src/pwa/sw.js, published next to each copy's index.html. A browser that refuses it (private mode, a saved file) keeps working as before */
if("serviceWorker" in navigator&&window.isSecureContext&&/^https?:$/.test(location.protocol))
  addEventListener("load",()=>navigator.serviceWorker.register("sw.js").catch(()=>{}));
