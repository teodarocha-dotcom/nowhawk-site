(() => {
'use strict';
const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const NS = 'http://www.w3.org/2000/svg';
const sv = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
const BRL = new Intl.NumberFormat('pt-BR', {style: 'currency', currency: 'BRL'});
const brl = v => BRL.format(v || 0);
const brl0 = v => 'R$ ' + new Intl.NumberFormat('pt-BR', {maximumFractionDigits: 0}).format(v || 0);
const int = v => new Intl.NumberFormat('pt-BR').format(v || 0);
const dec = (v, n) => new Intl.NumberFormat('pt-BR', {minimumFractionDigits: n, maximumFractionDigits: n}).format(v);
const MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
const ddmm = iso => iso.slice(8, 10) + '/' + iso.slice(5, 7);
const mesLabel = ym => MES[+ym.slice(5, 7) - 1] + '/' + ym.slice(2, 4);
const when = iso => iso ? new Date(iso).toLocaleString('pt-BR', {timeZone: 'America/Sao_Paulo', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'}) : '-';
const ago = iso => {
  if (!iso) return 'nunca';
  const m = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (m < 2) return 'agora';
  if (m < 60) return 'há ' + m + ' min';
  const h = Math.round(m / 60);
  return h < 48 ? 'há ' + h + ' h' : 'há ' + Math.round(h / 24) + ' dias';
};
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

async function decrypt(pw, d) {
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveKey']);
  const key = await crypto.subtle.deriveKey({name: 'PBKDF2', salt: b64(d.salt), iterations: d.iter, hash: 'SHA-256'},
    base, {name: 'AES-GCM', length: 256}, false, ['decrypt']);
  const pt = await crypto.subtle.decrypt({name: 'AES-GCM', iv: b64(d.iv)}, key, b64(d.ct));
  return JSON.parse(new TextDecoder().decode(pt));
}

const msg = $('msg');
$('lock').addEventListener('submit', async ev => {
  ev.preventDefault();
  const go = $('go');
  go.disabled = true;
  msg.textContent = 'Abrindo...';
  let box;
  try {
    const r = await fetch('dados.json?t=' + Date.now(), {cache: 'no-store'});
    if (!r.ok) throw new Error('none');
    box = await r.json();
  } catch (e) {
    msg.textContent = 'O painel ainda não foi ativado.';
    go.disabled = false;
    return;
  }
  try {
    render(await decrypt($('pw').value, box));
  } catch (e) {
    msg.textContent = 'Senha errada. Tente de novo.';
    go.disabled = false;
    $('pw').select();
  }
});
$('sair').addEventListener('click', () => location.reload());

// ---------------------------------------------------------------- building blocks
function section(app, title) {
  const s = el('section', 'sec');
  s.append(el('h2', null, title));
  app.append(s);
  return s;
}
function tile(parent, label, value, sub, hero) {
  const t = el('div', 'tile' + (hero ? ' hero' : ''));
  t.append(el('p', 'l', label), el('p', 'v', value));
  if (sub) t.append(el('p', 's', sub));
  parent.append(t);
}
function card(parent, title, sub) {
  const c = el('div', 'card');
  c.append(el('h3', null, title));
  if (sub) c.append(el('p', 'cs', sub));
  parent.append(c);
  return c;
}
function table(parent, head, rows, numeric) {
  const d = el('details', 'tbl');
  d.append(el('summary', null, 'Ver em tabela'));
  const t = el('table');
  const th = el('thead'), tr = el('tr');
  head.forEach((h, i) => tr.append(el('th', numeric[i] ? 'n' : null, h)));
  th.append(tr);
  const tb = el('tbody');
  rows.forEach(r => { const row = el('tr'); r.forEach((v, i) => row.append(el('td', numeric[i] ? 'n' : null, v))); tb.append(row); });
  t.append(th, tb);
  d.append(t);
  parent.append(d);
}
function niceMax(v) {
  if (v <= 0) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= v) return m * p;
  return 10 * p;
}
const charts = [];
function draw(fn) { charts.push(fn); fn(); }
let rt;
addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => charts.forEach(f => f()), 150); });

// line chart: one series, crosshair + tooltip, keyboard arrows
function lineChart(wrap, pts, fmt, label) {
  const box = el('div', 'chart');
  const tip = el('div', 'tip');
  wrap.append(box);
  draw(() => {
    box.textContent = '';
    const W = Math.max(280, box.clientWidth), H = 210, L = 36, R = 44, T = 14, B = 28;
    const max = niceMax(Math.max(...pts.map(p => p[1])));
    const x = i => L + (W - L - R) * (pts.length === 1 ? 0.5 : i / (pts.length - 1));
    const y = v => T + (H - T - B) * (1 - v / max);
    const s = sv('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': label, tabindex: '0'});
    for (const f of [0, 0.5, 1]) {
      s.append(sv('line', {x1: L, x2: W - R, y1: y(max * f), y2: y(max * f), stroke: '#E2E4EC', 'stroke-width': 1}));
      const t = sv('text', {x: L - 8, y: y(max * f) + 4, 'text-anchor': 'end'}); t.textContent = fmt(max * f, true); s.append(t);
    }
    [0, Math.floor((pts.length - 1) / 2), pts.length - 1].forEach(i => {
      const t = sv('text', {x: x(i), y: H - 8, 'text-anchor': i === 0 ? 'start' : i === pts.length - 1 ? 'end' : 'middle'});
      t.textContent = pts[i][2]; s.append(t);
    });
    const d = pts.map((p, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(p[1]).toFixed(1)).join(' ');
    s.append(sv('path', {d: d + ` L${x(pts.length - 1)} ${y(0)} L${x(0)} ${y(0)} Z`, fill: '#1534C9', 'fill-opacity': 0.1}));
    s.append(sv('path', {d, fill: 'none', stroke: '#1534C9', 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round'}));
    const last = pts.length - 1;
    s.append(sv('circle', {cx: x(last), cy: y(pts[last][1]), r: 4, fill: '#1534C9', stroke: '#fff', 'stroke-width': 2}));
    const lab = sv('text', {x: x(last) + 8, y: y(pts[last][1]) + 4, class: 'vlab'}); lab.textContent = fmt(pts[last][1]); s.append(lab);
    let cur = last;
    const hair = sv('line', {y1: T, y2: H - B, stroke: '#9AA0B4', 'stroke-width': 1, visibility: 'hidden'});
    const dot = sv('circle', {r: 4, fill: '#1534C9', stroke: '#fff', 'stroke-width': 2, visibility: 'hidden'});
    s.append(hair, dot);
    const show = i => {
      hair.setAttribute('x1', x(i)); hair.setAttribute('x2', x(i)); hair.setAttribute('visibility', 'visible');
      dot.setAttribute('cx', x(i)); dot.setAttribute('cy', y(pts[i][1])); dot.setAttribute('visibility', 'visible');
      tip.textContent = ''; tip.append(el('b', null, fmt(pts[i][1])), document.createTextNode(pts[i][3] || pts[i][2]));
      tip.style.left = (x(i) / W * 100) + '%'; tip.style.top = (y(pts[i][1]) / H * box.clientHeight) + 'px'; tip.classList.add('on');
      cur = i;
    };
    const hide = () => { hair.setAttribute('visibility', 'hidden'); dot.setAttribute('visibility', 'hidden'); tip.classList.remove('on'); };
    const hit = sv('rect', {x: L, y: 0, width: W - L - R, height: H, fill: 'transparent'});
    hit.addEventListener('pointermove', e => {
      const r = s.getBoundingClientRect(); const px = (e.clientX - r.left) / r.width * W;
      show(Math.max(0, Math.min(last, Math.round((px - L) / ((W - L - R) / Math.max(1, last))))));
    });
    hit.addEventListener('pointerleave', hide);
    s.append(hit);
    s.addEventListener('focus', () => show(cur));
    s.addEventListener('blur', hide);
    s.addEventListener('keydown', e => {
      if (e.key === 'ArrowLeft') { show(Math.max(0, cur - 1)); e.preventDefault(); }
      if (e.key === 'ArrowRight') { show(Math.min(last, cur + 1)); e.preventDefault(); }
    });
    box.append(s, tip);
  });
}

// column chart: one series, per-column tooltip, value on the latest column
function colChart(wrap, pts, fmt, label) {
  const box = el('div', 'chart');
  const tip = el('div', 'tip');
  wrap.append(box);
  draw(() => {
    box.textContent = '';
    const W = Math.max(280, box.clientWidth), H = 210, L = 44, R = 8, T = 22, B = 28;
    const max = niceMax(Math.max(...pts.map(p => p[1])));
    const band = (W - L - R) / pts.length, bw = Math.min(24, band * 0.62);
    const y = v => T + (H - T - B) * (1 - v / max);
    const s = sv('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': label});
    for (const f of [0, 0.5, 1]) {
      s.append(sv('line', {x1: L, x2: W - R, y1: y(max * f), y2: y(max * f), stroke: '#E2E4EC', 'stroke-width': 1}));
      const t = sv('text', {x: L - 8, y: y(max * f) + 4, 'text-anchor': 'end'}); t.textContent = fmt(max * f, true); s.append(t);
    }
    const every = band < 34 ? 2 : 1;
    pts.forEach((p, i) => {
      const cx = L + band * (i + 0.5), x0 = cx - bw / 2, y0 = y(p[1]), base = y(0), r = Math.min(4, (base - y0) / 2);
      const g = sv('g', {tabindex: '0', role: 'img', 'aria-label': p[3] + ': ' + fmt(p[1])});
      g.append(sv('rect', {x: cx - band / 2, y: T, width: band, height: H - T - B, fill: 'transparent'}));
      if (p[1] > 0) {
        g.append(sv('path', {fill: '#1534C9', d: `M${x0} ${base} V${y0 + r} Q${x0} ${y0} ${x0 + r} ${y0} H${x0 + bw - r} Q${x0 + bw} ${y0} ${x0 + bw} ${y0 + r} V${base} Z`}));
      }
      if ((pts.length - 1 - i) % every === 0) {
        const t = sv('text', {x: cx, y: H - 8, 'text-anchor': 'middle'}); t.textContent = p[2]; s.append(t);
      }
      const on = () => {
        tip.textContent = ''; tip.append(el('b', null, fmt(p[1])), document.createTextNode(p[3]));
        tip.style.left = (cx / W * 100) + '%'; tip.style.top = (y0 / H * box.clientHeight) + 'px'; tip.classList.add('on');
        g.style.opacity = 0.82;
      };
      const off = () => { tip.classList.remove('on'); g.style.opacity = 1; };
      g.addEventListener('pointerenter', on); g.addEventListener('pointerleave', off);
      g.addEventListener('focus', on); g.addEventListener('blur', off);
      s.append(g);
    });
    const li = pts.length - 1;
    if (pts[li][1] > 0 && band >= 64) {  // a cap label only where it fits over its own column; else the tooltip and the table carry it
      const t = sv('text', {x: L + band * (li + 0.5), y: y(pts[li][1]) - 6, 'text-anchor': 'middle', class: 'vlab'}); t.textContent = fmt(pts[li][1]); s.append(t);
    }
    box.append(s, tip);
  });
}

// horizontal bars, built in HTML: value at the tip
function hbars(wrap, rows, fmt) {
  const max = Math.max(1, ...rows.map(r => r[1]));
  const ul = el('ul', 'hb');
  rows.forEach(r => {
    const li = el('li');
    li.append(el('span', null, r[0]));
    const bar = el('span', 'bar');
    const i = el('i', r[1] ? null : 'z');
    i.style.width = (r[1] ? Math.max(2, 100 * r[1] / max) * 0.82 : 0.5) + '%';
    bar.append(i, el('b', null, fmt(r[1])));
    li.append(bar);
    ul.append(li);
  });
  wrap.append(ul);
}

function statusList(parent, items) {
  const ul = el('ul', 'st');
  items.forEach(it => {
    const li = el('li');
    const ic = el('span', 'ic ' + (it.ok ? 'ok' : 'bad'), it.ok ? '✓' : '!');
    ic.setAttribute('aria-hidden', 'true');
    const mid = el('div');
    mid.append(el('div', 'nm', it.nome), el('div', 'nt', it.nota + (it.quando ? '. Última vez ' + ago(it.quando) + '.' : '')));
    li.append(ic, mid, el('span', 'lb ' + (it.ok ? 'ok' : 'bad'), it.ok ? 'Funcionando' : 'Com problema'));
    ul.append(li);
  });
  parent.append(ul);
}

// ---------------------------------------------------------------- the dashboard
function render(D) {
  const app = $('app');
  app.textContent = '';
  charts.length = 0;
  $('sair').hidden = false;
  const hd = el('div', 'hd');
  hd.append(el('h1', null, 'Painel do NowHawk'), el('p', 'sub', 'Atualizado em ' + when(D.gerado) + '. Os números se renovam a cada 15 minutos.'));
  app.append(hd);

  // sales and subscribers
  const N = D.negocio || {};
  const s1 = section(app, 'Vendas e assinantes');
  if (!N.ligado) s1.append(el('p', 'empty', 'O Asaas ainda não está ligado ao painel.'));
  else if (N.erro) s1.append(el('p', 'empty', 'O Asaas não respondeu nesta atualização. Os números voltam na próxima, em até 15 minutos.'));
  else {
    const tl = el('div', 'tiles');
    tile(tl, 'Assinantes ativos', int(N.assinantes),
      `${int(N.assinaturas)} assinaturas: ${int(N.por_plano.mensal)} no plano mensal e ${int(N.por_plano.anual)} no anual`, true);
    tile(tl, 'Vendido neste mês', brl(N.receita_mes.bruto), `${int(N.receita_mes.vendas)} pagamentos. Líquido: ${brl(N.receita_mes.liquido)}`);
    tile(tl, 'Receita recorrente por mês', brl(N.mrr), 'Estimativa: planos ativos, com o anual dividido por 12');
    tile(tl, 'Novos assinantes em 30 dias', int(N.novos_30), `${int(N.novos_7)} nos últimos 7 dias`);
    tile(tl, 'Saíram em 30 dias', int(N.sairam_30), `${int(N.reembolsos_30)} reembolsos em 30 dias`);
    tile(tl, 'Vendido em 12 meses', brl(N.receita_12m), `Mês passado: ${brl(N.receita_mes_anterior.bruto)}`);
    s1.append(tl);
    const g = el('div', 'grid2');
    s1.append(g);
    const c1 = card(g, 'Assinantes ativos, semana a semana', 'Nas últimas 12 semanas');
    if (N.semanas.every(p => !p[1])) c1.append(el('p', 'empty', 'Ainda não há assinantes. A linha aparece com a primeira venda.'));
    else lineChart(c1, N.semanas.map(p => [p[0], p[1], ddmm(p[0]), 'Semana de ' + ddmm(p[0])]), (v, ax) => ax ? int(Math.round(v)) : int(v), 'Assinantes ativos por semana');
    table(c1, ['Semana', 'Assinantes'], N.semanas.map(p => [ddmm(p[0]), int(p[1])]), [false, true]);
    const c2 = card(g, 'Vendido por mês', 'Valor bruto pago no Asaas, nos últimos 12 meses');
    if (N.meses.every(p => !p[1])) c2.append(el('p', 'empty', 'Ainda não há vendas. As colunas aparecem com o primeiro pagamento.'));
    else colChart(c2, N.meses.map(p => [p[0], p[1], mesLabel(p[0]).slice(0, 3), mesLabel(p[0])]), (v, ax) => ax ? brl0(v) : brl(v), 'Vendas por mês');
    table(c2, ['Mês', 'Bruto', 'Líquido', 'Pagamentos'], N.meses.map(p => [mesLabel(p[0]), brl(p[1]), brl(p[2]), int(p[3])]), [false, true, true, true]);
    const c3 = card(s1, 'Assinaturas por setor', 'Assinaturas ativas hoje');
    hbars(c3, N.por_setor, int);
    const c4 = card(s1, 'Últimas vendas', 'Sem nomes: só a data, o setor, o plano e o valor');
    if (!N.ultimas_vendas.length) c4.append(el('p', 'empty', 'Nenhuma venda ainda.'));
    else {
      const t = el('table'), th = el('thead'), tr = el('tr');
      [['Data', 0], ['Setor', 0], ['Plano', 0], ['Valor', 1]].forEach(([h, n]) => tr.append(el('th', n ? 'n' : null, h)));
      th.append(tr); const tb = el('tbody');
      N.ultimas_vendas.forEach(v => { const r = el('tr'); r.append(el('td', null, ddmm(v.data)), el('td', null, v.setor), el('td', null, v.plano), el('td', 'n', brl(v.valor))); tb.append(r); });
      t.append(th, tb); c4.append(t);
    }
  }

  // Morning Brief
  const B = D.lista || {};
  const s2 = section(app, 'Morning Brief');
  const t2 = el('div', 'tiles');
  tile(t2, 'Leitores na lista', B.leitores != null ? int(B.leitores) : '-', B.descadastrados != null ? `${int(B.descadastrados)} pediram para sair` : 'Lista do Resend');
  if (B.semana_gratis != null) tile(t2, 'Na semana grátis', int(B.semana_gratis), 'Já contados nos leitores. Sem cartão, por 7 dias');
  const u = B.ultima || {};
  tile(t2, 'Última edição', u.data ? u.data.split('-').reverse().join('/') : 'nenhuma ainda',
    u.setores && u.setores.length ? `${u.setores.length} setores${u.falhas ? ', ' + u.falhas + ' com falha' : ''}` : 'A primeira sai segunda, antes das 7h');
  tile(t2, 'Edições enviadas', int(B.edicoes_enviadas), 'Desde o início');
  s2.append(t2);
  const st = B.status_envio || {};
  if (Object.keys(st).length) {
    const c = card(s2, 'Situação de cada envio da última edição');
    const t = el('table'), tb = el('tbody');
    const nomes = {sent: 'enviado', scheduled: 'agendado', queued: 'na fila', sending: 'enviando', draft: 'rascunho'};
    Object.entries(st).forEach(([k, v]) => { const r = el('tr'); r.append(el('td', null, k), el('td', 'n', nomes[v] || v)); tb.append(r); });
    t.append(tb); c.append(t);
  }

  // robots
  const s3 = section(app, 'Saúde dos robôs');
  const c5 = card(s3, 'Agora');
  statusList(c5, D.robos || []);
  const A = D.actions || {};
  const c6 = card(s3, 'Nas últimas 24 horas', 'Execuções no GitHub. As canceladas são normais: o radar cancela a própria fila.');
  if (A.erro || !A.por_robo) c6.append(el('p', 'empty', 'O GitHub não respondeu nesta atualização.'));
  else {
    const t = el('table'), th = el('thead'), tr = el('tr');
    [['Robô', 0], ['Deram certo', 1], ['Falharam', 1]].forEach(([h, n]) => tr.append(el('th', n ? 'n' : null, h)));
    th.append(tr); const tb = el('tbody');
    A.por_robo.forEach(r => { const row = el('tr'); row.append(el('td', null, r[0]), el('td', 'n', int(r[1])), el('td', 'n', int(r[2]))); tb.append(row); });
    t.append(th, tb); c6.append(t);
    if (A.falhas && A.falhas.length) {
      const p = el('p', 'cs'); p.style.marginTop = '12px'; p.textContent = 'Falhas recentes: ';
      A.falhas.forEach((f, i) => {
        const a = el('a', 'lk', `${f.nome} (${when(f.quando)})`);
        if (/^https:\/\/github\.com\//.test(f.url || '')) { a.href = f.url; a.target = '_blank'; a.rel = 'noopener'; }
        p.append(a); if (i < A.falhas.length - 1) p.append(document.createTextNode(', '));
      });
      c6.append(p);
    }
  }

  // site and search
  const S = D.site || {};
  const s4 = section(app, 'Site e buscas');
  const g4 = el('div', 'grid2'); s4.append(g4);
  const c7 = card(g4, `${int(S.paginas)} páginas publicadas`, 'As que estão no mapa do site, para o Google e o Bing');
  hbars(c7, S.por_tipo || [], int);
  const c8 = card(g4, 'Buscas e visitas');
  c8.append(el('p', 'empty', 'Quantas vezes o site aparece e é clicado no Google e no Bing está nos painéis deles. As visitas ao site, a origem delas e o funil da assinatura estão no Umami, um contador sem cookies.'));
  const lk = el('div', 'lks');
  [['Umami (visitas)', 'https://cloud.umami.is/analytics/eu/websites/e9d4a90c-9717-4183-8d10-47822b18810d'], ['Google Search Console', 'https://search.google.com/search-console/performance/search-analytics?resource_id=sc-domain%3Anowhawk.com'],
   ['Bing Webmaster Tools', 'https://www.bing.com/webmasters/home?siteUrl=https://nowhawk.com/'],
   ['Asaas', 'https://www.asaas.com/'], ['Resend', 'https://resend.com/broadcasts']].forEach(([n, h]) => {
    const a = el('a', 'lk', n); a.href = h; a.target = '_blank'; a.rel = 'noopener'; lk.append(a);
  });
  c8.append(lk);

  // the day's numbers
  const M = D.mercado || {};
  const s5 = section(app, 'Os números do dia');
  const t5 = el('div', 'tiles');
  if (M.selic) tile(t5, 'Selic', dec(M.selic.valor, 2) + '%', 'em ' + M.selic.data);
  if (M.dolar) tile(t5, 'Dólar', 'R$ ' + dec(M.dolar.valor, 2), 'em ' + M.dolar.data);
  if (M.ipca12) tile(t5, 'IPCA em 12 meses', dec(M.ipca12.valor, 2) + '%', 'IBGE');
  if (M.copom) tile(t5, 'Próxima decisão do Copom', ddmm(M.copom), M.copom.slice(0, 4));
  s5.append(t5);
  app.append(el('p', 'foot', 'Os números ficam criptografados no site e só abrem com a senha. Nenhum nome ou e-mail de cliente aparece aqui.'));
  scrollTo(0, 0);
}
})();
