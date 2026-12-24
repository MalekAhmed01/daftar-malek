/* ===== opens with no network (#42) ===== */
/* the worker is src/pwa/sw.js, published next to each copy's index.html. A preview gets none: it would stay on the device after the preview is closed. A browser that refuses it (private mode, a saved file) keeps working as before */
if("serviceWorker" in navigator&&window.isSecureContext&&/^https?:$/.test(location.protocol)&&!location.pathname.includes("/pr-preview/"))
  addEventListener("load",()=>navigator.serviceWorker.register("sw.js").catch(()=>{}));
