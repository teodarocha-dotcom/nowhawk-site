"""/radar-executivo/: what an executive news radar is and how NowHawk filters the news by sector.

Text approved by Tenório (doc "Página Radar executivo: texto para aprovação"). Facts are the ones already on the
site: sources, weights, sectors, prices and rules."""
import arquivo
import setores
from divulgacoes import page, crumbs, esc, SITE

URL = SITE + 'radar-executivo/'
TITLE = 'Radar executivo: notícias filtradas por setor | NowHawk'
DESC = ('O NowHawk lê fontes públicas a cada 15 minutos e entrega, antes das 7h, os 3 fatos que pesam no seu setor, '
        'com peso de 1 a 5 e a fonte de cada linha.')

SETORES = [('varejo', 'Varejo e consumo'), ('financas', 'Serviços financeiros'), ('tecnologia', 'Tecnologia'),
           ('energia', 'Energia e clima'), ('saude', 'Saúde e farma'), ('midia', 'Mídia e entretenimento'),
           ('industria', 'Indústria e logística'), ('agro', 'Agronegócio'), ('publico', 'Setor público')]

FAQ = [
    ('O que é um radar executivo?',
     'Um serviço que acompanha as notícias e os dados por você e entrega só o que muda decisões no seu setor, com a fonte de '
     'cada informação. No NowHawk, isso chega por e-mail todo dia útil, antes das 7h.'),
    ('Qual a diferença entre um radar executivo e um clipping de notícias?',
     'O clipping junta todas as menções e deixa a leitura com você. O radar executivo do NowHawk lê as fontes por você, fica '
     'só com o que mexe no seu setor, dá a cada fato um peso de 1 a 5 e mostra a fonte de cada linha.'),
    ('De onde vêm as notícias?',
     'De fontes públicas: Agência Brasil para o Brasil; Canal Rural e AgFeed para o agronegócio; BBC, Al Jazeera, DW, '
     'France 24, The Guardian, NPR, ONU News, CNBC e The New York Times para o mundo; Banco Central e IBGE para os números.'),
    ('Como vocês decidem o peso de cada notícia?',
     'O peso mede o que o fato muda para empresas do seu setor: 5 muda decisões desta semana, 3 merece atenção e 1 é '
     'contexto. A inteligência artificial lê e propõe o peso seguindo regras fixas, e uma checagem automática roda antes de '
     'cada envio.'),
    ('O NowHawk recomenda investimentos?',
     'Não. É informação e análise. O NowHawk não recomenda comprar, vender ou manter ativos e não toma lado político.'),
    ('Quanto custa?',
     'O radar ao vivo do site e o Morning Brief são gratuitos: escolha o seu setor e deixe o seu e-mail. Para diretoria, '
     'comercial e compras, o NowHawk Empresas custa R$ 490 por mês, para até 5 pessoas, com 30 dias de teste.'),
]

CSS = """
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.cta2{display:flex;flex-wrap:wrap;gap:8px 22px;align-items:center;margin:26px 0 0}
.steps{margin:16px 0 0;padding-left:22px;max-width:64ch}
.steps li{padding:8px 0 8px 6px}
.setl{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 0;padding:0;list-style:none}
.setl a{display:inline-block;padding:10px 16px;border-radius:999px;background:#fff;color:var(--ink);text-decoration:none;font-weight:600;font-size:15px}
.cmp th,.cmp td{text-align:left;vertical-align:top;white-space:normal}
.cmp{min-width:640px}
"""


def build(out_dir, icon_tag):
    trail = [('Início', SITE), ('Radar executivo', URL)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': URL + '#page', 'url': URL, 'name': TITLE, 'description': DESC, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'about': {'@id': SITE + '#morning-brief'}, 'publisher': arquivo.ORG,
         'breadcrumb': {'@id': URL + '#crumbs'}, 'dateModified': MODIFIED,
         'keywords': 'radar executivo, notícias filtradas por setor, resumo de notícias para executivos, inteligência de mercado'},
        setores.service_ld(URL),
        {'@type': 'FAQPage', '@id': URL + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]},
        setores.crumbs_ld(URL, trail)]}
    setl = ''.join(f'<li><a href="/setores/{s}/">{esc(n)}</a></li>' for s, n in SETORES)
    qa = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in FAQ)
    body = f"""{crumbs(trail)}
<h1>Radar executivo: notícias filtradas por setor.</h1>
<p class="lead">Um radar executivo lê as notícias por você e entrega só o que pode mudar uma decisão no seu setor. O NowHawk faz isso a cada 15 minutos, com fontes públicas do Brasil e do mundo, e manda o resultado por e-mail todo dia útil, antes das 7h.</p>
<div class="cta2"><a class="btn btn-co" href="/#teste">Receber grátis</a><a class="try" href="/exemplo/">Ver um Morning Brief de verdade</a></div>
<section class="sec" aria-labelledby="r1"><h2 id="r1">Como o NowHawk filtra as notícias</h2>
<ol class="steps">
<li><b>Lê.</b> Fontes públicas do Brasil e do mundo, 96 vezes por dia: Agência Brasil, Canal Rural, AgFeed, BBC, Al Jazeera, DW, France 24, The Guardian, NPR, ONU News, CNBC e The New York Times, além do Banco Central e do IBGE.</li>
<li><b>Escolhe.</b> Para cada um dos nove setores, separa os fatos que podem mudar uma decisão e fica com os 3 de maior peso. Crimes isolados, esportes, celebridades e curiosidades ficam de fora.</li>
<li><b>Pesa.</b> Cada fato ganha um peso de 1 a 5: 5 muda decisões desta semana, 3 merece atenção e 1 é contexto que vale saber. Junto vêm o motivo e o link da fonte original.</li>
<li><b>Entrega.</b> Todo dia útil, antes das 7h, no seu e-mail. O <a href="/#radar">radar ao vivo</a> do site é gratuito e se atualiza a cada 15 minutos.</li>
</ol></section>
<section class="sec" aria-labelledby="r2"><h2 id="r2">Um fato, pesos diferentes</h2>
<p>Em 21 de dezembro de 2026, a Al Jazeera noticiou o ataque a mais dois navios no Estreito de Ormuz. No Morning Brief, o fato saiu com peso 5 em Energia e clima e em Indústria e logística, peso 3 em Serviços financeiros e peso 2 em Varejo e consumo. Cada leitor recebeu o fato medido pelo que ele muda no próprio setor. O caso completo está no artigo <a href="/artigos/tomada-de-decisao-na-era-do-excesso-de-informacao/">Tomada de decisão na era do excesso de informação</a>.</p></section>
<section class="sec" aria-labelledby="r3"><h2 id="r3">Para quais setores</h2>
<p>Cada nome leva à página do setor, com as últimas edições.</p>
<ul class="setl">{setl}</ul></section>
<section class="sec" aria-labelledby="r4"><h2 id="r4">Radar executivo, clipping ou newsletter</h2>
<div class="scroll"><table class="tbl cmp"><thead><tr><th scope="col"><span class="vh">Comparação</span></th><th scope="col">Radar executivo NowHawk</th><th scope="col">Clipping</th><th scope="col">Newsletter</th></tr></thead><tbody>
<tr><th scope="row">O que entrega</th><td>Os 3 fatos que mais pesam no seu setor</td><td>Todas as menções a um tema ou marca</td><td>O mesmo resumo para todos os leitores</td></tr>
<tr><th scope="row">Quem filtra</th><td>O NowHawk, por setor, com peso de 1 a 5</td><td>Você, depois de receber</td><td>O editor, pensando no público geral</td></tr>
<tr><th scope="row">Quando chega</th><td>Radar a cada 15 minutos; e-mail todo dia útil antes das 7h</td><td>Varia</td><td>Em geral, uma vez por dia</td></tr>
<tr><th scope="row">Fonte de cada linha</th><td>Sempre, com link</td><td>Depende do serviço</td><td>Depende do serviço</td></tr>
</tbody></table></div></section>
<section class="sec" aria-labelledby="r5"><h2 id="r5">Quanto custa</h2>
<p>O radar ao vivo do site e o Morning Brief são gratuitos, sem cartão e sem prazo para acabar. Para diretoria, comercial e compras, o <a href="/#teams">NowHawk Empresas</a> custa R$ 490 por mês, para até 5 pessoas, e começa com indústria e logística.</p>
<div class="cta2"><a class="btn btn-co" href="/#teste">Receber grátis</a></div></section>
<section class="sec qa" aria-labelledby="r6"><h2 id="r6">Perguntas frequentes</h2>
{qa}</section>
<p class="src2"><i>Informação e análise, não recomendação de investimento.</i> Veja <a href="/metodo/">nossos padrões</a>.</p>
"""
    h = page(TITLE, DESC, URL, ld, icon_tag, body)
    h = h.replace('<style>', '<style>' + CSS, 1)
    setores.write(out_dir, 'radar-executivo', h)
    return URL


MODIFIED = '2026-12-23'


def build_all(out_dir, home_html):
    from datetime import date, datetime
    icon_tag, mark = setores.brand(home_html)
    setores.brand_mark[0] = mark
    u = build(out_dir, icon_tag)
    today = datetime.now(arquivo.BRT).date() if hasattr(arquivo, 'BRT') else date.today()
    fresh = [u] if (today - date.fromisoformat(MODIFIED)).days <= 2 else []
    return [(u, 'monthly', '0.9', MODIFIED, None)], fresh
