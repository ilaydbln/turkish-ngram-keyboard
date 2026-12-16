// Service worker: caches the app so it opens offline after the first visit.
// Bump CACHE when docs/index.html changes so users get the new version.
const CACHE = "ngram-klavye-v1";
const FILES = ["./", "index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-maskable-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Network first for the page (so updates show up), cache as offline fallback; cache first for everything else.
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const sayfa = e.request.mode === "navigate";
  e.respondWith(sayfa
    ? fetch(e.request).then(r => { const k = r.clone(); caches.open(CACHE).then(c => c.put(e.request, k)); return r; })
        .catch(() => caches.match(e.request).then(r => r || caches.match("index.html")))
    : caches.match(e.request).then(r => r || fetch(e.request).then(res => {
        if (res.ok && new URL(e.request.url).origin === location.origin) { const k = res.clone(); caches.open(CACHE).then(c => c.put(e.request, k)); }
        return res;
      })));
});
