/* NowHawk: eventos do funil para o contador de visitas (Umami, sem cookies).
   Nenhum dado pessoal é enviado: só o nome do evento, o setor escolhido e o plano. */
(function () {
  'use strict';
  function t(nome, dados) { try { if (window.umami && window.umami.track) window.umami.track(nome, dados || {}); } catch (e) {} }
  function setor() { var c = document.querySelector('#sub-sec .chip[aria-pressed="true"]'); return c ? (c.getAttribute('data-v') || '') : ''; }
  function visto(id, nome) {
    var el = document.getElementById(id), foi = false;
    if (!el || !window.MutationObserver) return;
    new MutationObserver(function () { if (!el.hidden && !foi) { foi = true; t(nome, { setor: setor() }); } })
      .observe(el, { attributes: true, attributeFilter: ['hidden'] });
  }
  visto('tr-ok', 'semana_gratis_pedida');      /* a mensagem "Olhe o seu e-mail" apareceu */
  visto('tm-done', 'demonstracao_pedida');     /* o pedido de demonstração para equipes foi enviado */
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a') : null; if (!a) return;
    var h = a.getAttribute('href') || '';
    if (/^https:\/\/(www\.)?asaas\.com\//.test(h)) {
      var p = document.querySelector('.sub-p[aria-pressed="true"]');
      t('clique_pagar', { plano: p ? (p.getAttribute('data-plan') || '') : '', setor: setor() });
    } else if (h === '#start' && a.id !== 'sub-go') { t('clique_assinar'); }
  }, true);
})();
