"""/videos/ and one page per video: what the video says, every number with its source, and the invitation to the free Morning Brief.

The texts come from the approved scripts of the videos. A video that already has an article (/artigos/) keeps it as its
page, so the same text never lives at two addresses; the list links there. build_all() returns sitemap rows plus the urls
that are new today (for IndexNow)."""
from datetime import date, datetime

import arquivo
import setores
from artigos import CSS as ART_CSS, data_longa
from divulgacoes import SITE, crumbs, esc, page

ANFAVEA = 'https://anfavea.com.br/site/wp-content/uploads/2025/11/Estudo-Anfavea-pegada_revisado.pdf'
ICCT = 'https://theicct.org/wp-content/uploads/2023/10/Brazil-LDV-LCA-report-A4-PORT-v4.pdf'
SIDRA = 'https://sidra.ibge.gov.br/tabela/7060'

VIDEOS = [{
    'slug': 'carro-flex-ou-eletrico-qual-polui-mais', 'yt': 'h_6BVQCXP88', 'url': 'https://youtube.com/shorts/h_6BVQCXP88',
    'title': 'Seu flex polui igual a um carro elétrico?', 'img': 'video-eletrico.jpg', 'iso': 'PT48S', 'dur': '48 segundos',
    'alt': 'Qual polui menos, o flex ou o elétrico? Short do NowHawk no YouTube',
    'published': '2026-12-22', 'setor': 'energia',
    'desc': ('Rodar 100 km custa R$ 43 na gasolina e R$ 13 no elétrico carregado em casa. Na poluição, dois estudos discordam sobre o etanol. '
             'Veja cada número com a fonte.'),
    'lead': 'No bolso, o elétrico gasta bem menos para rodar, mas custa mais caro para comprar. Na poluição, dois estudos discordam.',
    'body': [
        ('No bolso', ['100 km na gasolina custam R$ 43. No elétrico, carregando em casa, R$ 13. A diferença é de R$ 30 a cada 100 km.',
                      'Só que o elétrico custa mais caro. Cada R$ 10 mil a mais no preço pedem 33 mil km rodados para voltar.']),
        ('Na poluição', ['O elétrico não tem escapamento, mas quase metade da emissão dele vem da bateria.',
                         'Para a Anfavea, a associação das montadoras, o elétrico com bateria chinesa emite 14 toneladas de CO₂ na vida inteira do carro. '
                         'O flex na gasolina emite 35. O flex no etanol, 14: empate.',
                         'O ICCT, instituto de transporte limpo, discorda. Para ele, o elétrico emite metade do flex no etanol.']),
        ('Onde os dois concordam', ['A gasolina é a pior opção nas duas contas.'])],
    'nums': [
        ('R$ 43 e R$ 13 a cada 100 km', 'R$ 43,29 e R$ 13,17, com o mesmo modelo nas versões flex e elétrica',
         [('Consumo: Inmetro, tabela de 9/12/2026', 'https://www.gov.br/inmetro/pt-br/assuntos/regulamentacao/avaliacao-da-conformidade/programa-brasileiro-de-etiquetagem/tabelas-de-eficiencia-energetica/veiculos-automotivos-pbe-veicular'),
          ('Gasolina: ANP, 13 a 19/12/2026, R$ 6,45 o litro', 'https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas'),
          ('Luz: tarifas residenciais da Aneel, com impostos, cerca de R$ 1,08 por kWh', 'https://dadosabertos.aneel.gov.br/dataset/tarifas-distribuidoras-energia-eletrica')]),
        ('33 mil km para cada R$ 10 mil', '33.198 km. A conta considera só combustível e luz em casa. Seguro, IPVA e manutenção ficaram de fora',
         [('Conta do NowHawk, com os números acima', None)]),
        ('14, 35 e 14 toneladas de CO₂', '14,2 no elétrico com bateria chinesa, 35,5 na gasolina e 14,0 no etanol', [('Anfavea e BCG, Caminhos da Descarbonização, 2025', ANFAVEA)]),
        ('O elétrico emite metade do etanol', '52 e 107 gramas de CO₂ por km na vida inteira, carro médio', [('ICCT Brasil, 2023', ICCT)])],
}, {
    'slug': 'por-que-tudo-esta-tao-caro-no-brasil', 'yt': '4ohFBhQprVE', 'url': 'https://youtu.be/4ohFBhQprVE',
    'title': 'Por que tudo está tão caro no Brasil?', 'img': 'video-cafe.jpg', 'iso': 'PT4M24S', 'dur': '4:24',
    'alt': 'Caiu. E continua caro. Vídeo do NowHawk no YouTube',
    'published': '2026-12-22', 'setor': 'varejo',
    'desc': ('O café ficou 19% mais barato em 1 ano e ainda custa 54% a mais que há 3 anos. As 6 mãos que mexem no preço de quase tudo, '
             'com a fonte de cada número.'),
    'lead': 'O café ficou 19% mais barato em 1 ano. Mesmo assim, custa 54% a mais que há 3 anos. São 6 mãos no mesmo pacote, do pé até a xícara.',
    'body': [
        ('Caiu, e continua caro', ['O que custava R$ 10 foi para R$ 13,27, depois R$ 18,94, e agora caiu para R$ 15,39. '
                                   'Quando a inflação cai, o preço não volta. Ele só passa a subir mais devagar.']),
        ('O céu e o mundo', ['Em 2024, faltou chuva e sobrou calor nas lavouras do Brasil, e o preço subiu por 18 meses seguidos. Em 2026, a Conab estima a maior safra que já mediu, e o preço cedeu.',
                             'A referência de preço fica em uma bolsa em Nova York, em dólar. Por isso o maior produtor do planeta também paga caro.']),
        ('A estrada e os juros', ['65% da carga do Brasil anda de caminhão, a diesel. O diesel ficou 18% mais caro em 1 ano.',
                                  'A Selic, em 13,75% ao ano, ajuda a segurar os preços, mas encarece o estoque do mercado e a fatura do cartão.']),
        ('O imposto e o balcão', ['O café do pacote já tem PIS e Cofins zerados, e vai ter CBS e IBS zerados também. Sobra o ICMS, que é de cada estado.',
                                  'Na padaria, em São Paulo, a xícara custa em média R$ 6,98 e leva menos de R$ 1 de pó. Em 1 ano, o pacote caiu 21% e a xícara subiu 10%.'])],
    'nums': [
        ('19% mais barato, 54% mais caro', 'Café moído em 12 meses: +32,66% (nov/2024), +42,79% (nov/2025) e -18,77% (nov/2026)', [('IBGE, IPCA, tabela 7060', SIDRA)]),
        ('Seca e calor em 2024', 'Safra menor no Brasil e no Vietnã', [('Procon-SP e Dieese', 'https://www.procon.sp.gov.br/wp-content/uploads/2025/01/CBAnual24.pdf')]),
        ('18 meses seguidos de alta', '99,46% no período', [('IBGE, na Agência Brasil', 'https://agenciabrasil.ebc.com.br/economia/noticia/2025-08/preco-do-cafe-cai-pela-primeira-vez-depois-de-18-meses-diz-ibge')]),
        ('A maior safra que a Conab já mediu', '67,6 milhões de sacas em 2026, estimativa', [('Conab', 'https://www.gov.br/conab/pt-br/assuntos/noticias/producao-de-cafe-e-estimada-em-67-6-milhoes-de-sacas-influenciada-por-bienalidade-positiva-em-2026')]),
        ('39 milhões de sacas exportadas', 'De janeiro a novembro de 2026', [('Cecafé', 'https://www.cecafe.com.br/publicacoes/noticias/brasil-exporta-4-4-milhoes-sacas-cafe-novembro-20261209/')]),
        ('Dólar acima de R$ 6', 'Dezembro de 2024', [('Agência Brasil', 'https://agenciabrasil.ebc.com.br/economia/noticia/2024-12/dolar-bate-recorde-nominal-e-fecha-r-607-apos-dados-dos-eua')]),
        ('65% da carga de caminhão', '65,8% por rodovia', [('CNT', 'https://cnt.org.br/agencia-cnt/investimentos-em-infraestrutura-seguem-abaixo-do-necessrio-aponta-cnt')]),
        ('Quase 20% do petróleo do mundo', 'Pelo Estreito de Ormuz, antes do conflito de 2026', [('EIA', 'https://www.eia.gov/international/analysis/special-topics/World_Oil_Transit_Chokepoints')]),
        ('Diesel 18% mais caro', 'S10 a R$ 7,19, alta de 18,45% em 12 meses', [('ANP, semana de 29/11 a 5/12/2026', 'https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/arquivos-precos/arq-sintese-semanal/2026/sintese-precos-49.pdf')]),
        ('Rotativo a 446% ao ano', '445,99% em outubro de 2026. R$ 100 viram R$ 115 em um mês', [('Banco Central, série 22022', 'https://api.bcb.gov.br/dados/serie/bcdata.sgs.22022/dados/ultimos/6?formato=json')]),
        ('PIS e Cofins zero no café', 'Artigo 1º, inciso XXI', [('Lei 10.925, de 2004', 'https://www2.camara.leg.br/legin/fed/lei/2004/lei-10925-23-julho-2004-533112-normaatualizada-pl.html')]),
        ('CBS e IBS zero no café', 'Início previsto para 1º de março de 2027. O plenário do STF ainda vai julgar a data',
         [('Receita Federal', 'https://www.gov.br/fazenda/pt-br/assuntos/noticias/2026/dezembro/arquivo/cartilha-cbs-perguntas-e-respostas/'),
          ('Advocacia-Geral da União', 'https://www.gov.br/agu/pt-br/comunicacao/noticias/ministro-toffoli-homologa-acordo-e-adia-inicio-da-reforma-tributaria-1')]),
        ('Xícara a R$ 6,98', 'De R$ 6,37 para R$ 6,98, em 50 padarias de São Paulo', [('Procon-SP, setembro de 2026', 'https://www.procon.sp.gov.br/wp-content/uploads/2026/10/Relatorio-Padaria-2026-NP.pdf')]),
        ('Pacote 21% mais barato', '500 g: de R$ 30,07 para R$ 23,88', [('Procon-SP e Dieese, setembro de 2026', 'https://www.procon.sp.gov.br/wp-content/uploads/2026/10/CB-setembro-2026-com-comparativo-anual.pdf')])],
}]

# videos whose page is the article with the full text
NOS_ARTIGOS = [
    {'title': 'Guerras, IA e terras raras: o que 2026 deixa para os negócios em 2027', 'href': '/artigos/guerras-ia-e-terras-raras-2026/',
     'img': 'documentario-2026.jpg', 'dur': '9:39', 'published': '2026-12-22',
     'desc': 'Três objetos explicam 2026: um navio, um chip e um ímã. O que cada gargalo muda em 9 setores.'},
    {'title': 'Tomada de decisão na era do excesso de informação', 'href': '/artigos/tomada-de-decisao-na-era-do-excesso-de-informacao/',
     'img': 'filme-nowhawk.jpg', 'dur': '2:50', 'published': '2026-12-21',
     'desc': 'Falta peso, não informação. O filme do NowHawk sobre atenção e decisão.'}]

CSS = ART_CSS + """
.vid a{position:relative}
.vid a::after{content:"";position:absolute;right:22px;bottom:22px;width:78px;height:78px;border-radius:50%;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='%231534C9' d='M9 6.5v11l9-5.5z'/%3E%3C/svg%3E") center/46px no-repeat;box-shadow:0 14px 40px -12px rgba(4,10,60,.6)}
.vgo{display:flex;flex-wrap:wrap;gap:6px 22px;align-items:center;margin:24px 0 0;padding:20px 24px;border-radius:18px;background:#fff}
.vgo p{margin:0;flex:1 1 280px;max-width:52ch}.vgo .btn{background:var(--co);color:#fff}
.sec p+p{margin-top:12px}
.fonts{list-style:none;margin:20px 0 0;padding:0}
.fonts li{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr) minmax(0,1.2fr);gap:4px 28px;padding:14px 0;border-top:1px solid var(--rule);font-size:16px;line-height:1.45}
.fonts b{font-weight:600}.fonts span{color:#3B4056}.fonts em{font-style:normal;display:grid;gap:6px;align-content:start}
.fonts a{text-underline-offset:3px;color:var(--co)}
.vlist{list-style:none;margin:28px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:36px 32px}
.vlist a{display:block;text-decoration:none;color:var(--ink)}
.vlist img{display:block;width:100%;height:auto;border-radius:14px}
.vlist h2{font:400 clamp(24px,2.6vw,31px)/1.12 var(--serif);margin:14px 0 6px}
.vlist a:hover h2{color:var(--co);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
.vlist p{margin:0;color:#3B4056;font-size:16px}.vlist .d{margin-top:6px;font-size:14px;color:var(--mute)}
@media(max-width:700px){.vgo{gap:16px;padding:20px}.vgo p{flex-basis:100%}.vlist{grid-template-columns:minmax(0,1fr);gap:28px}.fonts li{grid-template-columns:minmax(0,1fr)}.vid a::after{width:50px;height:50px;right:10px;bottom:10px;background-size:28px}.vgo .btn{width:100%}}
"""


def build_video(v, out_dir, icon_tag):
    url = f'{SITE}videos/{v["slug"]}/'
    img = f'{SITE}assets/{v["img"]}'
    title = v['title'] + ' | NowHawk'
    trail = [('Início', SITE), ('Vídeos', SITE + 'videos/'), (v['title'], url)]
    cites = [{'@type': 'CreativeWork', 'name': n, 'url': u} for _, _, fs in v['nums'] for n, u in fs if u]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'VideoObject', '@id': url + '#video', 'name': v['title'], 'description': v['desc'], 'thumbnailUrl': [img],
         'uploadDate': v['published'] + 'T12:00:00-03:00', 'duration': v['iso'], 'embedUrl': f'https://www.youtube.com/embed/{v["yt"]}',
         'url': v['url'], 'inLanguage': 'pt-BR', 'publisher': arquivo.ORG, 'isAccessibleForFree': True},
        {'@type': 'WebPage', '@id': url + '#page', 'url': url, 'name': title, 'description': v['desc'], 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'datePublished': v['published'], 'dateModified': v['published'],
         'mainEntity': {'@id': url + '#video'}, 'citation': cites, 'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, trail)]}
    secs = ''.join(f'<section class="sec" aria-labelledby="v{i}"><h2 id="v{i}">{esc(h)}</h2>' + ''.join(f'<p>{esc(p)}</p>' for p in ps) + '</section>\n'
                   for i, (h, ps) in enumerate(v['body'], 1))
    rows = ''.join(f'<li><b>{esc(a)}</b><span>{esc(b)}.</span><em>' + ''.join(
        (f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(n)}</a>' if u else f'<span>{esc(n)}</span>') for n, u in fs) + '</em></li>' for a, b, fs in v['nums'])
    body = (f'{crumbs(trail)}\n<h1>{esc(v["title"])}</h1>\n<p class="lead">{esc(v["lead"])}</p>\n'
            f'<figure class="vid"><a href="{v["url"]}" target="_blank" rel="noopener" aria-label="Assistir no YouTube: {esc(v["title"])}">'
            f'<img src="/assets/{v["img"]}" width="1280" height="720" alt="{esc(v["alt"])}"></a>'
            f'<figcaption>Assista no YouTube ({v["dur"]})</figcaption></figure>\n'
            f'<div class="vgo"><p><b>Todo dia tem um número assim que mexe com o seu setor.</b> O NowHawk manda por e-mail, antes das 7h, com a fonte.</p>'
            f'<a class="btn" href="/?setor={v["setor"]}#teste">Receber grátis</a></div>\n'
            f'{secs}<section class="sec" id="fontes" aria-labelledby="vf"><h2 id="vf">Cada número, com a fonte</h2>\n<ul class="fonts">{rows}</ul>\n'
            f'<p class="src2">Números lidos em {data_longa(v["published"])}. Informação e análise, não recomendação de investimento.</p></section>\n'
            '<p class="note"><a href="/videos/">Ver todos os vídeos</a></p>\n')
    h = page(title, v['desc'], url, ld, icon_tag, body, kind='article')
    h = h.replace('<style>', '<style>' + CSS, 1)
    h = h.replace(f'{SITE}assets/og-pt-3.png', img).replace(
        '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">',
        '<meta property="og:image:width" content="1280">\n<meta property="og:image:height" content="720">')
    setores.write(out_dir, f'videos/{v["slug"]}', h)
    return url


def build_hub(out_dir, icon_tag):
    url = SITE + 'videos/'
    title = 'Vídeos do NowHawk, com a fonte de cada número | NowHawk'
    desc = 'Economia e negócios em vídeos curtos, com a fonte de cada número na página de cada um.'
    trail = [('Início', SITE), ('Vídeos', url)]
    items = [{'title': v['title'], 'href': f'/videos/{v["slug"]}/', 'img': v['img'], 'dur': v['dur'], 'published': v['published'], 'desc': v['lead']}
             for v in VIDEOS] + NOS_ARTIGOS
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': url + '#page', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'pt-BR',
         'isPartOf': {'@id': SITE + '#website'}, 'publisher': arquivo.ORG, 'breadcrumb': {'@id': url + '#crumbs'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [
             {'@type': 'ListItem', 'position': i + 1, 'url': SITE + a['href'].lstrip('/'), 'name': a['title']} for i, a in enumerate(items)]}},
        setores.crumbs_ld(url, trail)]}
    lis = ''.join(f'<li><a href="{a["href"]}"><img src="/assets/{a["img"]}" width="1280" height="720" loading="lazy" alt="">'
                  f'<h2>{esc(a["title"])}</h2><p>{esc(a["desc"])}</p><p class="d">{a["dur"]}, {data_longa(a["published"])}</p></a></li>' for a in items)
    body = f'{crumbs(trail)}\n<h1>Vídeos.</h1>\n<p class="lead">{esc(desc)}</p>\n<ul class="vlist">{lis}</ul>\n'
    h = page(title, desc, url, ld, icon_tag, body)
    h = h.replace('<style>', '<style>' + CSS, 1)
    setores.write(out_dir, 'videos', h)
    return url


def build_all(out_dir, home_html):
    icon_tag, mark = setores.brand(home_html)
    setores.brand_mark[0] = mark
    rows, fresh = [], []
    today = datetime.now(arquivo.BRT).date() if hasattr(arquivo, 'BRT') else date.today()
    last = max(v['published'] for v in VIDEOS)
    rows.append((build_hub(out_dir, icon_tag), 'weekly', '0.7', last, None))
    for v in VIDEOS:
        u = build_video(v, out_dir, icon_tag)
        rows.append((u, 'monthly', '0.8', v['published'], None))
        if (today - date.fromisoformat(v['published'])).days <= 2:
            fresh += [u, SITE + 'videos/']
    return rows, fresh
