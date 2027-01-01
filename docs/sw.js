/* MOLIDO PWA service worker (customer + manager + warehouse + seller apps):
   app-shell cache only. API responses and authenticated requests are
   NEVER cached: prices/stock/orders are live, and a cached customer or
   manager response on a shared device is a data leak. Queued companion
   ops live in IndexedDB, never in this cache.
   Update policy: a new worker WAITS; it takes over only when the app
   posts MOLIDO_UPDATE_NOW after the user allows download/install and
   the signed manifest verified. First install activates immediately
   (no previous controller), which is the normal PWA path.
   Offline after first install: install caches every shell HTML plus
   the hashed JS/CSS/icon assets those pages reference (the first
   visit's assets load before this worker controls the page, so
   caching HTML alone left an offline blank page). All paths are
   relative to the registration scope, so a sub-path deployment works.
   Cache keys are canonical (query stripped): update.json checks with
   ?t=... and manifest variants never grow the cache. */
const CACHE = 'molido-shell-v9-3.16.76';
const SHELL_FILES = [
  '',
  'index.html',
  'mobile.html',
  'shop.html',
  'owner.html',
  'seller.html',
  'manifest.webmanifest',
  'manifest-mobile.webmanifest',
  'manifest-shop.webmanifest',
  'manifest-owner.webmanifest',
  'manifest-seller.webmanifest',
  'icons/molido.svg',
  'icons/molido-maskable.svg',
  'icons/molido-192.png',
  'icons/molido-512.png',
  'icons/molido-maskable-512.png',
];
const shellUrls = () => SHELL_FILES.map((f) => new URL(f, self.registration.scope).href);
const canonical = (url) => {
  const u = new URL(url);
  u.search = '';
  u.hash = '';
  return u.href;
};

async function cacheShell(cache) {
  const urls = shellUrls();
  await Promise.all(urls.map((u) => cache.add(u).catch(() => undefined)));
  // Discover and cache the hashed assets each shell page references,
  // so the app opens offline right after the first install.
  const assets = new Set();
  for (const page of urls.filter((u) => u.endsWith('.html') || u.endsWith('/'))) {
    try {
      const res = await fetch(page, { cache: 'no-store' });
      if (!res.ok) continue;
      const html = await res.clone().text();
      await cache.put(canonical(page), res);
      for (const m of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
        const ref = m[1];
        if (!ref || ref.startsWith('data:') || ref.startsWith('blob:')) continue;
        const abs = new URL(ref, page);
        if (abs.origin !== self.location.origin) continue;
        if (/\.(?:js|css|png|jpg|jpeg|webp|svg|ico|woff2?|webmanifest)$/.test(abs.pathname)) {
          assets.add(canonical(abs.href));
        }
      }
    } catch { /* one page must not block installability of the others */ }
  }
  await Promise.all([...assets].map((u) => cache.add(u).catch(() => undefined)));
}

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then(cacheShell));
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
  // Signed update manifests: network only, never cached under their
  // ?t=... check URL (that grew the cache on every check). Offline
  // there is simply no update to offer.
  if (url.pathname.endsWith('-update.json')) {
    event.respondWith(
      fetch(event.request).catch(() => new Response(
        JSON.stringify({ ok: false, error: 'offline' }),
        { status: 503, headers: { 'content-type': 'application/json' } },
      )),
    );
    return;
  }
  // App HTML / navigation: freshest first, canonical cache key, and
  // the cached shell as offline fallback (query-insensitive).
  if (
    event.request.mode === 'navigate' ||
    url.pathname.endsWith('.html') ||
    url.pathname.endsWith('/')
  ) {
    const key = canonical(url.href);
    event.respondWith(
      fetch(event.request)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(key, copy));
          }
          return res;
        })
        .catch(async () => (await caches.match(key, { ignoreSearch: true }))
          || caches.match(new URL('index.html', self.registration.scope).href)
          || caches.match(new URL('', self.registration.scope).href)),
    );
    return;
  }
  // Only same-origin static build assets and icons are cache-first,
  // under a canonical key so query variants cannot grow the cache.
  // Anything else (unknown paths, JSON data) goes to the network.
  if (!STATIC_EXT.test(url.pathname)) return;
  const key = canonical(url.href);
  event.respondWith(
    caches.match(key, { ignoreSearch: true }).then(
      (hit) =>
        hit ||
        fetch(event.request)
          .then((res) => {
            if (res.ok) {
              const copy = res.clone();
              caches.open(CACHE).then((c) => c.put(key, copy));
            }
            return res;
          })
          .catch(() => caches.match(new URL('', self.registration.scope).href)),
    ),
  );
});
