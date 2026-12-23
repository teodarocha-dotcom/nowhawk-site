"""Articles: long texts published first on nowhawk.com, with the LinkedIn and YouTube versions linked back.

Each article is a dict in ARTIGOS; the text is the approved one, word for word. build_all() writes /artigos/ and one
page per article, and returns sitemap rows plus the urls that are new today (for IndexNow)."""
from datetime import date, datetime

import arquivo
import setores
from divulgacoes import page, crumbs, esc, SITE

FILME = {'url': 'https://youtu.be/4le7NWBUR2M', 'id': '4le7NWBUR2M', 'thumb': SITE + 'assets/filme-nowhawk.jpg',
         'name': 'Tomada de decisão na era do excesso de informação | NowHawk', 'duration': '2:50', 'img': 'filme-nowhawk.jpg',
         'alt': 'Informação demais. Peso de menos. Filme do NowHawk no YouTube', 'legenda': 'Assista ao filme no YouTube'}

DOC = {'url': 'https://youtu.be/LjzhA3D0P4c', 'id': 'LjzhA3D0P4c', 'thumb': SITE + 'assets/documentario-2026.jpg', 'img': 'documentario-2026.jpg',
       'name': 'Guerras, IA e terras raras: o que 2026 deixa para os negócios em 2027', 'duration': '9:39',
       'alt': '3 objetos explicam 2026. Documentário do NowHawk no YouTube', 'legenda': 'Assista ao documentário no YouTube'}

ARTIGOS = [{
    'slug': 'guerras-ia-e-terras-raras-2026',
    'title': 'Guerras, IA e terras raras: o que 2026 deixa para os negócios em 2027',
    'desc': ('Três objetos explicam 2026: um navio, um chip e um ímã. Os três gargalos do ano, o que cada um muda em 9 setores e as datas de 2027 '
             'que merecem atenção.'),
    'published': '2026-12-22', 'modified': '2026-12-22', 'filme': DOC,
    'about': ['Estreito de Ormuz', 'terras raras', 'inteligência artificial', 'chips', 'economia brasileira em 2027'],
    'cites': [('Documentário no YouTube', 'https://youtu.be/LjzhA3D0P4c')],
    'body': """%FILME%
<p>Três objetos explicam 2026 e ajudam a ler o que vem em 2027: um navio, na boca de um estreito, um chip, menor que uma unha, um ímã, feito de metais que pouca gente sabe pronunciar.</p>
<p>Cada um é um gargalo. E quem controla um gargalo dita o ritmo de todo o resto.</p>
<section class="sec" aria-labelledby="d1"><h2 id="d1">O estreito</h2>
<p>Comece pelo mar. Pelo Estreito de Ormuz passam cerca de 20 milhões de barris de petróleo por dia. É um em cada quatro barris que o mundo transporta por navio.</p>
<p>No fim de fevereiro de 2026, a guerra entre Estados Unidos, Israel e Irã transformou essa passagem num corredor de risco. O tráfego parou, voltou aos poucos e não voltou ao normal. A Agência Internacional de Energia chamou o choque de a maior interrupção de oferta da história do mercado de petróleo.</p>
<p>No pico, em abril, o barril chegou a custar mais de 60% acima do nível de antes da guerra. Em dezembro, os ataques voltaram a crescer. Só no dia 16, até oito petroleiros foram alvo.</p>
<p>Ormuz não está sozinho. No Mar Vermelho, armadores desviam rotas pelo sul da África. No Mar Negro, a guerra na Ucrânia chegou aos navios comerciais.</p>
<p>O efeito se repete: viagem mais longa, seguro mais caro, prazo incerto. Em março, o seguro de guerra para entrar no Golfo chegou a 1% do valor do navio, renovado a cada sete dias.</p>
<p>E o Brasil, que produz petróleo, ainda depende de diesel importado. No começo de 2026, quase 30% do diesel ofertado no país vinha de fora.</p></section>
<section class="sec" aria-labelledby="d2"><h2 id="d2">O chip</h2>
<p>O segundo gargalo cabe na ponta do dedo. A inteligência artificial virou a maior obra de infraestrutura do planeta. Amazon, Alphabet, Microsoft e Meta indicam investir mais de 720 bilhões de dólares em 2026, cerca de 75% a mais que no ano anterior. A maior parte vai para data centers e chips.</p>
<p>Pela projeção da Agência Internacional de Energia, o consumo de eletricidade dos data centers quase dobra até 2030 e passa do que o Japão inteiro consome hoje.</p>
<p>E o chip mais avançado virou assunto de Estado. Em Washington, um pacote de regras para apertar a venda de chips e de máquinas de fabricação para a China entrou no projeto de defesa. Em dezembro, a Câmara rejeitou o texto, e a discussão ficou para 2027. Pequim já avisou que vai retaliar se as regras passarem.</p>
<p>O Brasil entra na disputa pela porta da energia e da regra. O país fechou o primeiro semestre com 706 megawatts em data centers e criou o Redata, um regime tributário para atrair os próximos.</p></section>
<section class="sec" aria-labelledby="d3"><h2 id="d3">O ímã</h2>
<p>O terceiro gargalo vem da terra. Terras raras são 17 elementos químicos. Viram ímãs potentes, que estão em carros elétricos, turbinas eólicas, celulares e sistemas militares.</p>
<p>A dificuldade não é achar a rocha, é refiná-la. Em 2024, a China respondeu por 60% da mineração das terras raras usadas em ímãs, 91% do refino e 94% da produção de ímãs.</p>
<p>Desde abril de 2025, sete desses elementos só saem da China com licença. Algumas montadoras tiveram de reduzir a produção. Regras ainda mais amplas, anunciadas em outubro de 2025, estão suspensas até 10 de janeiro de 2027. Em dezembro, China e Estados Unidos disseram que vão prorrogar a trégua, sem dizer até quando.</p>
<p>O Brasil tem a segunda maior reserva do mundo, cerca de 21 milhões de toneladas, mas tem uma única mina em produção comercial, a Serra Verde, em Goiás, e nenhuma refinaria. Em 2026, a mina se uniu à americana USA Rare Earth, num negócio de 2,8 bilhões de dólares. E o país criou uma política nacional para processar esses minerais aqui.</p>
<p>Ter a rocha não basta. Conta quem domina o caminho até o ímã.</p></section>
<section class="sec" aria-labelledby="d4"><h2 id="d4">Os 9 setores</h2>
<p>Três gargalos. Agora, o que cada um muda.</p>
<p>No <a href="/setores/varejo/">varejo</a>, o gargalo chega pela etiqueta. O frete da Ásia ficou mais caro e, pior, imprevisível. A Selic está em 13,75% e o crédito segue caro. Em 2027, de olho na inflação: o mercado projeta 5,32%, ainda acima da meta.</p>
<p>Nos <a href="/setores/financas/">bancos</a>, a guerra aparece no juro e a inteligência artificial aparece no orçamento. O Copom manteve a Selic em 13,75% na última reunião do ano. Os bancos previram investir 50,4 bilhões em tecnologia em 2026, cerca de 3 bilhões em inteligência artificial e dados, e prometem ser mais agressivos em 2027.</p>
<p>Na <a href="/setores/tecnologia/">tecnologia</a>, a disputa é por chip e por energia. O preço dos chips subiu e já pesa no orçamento das gigantes. O Brasil deve fechar 2026 com cerca de 840 megawatts em data centers. Em 2027, de olho em Washington: as novas regras para chips voltam à mesa.</p>
<p>Em <a href="/setores/energia/">energia</a>, dois movimentos ao mesmo tempo. O petróleo ficou refém de Ormuz e o governo paga R$ 2,12 por litro para segurar o preço do diesel. E os data centers devem dobrar o consumo de eletricidade até 2030. Em 2027, de olho em Ormuz e no custo de segurar o diesel.</p>
<p>Na <a href="/setores/saude/">saúde</a>, o gargalo é invisível na farmácia. O Brasil fabrica a maior parte dos remédios que vende, mas importa cerca de 95% dos princípios ativos, sobretudo da China e da Índia. Em 2027, de olho nas rotas e nos estoques.</p>
<p>Na <a href="/setores/midia/">mídia</a>, a pergunta é quem paga pelo conteúdo que treina a inteligência artificial. O texto do marco legal em discussão na Câmara prevê remunerar autores e permitir que eles proíbam o uso das próprias obras. Em 2027, de olho em fevereiro: é quando a votação deve acontecer.</p>
<p>Na <a href="/setores/industria/">indústria</a>, o ímã e o navio chegam juntos. Motores e equipamentos dependem de ímãs que, em 94% dos casos, saem da China. E cada desvio pelo sul da África acrescenta dias e seguro ao custo. Em 2027, de olho na nova data da trégua com a China.</p>
<p>No <a href="/setores/agro/">agro</a>, Ormuz está dentro do saco de adubo. O Brasil importa cerca de 85% dos fertilizantes que usa. Com o Estreito fechado, a ureia nos portos brasileiros passou de cerca de 480 para mais de 700 dólares por tonelada. Em 2027, de olho no porto: é ali que começa o custo da próxima safra.</p>
<p>No <a href="/setores/publico/">setor público</a>, 2026 foi o ano de escrever regras. Uma política para minerais críticos, com até 7 bilhões em incentivos. Um regime para data centers. E segurar o diesel custa entre 8 e 10 bilhões de reais por mês. Em 2027, de olho em como essas regras saem do papel.</p></section>
<section class="sec" aria-labelledby="d5"><h2 id="d5">As datas de 2027</h2>
<p>Um navio, um chip, um ímã. Os três atravessam a virada do ano.</p>
<p>Em 2027, três prazos pedem atenção. A trégua com a China. A pausa nas regras chinesas sobre terras raras e a trégua comercial com os Estados Unidos venceriam em 10 de janeiro. Em dezembro, os dois lados disseram que vão prorrogar, sem dizer até quando. A nova data é a primeira a acompanhar.</p>
<p>Fevereiro. A Câmara deve votar o marco legal da inteligência artificial.</p>
<p>E ao longo do ano, Washington volta a discutir as regras para chips.</p></section>
<section class="sec" aria-labelledby="d6"><h2 id="d6">Fontes</h2>
<ul class="chg">
<li><b>O estreito:</b> Agência Internacional de Energia, EIA, Seatrade Maritime, Times Brasil e CNBC, InvestNews, CQCS com Poder360, ANP.</li>
<li><b>O chip:</b> Yahoo Finance, Statista, Agência Internacional de Energia, Roll Call, The Defense Post, Lets Data Science com Axios, Global Times, Digg com resumo do POLITICO, Exame com dados da JLL, Agência Câmara.</li>
<li><b>O ímã:</b> Agência Internacional de Energia, S&amp;P Global, China Briefing, Câmara dos Deputados, Logcomex, CGEE com dados do USGS, Brasil Mineral, Planalto, SBT News.</li>
<li><b>Os setores:</b> Banco Central, Suno, A Crítica com o boletim Focus de 14 de dezembro, B3 Bora Investir, InfoMoney, Deloitte e Febraban, Eixos, Folha de Pernambuco, Futuro da Saúde com a Abiquifi, SpaceMoney, TozziniFreire, Agora São Paulo, Setcesp com a Xeneta, Notícias Agrícolas com o MDIC, CNN Brasil com a Argus, BrasilAgro.</li>
<li><b>Datas de 2027:</b> China Briefing, Al Jazeera, Agora São Paulo, Digg com resumo do POLITICO.</li>
</ul>
<p class="src2">Fontes verificadas em 21 de dezembro de 2026.</p></section>
<p class="note">Veja também o <a href="/calendario-economico/">calendário econômico de 2027</a>.</p>
<p class="src2"><i>Informação e análise, não recomendação de investimento.</i></p>""",
}, {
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
<p>Dá para testar o Morning Brief por 7 dias, sem custo, em <a href="/#teste">nowhawk.com</a>. O filme com essa ideia, em menos de três minutos, está no <a href="https://youtu.be/4le7NWBUR2M" rel="noopener">canal do NowHawk no YouTube</a>.</p>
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


def filme_html(f):
    return (f'<figure class="vid"><a href="{f["url"]}" rel="noopener">'
            f'<img src="/assets/{f["img"]}" width="1280" height="720" loading="lazy" alt="{esc(f["alt"])}"></a>'
            f'<figcaption>{esc(f["legenda"])} ({f["duration"]})</figcaption></figure>')


def build_artigo(a, out_dir, icon_tag):
    url = f'{SITE}artigos/{a["slug"]}/'
    filme = a.get('filme') or FILME
    title = a['title'] + ' | NowHawk'
    trail = [('Início', SITE), ('Artigos', SITE + 'artigos/'), (a['title'], url)]
    cites = [{'@type': 'CreativeWork', 'name': n, **({'url': u} if u else {})} for n, u in a['cites']]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', '@id': url + '#article', 'url': url, 'mainEntityOfPage': url, 'headline': a['title'],
         'description': a['desc'], 'inLanguage': 'pt-BR', 'datePublished': a['published'], 'dateModified': a['modified'],
         'author': arquivo.ORG, 'publisher': arquivo.ORG, 'isPartOf': {'@id': SITE + '#website'},
         'image': filme['thumb'], 'isAccessibleForFree': True,
         'about': [{'@type': 'Thing', 'name': t} for t in a['about']], 'keywords': ', '.join(a['about']),
         'citation': cites, **({'sameAs': [a['linkedin']]} if a.get('linkedin') else {}),
         'breadcrumb': {'@id': url + '#crumbs'}},
        setores.crumbs_ld(url, trail)]}
    body = (f'{crumbs(trail)}\n<h1>{esc(a["title"])}</h1>\n'
            f'<p class="by">NowHawk · {data_longa(a["published"])}'
            + (f' · também no <a href="{a["linkedin"]}" rel="noopener">LinkedIn</a>' if a.get('linkedin') else '') + '</p>\n'
            + a['body'].replace('%FILME%', filme_html(filme)))
    h = page(title, a['desc'], url, ld, icon_tag, body, kind='article')
    h = h.replace('<style>', '<style>' + CSS, 1)
    h = h.replace(f'{SITE}assets/og-pt-3.png', filme['thumb']).replace(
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
