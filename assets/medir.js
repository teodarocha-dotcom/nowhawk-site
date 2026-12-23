/* NowHawk: eventos do funil para o contador de visitas (Umami, sem cookies).
   Nenhum dado pessoal é enviado: só o nome do evento, o setor escolhido e o plano. */
(function () {
  'use strict';
  /* nowhawk.com/#nao-contar tira este navegador da contagem; nowhawk.com/#contar coloca de volta. */
  (function () {
    var h = location.hash;
    if (h !== '#nao-contar' && h !== '#contar') return;
    try {
      if (h === '#nao-contar') localStorage.setItem('umami.disabled', '1'); else localStorage.removeItem('umami.disabled');
    } catch (e) { return; }
    var b = document.createElement('div');
    b.setAttribute('role', 'status');
    b.textContent = h === '#nao-contar' ? 'Este navegador não entra mais na contagem de visitas.' : 'Este navegador voltou a entrar na contagem de visitas.';
    b.style.cssText = 'position:fixed;left:0;right:0;top:0;z-index:2147483000;background:#0A0F24;color:#EFEDE7;padding:12px 16px;text-align:center;' +
      'font:15px/1.35 "Instrument Sans",system-ui,sans-serif;border-bottom:1px solid rgba(239,237,231,.16)';
    (document.body || document.documentElement).appendChild(b);
    setTimeout(function () { if (b.parentNode) b.parentNode.removeChild(b); }, 7000);
  })();
  function t(nome, dados) { try { if (window.umami && window.umami.track) window.umami.track(nome, dados || {}); } catch (e) {} }
  function setor() { var c = document.querySelector('#sub-sec .chip[aria-pressed="true"]'); return c ? (c.getAttribute('data-v') || '') : ''; }
  function visto(id, nome) {
    var el = document.getElementById(id), foi = false;
    if (!el || !window.MutationObserver) return;
    new MutationObserver(function () { if (!el.hidden && !foi) { foi = true; t(nome, { setor: setor() }); } })
      .observe(el, { attributes: true, attributeFilter: ['hidden'] });
  }
  visto('h-ok', 'semana_gratis_pedida');       /* primeira tela: a mensagem "Olhe o seu e-mail" apareceu */
  visto('tr-ok', 'semana_gratis_pedida');      /* o mesmo, no formulário da seção de planos */
  (function () {                               /* o setor escolhido na primeira tela, uma vez por visita */
    var s = document.getElementById('h-sec'), foi = false;
    if (s) s.addEventListener('change', function () { if (s.value && !foi) { foi = true; t('setor_escolhido', { setor: s.value }); } });
  })();
  visto('tm-done', 'demonstracao_pedida');     /* o pedido de demonstração para equipes foi enviado */
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a') : null; if (!a) return;
    var h = a.getAttribute('href') || '';
    if (/^https:\/\/(www\.)?asaas\.com\//.test(h)) {
      var p = document.querySelector('.sub-p[aria-pressed="true"]');
      t('clique_pagar', { plano: p ? (p.getAttribute('data-plan') || '') : '', setor: setor() });
    } else if (h === '#teste') { t('clique_semana_gratis'); }
    else if (h === '#start' && a.id !== 'sub-go') { t('clique_assinar'); }
  }, true);
})();
