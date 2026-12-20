/* NowHawk: Meta Pixel, loaded only after the visitor allows it (LGPD).
   Events: PageView; Lead when the free week is requested; InitiateCheckout when the pay link to Asaas is opened.
   The choice stays in this browser (localStorage 'nh-px': 'yes' or 'no'). Opening any page with #pixel asks again. */
(function () {
  'use strict';
  var ID = '1647480114073418';
  if (!/^\d{10,20}$/.test(ID)) return;

  var lang = (document.documentElement.lang || 'pt').slice(0, 2);
  var TX = {
    pt: { q: 'Cookies da Meta para medir anúncios?', yes: 'Sim', no: 'Não', more: 'Saiba mais', url: '/privacidade/#pixel', lab: 'Aviso de cookies' },
    en: { q: 'Meta cookies to measure our ads?', yes: 'Yes', no: 'No', more: 'Learn more', url: '/privacidade/#pixel', lab: 'Cookie notice' },
    es: { q: '¿Cookies de Meta para medir anuncios?', yes: 'Sí', no: 'No', more: 'Saber más', url: '/privacidade/#pixel', lab: 'Aviso de cookies' }
  }[lang] || null;
  if (!TX) return;

  function get() { try { return localStorage.getItem('nh-px'); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem('nh-px', v); } catch (e) {} }

  var loaded = false;
  function load() {
    if (loaded) return; loaded = true;
    /* Meta's standard loader */
    !function (f, b, e, v, n, t, s) {
      if (f.fbq) return; n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
      if (!f._fbq) f._fbq = n; n.push = n; n.loaded = !0; n.version = '2.0'; n.queue = [];
      t = b.createElement(e); t.async = !0; t.src = v; s = b.getElementsByTagName(e)[0]; s.parentNode.insertBefore(t, s);
    }(window, document, 'script', 'https://connect.facebook.net/en_US/fbevents.js');
    window.fbq('set', 'autoConfig', false, ID);  /* no automatic events or form scraping */
    window.fbq('init', ID);
    window.fbq('track', 'PageView');
  }
  function track(ev, p) { if (loaded && window.fbq) window.fbq('track', ev, p || {}); }

  /* Lead: the free-week confirmation message appears */
  var ok = document.getElementById('tr-ok'), leadSent = false;
  if (ok && window.MutationObserver) {
    new MutationObserver(function () {
      if (!ok.hidden && !leadSent) { leadSent = true; track('Lead', { content_name: 'semana_gratis' }); }
    }).observe(ok, { attributes: true, attributeFilter: ['hidden'] });
  }
  /* InitiateCheckout: the pay link to Asaas is opened */
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href^="https://www.asaas.com/"], a[href^="https://asaas.com/"]') : null;
    if (!a) return;
    var plan = document.querySelector('.sub-p[aria-pressed="true"]');
    var annual = plan && plan.getAttribute('data-plan') === 'anual';
    track('InitiateCheckout', { value: annual ? 199 : 19.9, currency: 'BRL', content_name: annual ? 'anual' : 'mensal' });
  }, true);

  function ask() {
    if (document.getElementById('nh-px')) return;
    /* one thin bar at the bottom edge; both answers look the same */
    var bar = document.createElement('div');
    bar.id = 'nh-px'; bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', TX.lab);
    bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:2147483000;background:#0A0F24;color:#EFEDE7;' +
      'border-top:1px solid rgba(239,237,231,.16);padding:8px 16px calc(8px + env(safe-area-inset-bottom));' +
      'font:14px/1.35 "Instrument Sans",system-ui,sans-serif';
    var row = document.createElement('div');
    row.style.cssText = 'max-width:1080px;margin:0 auto;display:flex;align-items:center;gap:12px';
    var p = document.createElement('p'); p.style.cssText = 'margin:0;flex:1;min-width:0'; p.textContent = TX.q + ' ';
    var a = document.createElement('a'); a.href = TX.url; a.textContent = TX.more; a.style.cssText = 'color:#C9D2FF;text-decoration:underline;white-space:nowrap';
    p.appendChild(a);
    function btn(label, fn) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = label;
      b.style.cssText = 'font:600 14px/1 "Instrument Sans",system-ui,sans-serif;min-height:36px;min-width:52px;padding:0 14px;border-radius:999px;cursor:pointer;' +
        'background:transparent;color:#EFEDE7;border:1.5px solid rgba(239,237,231,.5);flex:none';
      b.addEventListener('click', function () { fn(); bar.remove(); });
      return b;
    }
    row.appendChild(p);
    row.appendChild(btn(TX.yes, function () { set('yes'); load(); }));
    row.appendChild(btn(TX.no, function () { set('no'); }));
    bar.appendChild(row);
    document.body.appendChild(bar);
  }

  function start() {
    var c = get();
    if (location.hash === '#pixel') { ask(); return; }
    if (c === 'yes') load(); else if (c !== 'no') ask();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
