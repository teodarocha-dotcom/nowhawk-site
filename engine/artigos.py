"""Articles: long texts published first on nowhawk.com, with the LinkedIn and YouTube versions linked back.

Each article is a dict in ARTIGOS; the text is the approved one, word for word. build_all() writes /artigos/ and one
page per article, and returns sitemap rows plus the urls that are new today (for IndexNow)."""
from datetime import date, datetime

import arquivo
import setores
from divulgacoes import page, crumbs, esc, SITE

FILME = {'url': 'https://youtu.be/4le7NWBUR2M', 'id': '4le7NWBUR2M', 'thumb': SITE + 'assets/filme-nowhawk.jpg',
         'name': 'Tomada de decisão na era do excesso de informação | NowHawk', 'duration': '2:50'}

ARTIGOS = [{
    'slug': 'tomada-de-decisao-na-era-do-excesso-de-informacao',
    'title': 'Tomada de decisão na era do excesso de informação',
    'desc': ('Em 1971, Herbert Simon escreveu que a riqueza de informação cria uma pobreza de atenção. '
             'Os números de Gloria Mark, Microsoft e McKinsey, um caso real de Ormuz e como o NowHawk dá peso ao que muda decisões.'),
    'published': '2026-12-21', 'modified': '2026-12-21',
    'linkedin': 'https://www.linkedin.com/pulse/tomada-de-decis%C3%A3o-na-era-do-excesso-informa%C3%A7%C3%A3o-nowhawk-nnlrf/',
    'about': ['tomada de decisão', 'excesso de informação', 'economia da atenção', 'inteligência de mercado', 'Herbert Simon'],
    'cites': [
        ('Herbert A. Simon, Designing Organizations for an Information-Rich World (1971)', None),
        ('Gloria Mark, entrevista à Universidade da Califórnia', 'https://www.universityofcalifornia.edu/news/how-sharpen-your-attention-and-meet-your-goals-2024'),
        ('Microsoft, Work Trend Index 2023: Will AI Fix Work?', 'https://www.microsoft.com/en-us/worklab/work-trend-index/will-ai-fix-work'),
        ('McKinsey, Decision making in the age of urgency (2019)', 'https://www.mckinsey.com/capabilities/people-and-organizational-performance/our-insights/decision-making-in-the-age-of-urgency'),
        ('Al Jazeera, Two more ships attacked in Hormuz as Iran remains defiant (21/12/2026)', 'https://www.aljazeera.com/news/2026/12/21/two-more-ships-attacked-in-hormuz-as-iran-remains-defiant'),
        ('Termômetro NowHawk de 21/12/2026', SITE + 'termometro/'),
    ],
    'body': """<p>Em 1971, o economista Herbert Simon escreveu que a riqueza de informação cria uma pobreza de atenção. Ele estava tratando de como desenhar organizações num mundo que começava a se encher de dados. Sete anos depois, ganhou o Nobel de Economia pelos estudos sobre como as organizações tomam decisões.</p>
<p>A frase tem 55 anos e descreve bem a primeira hora do dia de quem dirige uma empresa hoje. Alertas no celular, newsletters, grupos de mensagens, relatórios de bancos e corretoras. No fim de tudo, fica a sensação de que alguma coisa importante passou batido.</p>
<p>Criamos o NowHawk por causa dessa sensação, e ela tem mais fundamento do que parece.</p>
<section class="sec" aria-labelledby="a1"><h2 id="a1">Quarenta e sete segundos</h2>
<p>A pesquisadora Gloria Mark, da Universidade da Califórnia em Irvine, mede há mais de 20 anos quanto tempo as pessoas ficam numa mesma tela antes de trocar de tarefa. No primeiro estudo, publicado em 2004, a média era de dois minutos e meio. Por volta de 2020, tinha caído para 47 segundos.</p>
<p>A Microsoft fez outra pergunta a 31 mil pessoas em 31 países, no Work Trend Index de 2023: se havia, no expediente, tempo sem interrupção para se concentrar. Para 68%, não havia.</p>
<p>Entre os gestores, a McKinsey ouviu mais de 1.200 em 2019. Eles disseram passar, em média, 37% do tempo de trabalho tomando decisões. E 61% disseram que a maior parte desse tempo é mal aproveitada.</p>
<p>Somadas, as três pesquisas mostram gente que decide muito, com pouca atenção sobrando e cercada de informação. Ninguém ali reclama de falta de notícia. O que falta é saber o que pesa: as manchetes chegam todas com a mesma urgência, e poucas mudam alguma coisa na semana de um setor específico.</p></section>
<section class="sec" aria-labelledby="a2"><h2 id="a2">Dois navios em Ormuz, quatro pesos</h2>
<p>Um exemplo desta segunda-feira, 21 de dezembro. A Al Jazeera noticiou o ataque a mais dois navios no Estreito de Ormuz, uma das rotas mais importantes do petróleo no mundo.</p>
<p>No Morning Brief do NowHawk, o mesmo fato saiu com peso 5 em Energia e clima e em Indústria e logística, peso 3 em Serviços financeiros e peso 2 em Varejo e consumo.</p>
<p>Para energia, o motivo foi direto: frete, seguro e preço do barril, que chegam aos combustíveis. Na indústria, entraram também os desvios de rota e o custo de importar e exportar. No setor financeiro, o ponto era o efeito possível sobre câmbio, inflação e risco país. No varejo, o alerta foi menor: acompanhar custos logísticos e pedidos de importados em trânsito.</p>
<p>O diretor de uma distribuidora de combustíveis precisa saber disso antes da reunião das nove. O dono de uma rede de lojas pode ler à tarde, com calma.</p></section>
<section class="sec" aria-labelledby="a3"><h2 id="a3">O que a máquina faz e o que fica com quem decide</h2>
<p>O NowHawk lê fontes públicas do Brasil e do mundo a cada 15 minutos, 96 vezes por dia. Para cada um de nove setores da economia, separa de três a cinco fatos que podem mudar uma decisão. Cada fato ganha um peso de 1 a 5, a explicação de por que importa e o link da fonte original. Todo dia útil, antes das 7h, isso chega por e-mail.</p>
<p>Algumas regras não mudam. Só entram fontes públicas, e toda linha cita a sua. O texto não acrescenta nada que a fonte não tenha publicado. Uma checagem automática roda antes de cada envio. Não há recomendação de compra ou venda de ativos, nem lado político.</p>
<p>A inteligência artificial faz a parte em que é boa: ler tudo, rápido, sem cansar às seis da manhã. Escolher o que fazer com aquilo continua com quem responde pela decisão.</p></section>
<section class="sec" aria-labelledby="a4"><h2 id="a4">Saiba antes da reunião</h2>
<p>Simon escreveu aquela frase quando a informação ainda chegava em papel. Hoje ela chega no bolso, a cada minuto, e a atenção de quem decide ficou mais escassa.</p>
<p>Dá para testar o Morning Brief por 7 dias, sem custo, em <a href="/#start">nowhawk.com</a>. O filme com essa ideia, em menos de três minutos, está no <a href="https://youtu.be/4le7NWBUR2M" rel="noopener">canal do NowHawk no YouTube</a>.</p>
%FILME%</section>
<section class="sec" aria-labelledby="a5"><h2 id="a5">Fontes</h2>
<ul class="chg">
<li>Herbert A. Simon, “Designing Organizations for an Information-Rich World”, em Martin Greenberger (org.), <i>Computers, Communications, and the Public Interest</i>, Johns Hopkins Press, 1971.</li>
<li>Gloria Mark, <i>Attention Span</i> (2023), e <a href="https://www.universityofcalifornia.edu/news/how-sharpen-your-attention-and-meet-your-goals-2024" rel="noopener">entrevista à Universidade da Califórnia</a> sobre as medições de 2004 a 2020.</li>
<li>Microsoft, <a href="https://www.microsoft.com/en-us/worklab/work-trend-index/will-ai-fix-work" rel="noopener">Work Trend Index 2023: Will AI Fix Work?</a></li>
<li>McKinsey, <a href="https://www.mckinsey.com/capabilities/people-and-organizational-performance/our-insights/decision-making-in-the-age-of-urgency" rel="noopener">Decision making in the age of urgency</a> (2019).</li>
<li>Al Jazeera, <a href="https://www.aljazeera.com/news/2026/12/21/two-more-ships-attacked-in-hormuz-as-iran-remains-defiant" rel="noopener">Two more ships attacked in Hormuz as Iran remains defiant</a> (21/12/2026).</li>
<li><a href="/termometro/">Termômetro NowHawk de 21/12/2026</a>.</li>
</ul></section>
<p class="src2"><i>Informação e análise, não recomendação de investimento.</i></p>""",
}]

CSS = """
main.w>p{max-width:64ch}
.by{margin:6px 0 26px;color:var(--mute);font-size:15px}
.vid{margin:24px 0 0}.vid a{display:block;border-radius:14px;overflow:hidden}
.vid img{display:block;width:100%;height:auto}
.vid figcaption{margin-top:10px;font-size:15px;color:var(--mute)}
.alist{list-style:none;margin:20px 0 0;padding:0}
.alist li{padding:18px 0;border-top:1px solid var(--rule)}
.alist a{font:400 clamp(24px,3.4vw,32px)/1.15 var(--serif);color:var(--ink);text-decoration:none}
.alist p{margin:8px 0 0;max-width:64ch;color:#3B4056}
"""

MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']


def data_longa(iso):
    d = date.fromisoformat(iso)
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def filme_html():
    return (f'<figure class="vid"><a href="{FILME["url"]}" rel="noopener">'
            f'<img src="/assets/filme-nowhawk.jpg" width="1280" height="720" loading="lazy" '
            f'alt="Informação demais. Peso de menos. Filme do NowHawk no YouTube"></a>'
            f'<figcaption>Assista ao filme no YouTube ({FILME["duration"]})</figcaption></figure>')


def build_artigo(a, out_dir, icon_tag):
    url = f'{SITE}artigos/{a["slug"]}/'
    title = a['title'] + ' | NowHawk'
    trail = [('Início', SITE), ('Artigos', SITE + 'artigos/'), (a['title'], url)]
    cites = [{'@type': 'CreativeWork', 'name': n, **({'url': u} if u else {})} for n, u in a['cites']]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', '@id': url + '#article', 'url': url, 'mainEntityOfPage': url, 'headline': a['title'],
         'description': a['desc'], 'inLanguage': 'pt-BR', 'datePublished': a['published'], 'dateModified': a['modified'],
         'author': arquivo.ORG, 'publisher': arquivo.ORG, 'isPartOf': {'@id': SITE + '#website'},
         'image': FILME['thumb'], 'isAccessibleForFree': True,
         'about': [{'@type': 'Thing', 'name': t} for t in a['about']], 'keywords': ', '.join(a['about']),
         'citation': cites, 'sameAs': [a['linkedin']],
         'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, trail)]}
    body = (f'{crumbs(trail)}\n<h1>{esc(a["title"])}</h1>\n'
            f'<p class="by">NowHawk · {data_longa(a["published"])} · também no <a href="{a["linkedin"]}" rel="noopener">LinkedIn</a></p>\n'
            + a['body'].replace('%FILME%', filme_html()))
    h = page(title, a['desc'], url, ld, icon_tag, body, kind='article')
    h = h.replace('<style>', '<style>' + CSS, 1)
    h = h.replace(f'{SITE}assets/og-pt-3.png', FILME['thumb']).replace(
        '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">',
        '<meta property="og:image:width" content="1280">\n<meta property="og:image:height" content="720">')
    setores.write(out_dir, f'artigos/{a["slug"]}', h)
    return url


def build_hub(out_dir, icon_tag):
    url = SITE + 'artigos/'
    title = 'Artigos do NowHawk: análises para quem decide | NowHawk'
    desc = 'Textos do NowHawk sobre decisão, informação e economia, com a fonte de cada número.'
    trail = [('Início', SITE), ('Artigos', url)]
    items = sorted(ARTIGOS, key=lambda a: a['published'], reverse=True)
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [
             {'@type': 'ListItem', 'position': i + 1, 'url': f'{SITE}artigos/{a["slug"]}/', 'name': a['title']}
             for i, a in enumerate(items)]}},
        setores.crumbs_ld(url, trail)]}
    lis = ''.join(f'<li><a href="/artigos/{a["slug"]}/">{esc(a["title"])}</a>'
                  f'<p>{esc(a["desc"])}</p><p class="src2">{data_longa(a["published"])}</p></li>' for a in items)
    body = f'{crumbs(trail)}\n<h1>Artigos.</h1>\n<p class="lead">{esc(desc)}</p>\n<ul class="alist">{lis}</ul>\n'
    h = page(title, desc, url, ld, icon_tag, body)
    h = h.replace('<style>', '<style>' + CSS, 1)
    setores.write(out_dir, 'artigos', h)
    return url


def build_all(out_dir, home_html):
    icon_tag, mark = setores.brand(home_html)
    setores.brand_mark[0] = mark
    rows, fresh = [], []
    today = datetime.now(arquivo.BRT).date() if hasattr(arquivo, 'BRT') else date.today()
    last = max(a['modified'] for a in ARTIGOS)
    rows.append((build_hub(out_dir, icon_tag), 'weekly', '0.7', last, None))
    for a in ARTIGOS:
        u = build_artigo(a, out_dir, icon_tag)
        rows.append((u, 'monthly', '0.8', a['modified'], None))
        if (today - date.fromisoformat(a['modified'])).days <= 2:
            fresh += [u, SITE + 'artigos/']
    return rows, fresh
