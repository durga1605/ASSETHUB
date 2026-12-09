const CACHE_NAME = 'assethub-cache-v1';
const urlsToCache = [
  '/',
  '/static_files/assets/css/bootstrap.min.css',
  '/static_files/assets/css/plugins.min.css',
  '/static_files/assets/css/kaiadmin.min.css',
  '/static_files/assets/js/core/jquery-3.7.1.min.js',
  '/static_files/assets/plugins/bootstrap-bundle/bootstrap.bundle.min.js',
  '/static_files/assets/img/LGB_Logo.png',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(urlsToCache))
  );
});

self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request).then((response) => {
      if (response) return response;
      return fetch(event.request);
    })
  );
});

self.addEventListener('activate', (event) => {
  const cacheWhitelist = [CACHE_NAME];
  event.waitUntil(
    caches.keys().then((cacheNames) =>
      Promise.all(
        cacheNames.map((cacheName) => {
          if (!cacheWhitelist.includes(cacheName)) {
            return caches.delete(cacheName);
          }
        })
      )
    )
  );
});