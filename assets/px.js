/* NowHawk: Meta Pixel, loaded only after the visitor allows it (LGPD).
   Events: PageView; Lead when the free week is requested; InitiateCheckout when the pay link to Asaas is opened.
   The choice stays in this browser (localStorage 'nh-px': 'yes' or 'no'). Opening any page with #pixel asks again. */
(function () {
  'use strict';
  var ID = '1647480114073418';
  if (!/^\d{10,20}$/.test(ID)) return;

  var lang = (document.documentElement.lang || 'pt').slice(0, 2);
  var TX = {
    pt: { q: 'Podemos usar o Pixel da Meta para medir os nossos anúncios? Ele grava um cookie da Meta neste navegador. Sem a sua permissão, nada é enviado.',
          yes: 'Permitir', no: 'Agora não', more: 'Privacidade', url: '/privacidade/#pixel' },
    en: { q: 'May we use the Meta Pixel to measure our ads? It sets a Meta cookie in this browser. Without your permission, nothing is sent.',
          yes: 'Allow', no: 'Not now', more: 'Privacy (in Portuguese)', url: '/privacidade/#pixel' },
    es: { q: '¿Podemos usar el Píxel de Meta para medir nuestros anuncios? Guarda una cookie de Meta en este navegador. Sin tu permiso, no se envía nada.',
          yes: 'Permitir', no: 'Ahora no', more: 'Privacidad (en portugués)', url: '/privacidade/#pixel' }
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
    var box = document.createElement('div');
    box.id = 'nh-px'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', TX.more); box.setAttribute('aria-live', 'polite');
    box.style.cssText = 'position:fixed;left:16px;right:16px;bottom:16px;z-index:2147483000;max-width:560px;margin:0 auto;' +
      'background:#0A0F24;color:#EFEDE7;border-radius:16px;padding:18px 20px;box-shadow:0 18px 50px -18px rgba(10,15,36,.6);' +
      'font:15px/1.45 "Instrument Sans",system-ui,sans-serif';
    var p = document.createElement('p'); p.style.cssText = 'margin:0 0 14px'; p.textContent = TX.q + ' ';
    var a = document.createElement('a'); a.href = TX.url; a.textContent = TX.more; a.style.cssText = 'color:#C9D2FF;text-decoration:underline';
    p.appendChild(a);
    var row = document.createElement('div'); row.style.cssText = 'display:flex;gap:10px;flex-wrap:wrap';
    function btn(label, primary, fn) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = label;
      b.style.cssText = 'font:600 15px/1 "Instrument Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:999px;cursor:pointer;' +
        (primary ? 'background:#EFEDE7;color:#0A0F24;border:2px solid #EFEDE7' : 'background:transparent;color:#EFEDE7;border:2px solid rgba(239,237,231,.45)');
      b.addEventListener('click', function () { fn(); box.remove(); });
      return b;
    }
    row.appendChild(btn(TX.yes, true, function () { set('yes'); load(); }));
    row.appendChild(btn(TX.no, false, function () { set('no'); }));
    box.appendChild(p); box.appendChild(row);
    document.body.appendChild(box);
  }

  function start() {
    var c = get();
    if (location.hash === '#pixel') { ask(); return; }
    if (c === 'yes') load(); else if (c !== 'no') ask();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
