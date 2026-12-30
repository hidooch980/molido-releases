/* MOLIDO PWA service worker (customer + manager + warehouse + seller apps):
   app-shell cache only. API responses and authenticated requests are
   NEVER cached: prices/stock/orders are live, and a cached customer or
   manager response on a shared device is a data leak. Queued companion
   ops live in IndexedDB, never in this cache.
   Update policy: a new worker WAITS; it takes over only when the app
   posts MOLIDO_UPDATE_NOW after the user allows download/install and
   the signed manifest verified. First install activates immediately
   (no previous controller), which is the normal PWA path. */
const CACHE = 'molido-shell-v7-3.16.64';
const SHELL_FILES = [
  '',
  'mobile.html',
  'shop.html',
  'owner.html',
  'seller.html',
  'manifest.webmanifest',
  'manifest-mobile.webmanifest',
  'manifest-shop.webmanifest',
  'manifest-owner.webmanifest',
  'manifest-seller.webmanifest',
  'icons/molido-192.png',
  'icons/molido-512.png',
];
const shellUrls = () => SHELL_FILES.map((f) => new URL(f, self.registration.scope).href);

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((c) =>
      // Cache each shell file independently: one missing file must not
      // block installability of the other apps.
      Promise.all(shellUrls().map((u) => c.add(u).catch(() => undefined))),
    ),
  );
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'MOLIDO_UPDATE_NOW') {
    self.skipWaiting();
  }
  if (event.data && event.data.type === 'MOLIDO_CLEAR_CACHES') {
    // Logout / shared-device handover: drop every shell cache copy.
    event.waitUntil(
      caches.keys().then((keys) => Promise.all(keys.map((k) => caches.delete(k)))),
    );
  }
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

const STATIC_EXT = /\.(?:js|css|png|jpg|jpeg|webp|svg|ico|woff2?|webmanifest)$/;

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET') return;
  // Cross-origin: never intercepted, never cached.
  if (url.origin !== self.location.origin) return;
  // API and authenticated requests: network only. No cache read, no
  // cache write — customer/manager data must not persist in Cache Storage.
  if (
    url.pathname.startsWith('/api/') ||
    url.pathname.includes('/api/') ||
    event.request.headers.has('authorization') ||
    event.request.headers.has('x-customer-token')
  ) {
    return;
  }
  // Signed update manifests and app HTML: always freshest first so a new
  // signed version is seen at once; cache only as offline fallback.
  if (
    url.pathname.endsWith('-update.json') ||
    url.pathname.endsWith('.html') ||
    url.pathname.endsWith('/')
  ) {
    event.respondWith(
      fetch(event.request)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(event.request, copy));
          }
          return res;
        })
        .catch(() => caches.match(event.request)),
    );
    return;
  }
  // Only same-origin static build assets and icons are cache-first.
  // Anything else (unknown paths, JSON data) goes to the network.
  if (!STATIC_EXT.test(url.pathname)) return;
  event.respondWith(
    caches.match(event.request).then(
      (hit) =>
        hit ||
        fetch(event.request)
          .then((res) => {
            if (res.ok) {
              const copy = res.clone();
              caches.open(CACHE).then((c) => c.put(event.request, copy));
            }
            return res;
          })
          .catch(() => caches.match(new URL('', self.registration.scope).href)),
    ),
  );
});
