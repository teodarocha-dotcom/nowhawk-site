"""Reforma tributaria em 2027, setor por setor. Texto fixo, com a data da ultima atualizacao; cada fato tem fonte."""
import json
from datetime import date

import arquivo
import divulgacoes as dv
import setores
from pages import SITE, esc

URL = SITE + 'reforma-tributaria-2027/'
ATUALIZADO = '2026-12-22'
LC = 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm'
L15588 = 'https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15588.htm'
AB1 = 'https://agenciabrasil.ebc.com.br/economia/noticia/2026-12/toffoli-homologa-acordo-que-adia-reforma-tributaria-em-dois-meses'
AB2 = 'https://agenciabrasil.ebc.com.br/justica/noticia/2026-12/dino-pede-destaque-e-stf-levara-reforma-tributaria-ao-plenario-fisico'
CONJUR = 'https://conjur.com.br/2026-dez-22/dino-pede-destaque-e-interrompe-julgamento-sobre-adiamento-da-reforma-tributaria/'
SENADO = 'https://www12.senado.leg.br/noticias/materias/2026/12/09/senado-fixa-em-10-5-a-aliquota-de-referencia-da-cbs-novo-tributo-para-2027'
CGIBS = 'https://cgibs.gov.br/mni'
FUEL = 'https://atlaspublico.com.br/regulacao/dou/portaria-mf-n-3-543-de-30-de-novembro-de-2026-955228'
MIG = 'https://www.migalhas.com.br/quentes/470690/lei-que-taxa-big-techs-e-aumenta-tributacao-de-bancos-e-sancionada'
SIMPLES = 'https://agenciagov.ebc.com.br/noticias/202609/empresas-do-simples-nacional-ja-podem-optar-pelo-recolhimento-de-ibs-e-cbs-fora-do-regime-unificado'
MEI = 'https://www.contabeis.com.br/noticias/81660/simples-nacional-e-mei-em-2027-o-que-muda-com-a-reforma-tributaria/'
SPLIT = 'https://diariodocomercio.com.br/legislacao/split-payment-reforma-tributaria/'


def a(t, u):
    return f'<a href="{u}"{"" if u.startswith("/") else " target=_blank rel=noopener"}>{t}</a>'


lei = lambda t: a(t, LC)

# (slug, nome, frases)
SETORES = [
    ('varejo', 'Varejo e consumo', [
        f'A cesta básica nacional tem alíquota zero ({lei("art. 125")}). Frutas, hortaliças e ovos também ({lei("art. 148")}).',
        f'Outros alimentos e itens de higiene e limpeza listados na lei têm redução de 60% ({lei("arts. 135 e 136")}).',
        f'Bebidas entram no Imposto Seletivo: 4,2% na cerveja e 2,6% nas açucaradas ({a("Lei 15.588", L15588)}).',
        f'Quem estava no regime cumulativo de PIS e Cofins pode ter crédito de 9,25% sobre o estoque. O prazo vai até o fim de junho ({lei("art. 381")}). A lei cita o estoque de 1º de janeiro. Confirme com o contador se a data muda com o adiamento.']),
    ('financas', 'Serviços financeiros', [
        f'Crédito, câmbio, investimentos e meios de pagamento têm regra própria. As alíquotas de CBS e IBS somam 10,85% em 2027 e 2028 ({lei("art. 233")}).',
        f'O IOF sobre seguros é cobrado até 28 de fevereiro ({a("Comitê Gestor do IBS", CGIBS)}).',
        f'Outra lei, fora da reforma, sobe a CSLL dos bancos de 20% para 25% a partir de 1º de abril ({a("Migalhas", MIG)}).']),
    ('tecnologia', 'Tecnologia e telecom', [
        'A lei não traz redução geral para software e serviços digitais. Vale a alíquota-padrão.',
        f'Serviços de segurança da informação e cibernética listados na lei têm redução de 60%, se a empresa tiver sócio brasileiro com pelo menos 20% do capital ({lei("art. 142")}).',
        f'Plataformas podem responder pelo imposto quando o vendedor não emite nota ({lei("art. 22")}).',
        f'Fora da reforma, as grandes plataformas passam a pagar a Cide-Digital, de 5%, a partir de 1º de abril ({a("Lei 15.588", L15588)}).']),
    ('energia', 'Energia e clima', [
        f'Combustível paga valor fixo, cobrado uma única vez na cadeia ({lei("arts. 172 e 173")}). A partir de 1º de março, a CBS é de R$ 0,8404 por litro de gasolina, R$ 0,3771 no diesel e R$ 0,2097 no etanol hidratado ({a("Portaria MF 3.543", FUEL)}).',
        f'Bens minerais extraídos, como minério de ferro e petróleo, ficam com Imposto Seletivo zero em 2027 ({a("Lei 15.588, art. 22", L15588)}).',
        f'A lei prevê devolver a famílias de baixa renda 100% da CBS paga na conta de luz e no botijão de gás ({lei("arts. 112 e 118")}).']),
    ('saude', 'Saúde e farma', [
        f'Serviços de saúde, dispositivos médicos e medicamentos registrados na Anvisa têm redução de 60% ({lei("arts. 130, 131 e 133")}).',
        f'Uma lista de medicamentos tem alíquota zero ({lei("art. 146")}).',
        f'Planos de saúde têm redução de 60%. A empresa que contrata só toma crédito quando o plano vem de acordo ou convenção coletiva ({lei("arts. 57, 237 e 238")}).']),
    ('midia', 'Mídia e publicidade', [
        f'Livros, jornais, revistas e rádio e TV abertos são imunes ({lei("art. 9º")}).',
        f'Produções nacionais têm redução de 60% nos itens listados: programas jornalísticos, filmes, séries, shows e feiras de negócios ({lei("art. 139")}).',
        f'A comunicação institucional contratada pelo poder público também tem redução de 60% ({lei("art. 140")}).']),
    ('industria', 'Indústria e logística', [
        f'O IPI vai a zero, menos para produtos ligados à Zona Franca de Manaus ({a("Senado", SENADO)}).',
        f'A compra de máquinas e equipamentos dá crédito integral e imediato ({lei("art. 108")}). Exportação é imune e mantém o crédito ({lei("art. 79")}).',
        f'Carros pagam Imposto Seletivo. A alíquota parte de 6,3% nos automóveis e de 3,9% nos comerciais leves e muda conforme o modelo ({a("Lei 15.588, anexos I e V", L15588)}).',
        f'Ônibus urbano e metrô ficam isentos ({lei("art. 157")}).']),
    ('agro', 'Agronegócio', [
        f'Produtos in natura e os insumos listados na lei têm redução de 60% ({lei("arts. 137 e 138")}).',
        f'Produtor rural com receita anual abaixo de R$ 3,6 milhões não é contribuinte de CBS e IBS ({lei("art. 164")}).',
        f'Quem compra desse produtor pode ter crédito presumido ({lei("art. 168")}).']),
    ('publico', 'Setor público', [
        f'A CBS sobre as compras públicas tem redutor de 39,7% em 2027. Há exceções, como a compra presencial sem licitação ({a("Senado", SENADO)}).',
        f'Medicamentos registrados na Anvisa comprados por órgãos públicos têm alíquota zero ({lei("art. 146")}).']),
]

FAQ = [
    ('A reforma tributária de 2027 foi adiada?',
     'Sim. O início da cobrança passou de 1º de janeiro para 1º de março de 2027, por decisão do STF de 21 de dezembro de 2026. '
     'O adiamento está valendo, mas o plenário do tribunal ainda vai julgar o caso.'),
    ('O que muda em janeiro de 2027?',
     'A cobrança não muda. Em janeiro e fevereiro continuam PIS, Cofins, IPI, IOF sobre seguros, ICMS e ISS, pelas regras de 2026. '
     'A CBS e o IBS seguem em teste.'),
    ('Qual é a alíquota da CBS em 2027?',
     'A alíquota-padrão é de 10,4%. O Senado fixou 10,5% como referência, e a lei desconta 0,1 ponto por causa do IBS. '
     'O Senado estima média de 7,1% no consumo das famílias, já com as reduções.'),
    ('O que muda para o MEI?',
     'O MEI continua com valor fixo por mês e não precisa escolher regime. Pela Resolução CGSN 190/2026, passa a emitir nota '
     'também nas vendas a pessoas físicas a partir de 1º de janeiro.'),
    ('E para o Simples Nacional?',
     'A empresa continua no Simples. Pode pagar CBS e IBS dentro da guia única ou por fora, no regime regular. '
     'Quem quiser mudar para o segundo semestre faz a escolha em março de 2027.'),
    ('O Pix vai ser taxado?',
     'Não. O split payment separa, na hora do pagamento, o imposto que já existe na venda. Em 2027 ele será opcional e só entre empresas, '
     'a partir do segundo semestre, segundo a Receita Federal.'),
]

FONTES = [
    ('Lei Complementar 214/2025, com as mudanças da LC 227/2026', LC, 'Planalto'),
    ('Lei 15.588, de 15 de dezembro de 2026', L15588, 'Planalto'),
    ('Senado fixa em 10,5% a alíquota de referência da CBS para 2027', SENADO, 'Senado, 09/12/2026'),
    ('Toffoli homologa acordo que adia reforma tributária em dois meses', AB1, 'Agência Brasil, 21/12/2026'),
    ('Dino pede destaque, e STF levará reforma tributária ao plenário físico', AB2, 'Agência Brasil, 21/12/2026'),
    ('Dino pede destaque e interrompe julgamento', CONJUR, 'Conjur, 22/12/2026'),
    ('Nota sobre o acordo de adiamento', CGIBS, 'Comitê Gestor do IBS, 19/12/2026'),
    ('Portaria MF 3.543: CBS dos combustíveis', FUEL, 'Diário Oficial, 30/11/2026'),
    ('Lei que cria a Cide-Digital e muda a CSLL dos bancos', MIG, 'Migalhas'),
    ('Simples Nacional: IBS e CBS fora do regime unificado', SIMPLES, 'Agência Gov'),
    ('Simples Nacional e MEI em 2027', MEI, 'Portal Contábeis'),
    ('Split payment começa de forma facultativa em 2027', SPLIT, 'Diário do Comércio'),
]

CSS = '.st{padding:26px 0 0}.st h3{font:400 clamp(25px,3.2vw,31px)/1.12 var(--serif);margin:0}.st h3 a{color:var(--co);text-decoration:none}.st h3 a:hover{text-decoration:underline}.st ul{margin-top:12px}'


def build(out_dir, icon_tag, today):
    d = date.fromisoformat(ATUALIZADO)
    title = 'Reforma tributária em 2027: o que muda em cada setor | NowHawk'
    desc = ('A cobrança foi adiada para 1º de março de 2027. Veja o que vale até lá, a alíquota da CBS e o que muda em 9 setores, '
            'com a fonte de cada linha.')
    trail = [('Início', SITE), ('Reforma tributária em 2027', URL)]
    ld = dv.article_ld(URL, 'Reforma tributária em 2027: o que muda em cada setor', desc, ATUALIZADO, ATUALIZADO, trail,
                       [u for _, u, _ in FONTES], ['Reforma tributária', 'CBS', 'IBS', 'Imposto Seletivo', 'Simples Nacional'])
    ld['@graph'].append({'@type': 'FAQPage', '@id': URL + '#faq', 'inLanguage': 'pt-BR', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': t}} for q, t in FAQ]})
    li = lambda xs: '<ul class="chg">' + ''.join(f'<li>{x}</li>' for x in xs) + '</ul>'
    cal = [
        ('Até 28 de fevereiro', f'Valem as regras de 2026: PIS, Cofins, IPI, IOF sobre seguros, ICMS e ISS. CBS e IBS seguem em teste ({a("Agência Brasil", AB1)}).'),
        ('1º de fevereiro', f'O STF volta a ter sessões presenciais. O julgamento do adiamento ainda não tem data ({a("Conjur", CONJUR)}).'),
        ('1º de março', 'Começa a cobrança da CBS, do IBS e do Imposto Seletivo.'),
        ('Março', f'O Simples Nacional abre a escolha de pagar CBS e IBS por fora no segundo semestre ({a("Agência Gov", SIMPLES)}).'),
        ('Até 31 de maio', f'O governo envia ao Congresso as alíquotas do Imposto Seletivo de 2028 ({a("Lei 15.588, art. 31", L15588)}).'),
        ('2º semestre', f'Começa o split payment, opcional e só entre empresas ({a("Diário do Comércio", SPLIT)}).'),
        ('2029 a 2033', 'ICMS e ISS saem aos poucos e o IBS entra no lugar. O sistema novo fica completo em 2033.'),
    ]
    html = f'''{dv.crumbs(trail)}
<h1>Reforma tributária em 2027: o que muda em cada setor.</h1>
<p class="lead">A cobrança dos novos tributos foi adiada de 1º de janeiro para 1º de março de 2027. Até 28 de fevereiro, PIS, Cofins, IPI, ICMS e ISS seguem como em 2026.</p>
<p class="note">Atualizado em {dv.dmy(d)}.</p>
<div class="big3"><div><b>01/03</b><span>começa a cobrança</span></div><div><b>10,4%</b><span>alíquota-padrão da CBS em 2027</span></div><div><b>0,1%</b><span>alíquota do IBS em 2027</span></div></div>
<section class="sec" aria-labelledby="r1"><h2 id="r1">Foi adiada?</h2>
<p>Sim, por dois meses. Em 21 de dezembro, o ministro Dias Toffoli, do STF, homologou um acordo entre o governo federal, o Comitê Gestor do IBS e as confederações empresariais ({a("Agência Brasil", AB1)}).</p>
<p>Na mesma noite, o ministro Flávio Dino levou o caso ao plenário presencial. O adiamento segue valendo até o julgamento ({a("Agência Brasil", AB2)}). O calendário ainda pode mudar.</p></section>
<section class="sec" aria-labelledby="r2"><h2 id="r2">O que muda em 1º de março</h2>
{li([f'<b>CBS, o novo tributo federal:</b> entra no lugar do PIS e da Cofins, com alíquota-padrão de 10,4% ({a("Senado", SENADO)}).',
     f'<b>IBS, o novo tributo de estados e municípios:</b> começa com 0,1%. ICMS e ISS continuam ({lei("art. 344")}).',
     f'<b>IPI:</b> vai a zero, menos para produtos ligados à Zona Franca de Manaus ({a("Senado", SENADO)}).',
     f'<b>Imposto Seletivo:</b> incide sobre carros, barcos a motor, aeronaves, cigarros, bebidas alcoólicas, bebidas açucaradas e apostas ({lei("art. 409")}).'])}
<p class="src2">Onde o texto diz redução de 60%, a CBS cai de 10,4% para 4,16%. Conta do NowHawk sobre a alíquota-padrão.</p></section>
<section class="sec" aria-labelledby="r3"><h2 id="r3">Setor por setor</h2>
{''.join(f'<div class="st"><h3><a href="/setores/{s}/">{esc(n)}</a></h3>{li(x)}</div>' for s, n, x in SETORES)}
<div class="st"><h3>Profissões regulamentadas</h3>{li([f'Advogados, contadores, engenheiros, arquitetos, administradores, economistas e outras 12 profissões têm redução de 30%, com condições ({lei("art. 127")}).'])}</div></section>
<section class="sec" aria-labelledby="r4"><h2 id="r4">Datas para pôr na agenda</h2>
<ul class="cal">{''.join(f'<li><b>{esc(q)}</b><ul><li>{t}</li></ul></li>' for q, t in cal)}</ul></section>
<section class="sec qa" aria-labelledby="qa-t"><h2 id="qa-t">Perguntas</h2>
{''.join(f'<details><summary>{esc(q)}</summary><p>{esc(t)}</p></details>' for q, t in FAQ)}</section>
<section class="sec" aria-labelledby="r5"><h2 id="r5">Fontes</h2>
<ul class="chg">{''.join(f'<li>{a(esc(n), u)} <small>({esc(f)})</small></li>' for n, u, f in FONTES)}</ul></section>
<p class="note">Veja também o <a href="/calendario-economico/">calendário econômico de 2027</a>.</p>
<p class="src2">Informação geral, não orientação tributária. Confirme o seu caso com um contador. Informação e análise, não recomendação de investimento.</p>
'''
    for k in ('R$ ', 'art. ', 'arts. '):  # keep number and unit on the same line
        html = html.replace(k, k[:-1] + '&nbsp;')
    h = dv.page(title, desc, URL, ld, icon_tag, html, kind='article').replace('<style>', '<style>' + CSS, 1)
    setores.write(out_dir, 'reforma-tributaria-2027', h)
    return URL
