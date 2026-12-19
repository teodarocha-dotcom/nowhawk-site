# NowHawk

Site do nowhawk.com e o motor do radar ao vivo.

- `index.html` e `en/index.html`: o site, em português e inglês.
- `engine/collect.py`: lê fontes abertas (Agência Brasil, GDELT Project, Banco Central do Brasil e Polymarket) e grava `data/radar.json`.
- `.github/workflows/radar.yml`: roda o motor a cada 15 minutos e publica o site no GitHub Pages.
