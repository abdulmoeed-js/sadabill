// SadaBill service worker (pick 4, Dec 2026). Two jobs only, no offline caching of pages:
// 1. Makes SadaBill installable to the home screen.
// 2. Receives a bill photo shared from another app (Android share sheet -> SadaBill), keeps it in this
//    phone's own Cache Storage for a moment, and opens SadaBill, whose uploader picks it up and reads it.
//    The photo never leaves the phone until the uploader sends it, the same way a picked photo does.
var SHARE_CACHE = "sb-share", SHARED = "/sb-shared-bill";

self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) { e.waitUntil(self.clients.claim()); });

self.addEventListener("fetch", function (e) {
  var url = new URL(e.request.url);
  if (e.request.method !== "POST" || url.pathname !== "/share-target") return;  // everything else: network as usual
  e.respondWith((async function () {
    try {
      var form = await e.request.formData();
      var file = form.get("bill");
      if (file && file.size) {
        var cache = await caches.open(SHARE_CACHE);
        await cache.put(SHARED, new Response(file, {headers: {
          "Content-Type": file.type || "image/jpeg",
          "X-Name": encodeURIComponent(file.name || "Shared bill"),
          "X-Size": String(file.size)
        }}));
      }
    } catch (err) { /* fall through: open SadaBill anyway */ }
    return Response.redirect("/?shared=1", 303);
  })());
});
