// Chakra phone alerts. This file only shows alerts the server sends; it caches nothing,
// so it can never make the page show an old version.
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });

self.addEventListener('push', function (e) {
  var d = {};
  try { d = e.data.json(); } catch (x) { d = { title: 'Chakra', body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || 'Chakra', {
    body: d.body || '',
    tag: d.tag || 'chakra',
    renotify: true,
    icon: 'icon-180.png',
    badge: 'icon-180.png'
  }));
});

// Tapping an alert opens Chakra (or brings it forward if it is already open).
self.addEventListener('notificationclick', function (e) {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (list) {
    for (var i = 0; i < list.length; i++) { if ('focus' in list[i]) return list[i].focus(); }
    return self.clients.openWindow('./');
  }));
});
