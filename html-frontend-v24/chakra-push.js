// Phone alerts for Chakra (loaded by chakra-api.js; index.html is not touched).
// Adds two buttons at the bottom of Utilities: "Phone alerts" (on/off) and "Test address lookup".
(function () {
  'use strict';
  var A = window.__chakra;
  if (!A) return;

  // iPhone only allows alerts for a web app added to the Home Screen, and that needs a manifest.
  if (!document.querySelector('link[rel="manifest"]')) {
    var l = document.createElement('link'); l.rel = 'manifest'; l.href = 'manifest.json';
    document.head.appendChild(l);
  }

  var canPush = ('serviceWorker' in navigator) && ('PushManager' in window) && ('Notification' in window);
  var isiPhone = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  var standalone = (window.navigator.standalone === true) || (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches);

  function say(msg, kind, ms) { try { toast(msg, kind || 'ok', ms || 4000); } catch (e) { alert(msg); } }
  function b64ToBytes(b) {
    var pad = '='.repeat((4 - b.length % 4) % 4), s = atob((b + pad).replace(/-/g, '+').replace(/_/g, '/'));
    var out = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) out[i] = s.charCodeAt(i); return out;
  }
  function swReg() { return navigator.serviceWorker.register('sw.js').then(function () { return navigator.serviceWorker.ready; }); }
  function currentSub() { return swReg().then(function (r) { return r.pushManager.getSubscription(); }); }

  function enable() {
    if (!A.token()) { say('Tap Enter on the home page first, then try again.', 'warn'); return; }
    if (!canPush) { say(isiPhone && !standalone ? 'Add Chakra to your Home Screen first (Share, then Add to Home Screen), open it from that icon, and try again.' : 'This browser cannot receive alerts.', 'warn', 7000); return; }
    Notification.requestPermission().then(function (p) {
      if (p !== 'granted') { say('Alerts were not allowed. Allow Chakra in the phone’s Settings, then Notifications.', 'warn', 6000); return null; }
      return A.request('GET', '/push/key').then(function (k) {
        return swReg().then(function (reg) {
          return reg.pushManager.getSubscription().then(function (s) {
            return s || reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToBytes(k.key) });
          });
        });
      }).then(function (sub) { return A.request('POST', '/push/subscribe', sub.toJSON()); })
        .then(function () { return A.request('POST', '/push/test', {}); })
        .then(function () { say('Alerts are on. A test alert is on its way.', 'ok'); render(); });
    }).catch(function (e) { say('Could not turn alerts on: ' + (e && e.message ? e.message : 'unknown'), 'warn', 6000); });
  }
  function disable() {
    currentSub().then(function (sub) {
      if (!sub) return;
      var ep = sub.endpoint;
      return sub.unsubscribe().then(function () { return A.request('POST', '/push/unsubscribe', { endpoint: ep }); });
    }).then(function () { say('Alerts are off on this phone.', 'ok'); render(); }, function () { say('Could not turn alerts off. Try again.', 'warn'); });
  }
  window.chakraAlertsToggle = function () {
    if (!canPush) { enable(); return; }
    currentSub().then(function (sub) { if (sub && Notification.permission === 'granted') disable(); else enable(); });
  };
  window.chakraTestAddress = function () {
    if (!A.token()) { say('Tap Enter on the home page first.', 'warn'); return; }
    A.request('GET', '/geo/geocode?latlng=32.7767,-96.7970').then(function (j) {
      if (j.status === 'OK') say('Address lookup works.', 'ok');
      else say('Address lookup says: ' + j.status + (j.error_message ? ' – ' + j.error_message : ''), 'warn', 9000);
    }, function () { say('Could not reach the Chakra server.', 'warn'); });
  };

  function line(on) {
    if (!canPush) return isiPhone && !standalone ? 'Not available in Safari. Add Chakra to the Home Screen (Share, then Add to Home Screen), open it from there, then come back here.' : 'This browser cannot receive alerts.';
    return on ? 'On for this phone. Tap to turn off.' : 'Get due tasks on the lock screen, even when Chakra is closed.';
  }
  function render() {
    var wrap = document.querySelector('#pane-util .util-wrap'); if (!wrap) return;
    var old = document.getElementById('chakraAlertsBox'); if (old) old.remove();
    var box = document.createElement('div'); box.id = 'chakraAlertsBox';
    function btn(ic, t, d, click, id) { return '<button class="util-btn" ' + (id ? 'id="' + id + '" ' : '') + 'onclick="' + click + '"><span class="util-ic">' + ic + '</span><span class="util-tx"><b>' + t + '</b><i>' + d + '</i></span></button>'; }
    box.innerHTML = btn('🔔', 'Phone alerts', line(false), 'chakraAlertsToggle()', 'chakraAlertsBtn')
      + btn('📍', 'Test address lookup', 'Checks that Chakra can turn your position into an address.', 'chakraTestAddress()');
    wrap.appendChild(box);
    if (canPush) currentSub().then(function (sub) {
      var on = !!sub && Notification.permission === 'granted';
      var i = document.querySelector('#chakraAlertsBtn i'); if (i) i.textContent = line(on);
      if (on && A.token()) A.request('POST', '/push/subscribe', sub.toJSON()).catch(function () {});   // keeps the server's list right
    });
  }
  var orig = window.renderUtilities;
  if (typeof orig === 'function') window.renderUtilities = function () { var r = orig.apply(this, arguments); try { render(); } catch (e) {} return r; };
  try { render(); } catch (e) {}
})();
