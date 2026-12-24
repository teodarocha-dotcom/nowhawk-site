# NowHawk

**[nowhawk.com](https://nowhawk.com)**: inteligência global para quem decide no Brasil. Saiba antes da reunião.

A cada 15 minutos, o NowHawk lê fontes públicas do Brasil e do mundo e mostra o que importa, com a fonte de cada linha.
Tudo o que está no site é feito por este repositório, de forma aberta.

## O que você encontra no site

- [Radar ao vivo](https://nowhawk.com/#radar): manchetes do Brasil e do mundo, Selic, dólar, IPCA e probabilidades de mercado, a cada 15 minutos.
- [Resumo da conjuntura](https://nowhawk.com/conjuntura/): a cada hora, das 6h às 22h (Brasília), os três fatos que mais importam para as empresas no Brasil, com o motivo, o que acompanhar e a fonte. Uma página por dia, também [em inglês](https://nowhawk.com/en/big-picture/).
- [Selic, dólar e IPCA hoje](https://nowhawk.com/indicadores/) e [o que o mercado espera (Boletim Focus)](https://nowhawk.com/expectativas/), com a fonte oficial de cada número.
- [Morning Brief](https://nowhawk.com/exemplo/): grátis, todo dia útil antes das 7h, os 3 sinais que mais importam para um setor. [Um brief para cada setor](https://nowhawk.com/setores/): varejo, finanças, tecnologia, energia, saúde, mídia, indústria e logística, agronegócio e setor público. Cada edição fica pública no dia seguinte ao envio.
- [NowHawk Empresas](https://nowhawk.com/#teams): para diretoria, comercial e compras, até 5 pessoas. O Morning Brief, o que mexe com o setor e ainda não saiu na imprensa, avisos sobre até 10 nomes escolhidos pela empresa e um resumo do mês em 1 página. R$ 490 por mês, com 30 dias de teste. Começa com indústria e logística.

## Dados abertos

| Arquivo | O que tem | Atualização |
| --- | --- | --- |
| [`data/radar.json`](https://nowhawk.com/data/radar.json) | Manchetes do Brasil (Agência Brasil) e do mundo (BBC, Al Jazeera, DW, France 24, The Guardian, NPR, ONU, CNBC, NYT), Selic e dólar (Banco Central do Brasil), IPCA (IBGE), Boletim Focus e probabilidades de mercado (Kalshi). Cada item com fonte, link e hora em UTC. | 15 minutos |
| [`data/conjuntura/`](data/conjuntura/) | Todos os resumos da conjuntura de cada dia, em português e inglês, com a fonte de cada fato. | 1 hora |
| [`data/briefs/`](data/briefs/) | O texto público de cada edição do Morning Brief: sinais, peso, motivo e fonte. Nenhum dado de leitor. | Dias úteis |
| [`llms-full.txt`](https://nowhawk.com/llms-full.txt) | Os números, o último resumo e a última edição pública de cada setor, em texto simples para assistentes de IA. | 15 minutos |

Os textos de análise são escritos por IA só com o que as fontes publicaram. É informação, não recomendação de investimento.
Para citar: "NowHawk (nowhawk.com)", com o link da página.

## Como funciona

- `engine/collect.py` lê as fontes abertas e grava `data/radar.json`.
- `engine/conjuntura.py` escreve o resumo da hora; `engine/brief.py` escreve e envia o Morning Brief.
- `engine/render.py` monta as páginas, o `sitemap.xml` e o `llms-full.txt`; `engine/indexnow.py` avisa os buscadores.
- `.github/workflows/radar.yml` roda tudo a cada 15 minutos e publica no GitHub Pages.

## In English

NowHawk is global intelligence for decision makers in Brazil. Every 15 minutes it reads public sources from Brazil and the world and shows what matters, with the source behind every line. The hourly [big picture of Brazil](https://nowhawk.com/en/big-picture/), the live [radar](https://nowhawk.com/en/) and the open data above are free. Site and engine by NeuroplianceLAB.
