# Caça a exoplanetas com dados do TESS

Ferramenta em Python para procurar planetas fora do Sistema Solar nas curvas de luz públicas do satélite **TESS** (NASA). Você passa o número de uma estrela, e ela devolve três gráficos e um veredito: planeta já conhecido, candidato novo ou impostor (estrela variável, binária, ruído do instrumento).

Projeto de **Raphael Budin**, desenvolvido com o [Claude Code](https://claude.com/claude-code).

> **English summary.** A Python pipeline that searches public NASA TESS light curves for transiting exoplanets. It runs a Box Least Squares search, applies automatic false-positive tests (odd/even depth, secondary eclipse, transit shape, period aliases) and cross-matches ExoFOP/NASA Exoplanet Archive. Validated by recovering π Mensae c and TOI-700 b/c. Docs are in Brazilian Portuguese.

![Trânsito de Pi Mensae c empilhado, achado pela ferramenta](exemplos/pi-mensae-c/3_curva_dobrada.png)

*Pi Mensae c reencontrado pela ferramenta: queda de 306 ppm a cada 6,268 dias (valor publicado: 6,2678 d), com SNR 66,8 e raio estimado de 2,2 Terras (publicado: ~2,04).*

## A ferramenta funciona?

Antes de procurar algo novo, testei a ferramenta em estrelas que já têm planetas confirmados:

| Estrela | Planeta | Período publicado | Período achado | SNR |
|---|---|---|---|---|
| Pi Mensae (TIC 261136679) | π Men c | 6,26782 d | 6,26785 d | 66,8 |
| TOI-700 (TIC 150428135) | TOI-700 c | 16,0511 d | 16,05111 d | 22,9 |
| TOI-700 (mesma busca) | TOI-700 b | 9,9773 d | 9,97820 d | 9,2 |

Depois rodei 4 anãs vermelhas sem nenhum candidato conhecido. Nenhuma mostrou planeta. Numa delas, o sinal forte de 1,03 dia era a própria estrela girando com manchas, e a ferramenta classificou isso sozinha como "variação da estrela, não trânsito". Detalhes em [docs/RESULTADOS-2026-11-26.md](docs/RESULTADOS-2026-11-26.md).

**Até agora não há descoberta.** O que existe é uma ferramenta validada e uma lista de alvos.

## Como rodar

Precisa de Python 3.11+ e de uns 200 MB livres por estrela (o download fica em `dados/`).

```bash
git clone https://github.com/RaphaelBudin/caca-exoplanetas-tess.git
cd caca-exoplanetas-tess
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -I buscar.py 261136679          # Pi Mensae: teste com planeta conhecido
```

Várias estrelas, uma de cada vez:

```bash
./rodar_lote.sh 219196871 235048515 287488930
```

Cada estrela leva de 1 a 5 minutos e gera `resultados/TIC<número>/` com:

- `1_curva_de_luz.png`: o brilho ao longo do tempo;
- `2_periodograma.png`: qual período encaixa melhor;
- `3_curva_dobrada.png`: todas as passagens empilhadas, com o teste ímpar × par e a meia órbita;
- `resumo.txt` e `resumo.json`.

Também acrescenta uma linha por sinal em `resultados/registro.csv`.

Opções principais: `--max-setores 8` (mais dados, planetas menores), `--sinais 3` (procura mais de um planeta), `--autor QLP` (outra fonte de dados) e `--pmin`/`--pmax` (faixa de período em dias).

## O que a ferramenta faz

1. Consulta o **ExoFOP** e o **NASA Exoplanet Archive**: a estrela já tem TOI, CTOI ou planeta confirmado?
2. Baixa um bloco contíguo de setores **SPOC** (2 min). Na falta deles, usa **QLP**. Se o MAST cair, tenta de novo e depois usa o cache.
3. Normaliza a curva, tira a variação lenta (flatten) e remove picos para cima.
4. Roda o **BLS** (Box Least Squares) e mede SNR, SDE e o número de trânsitos com dados.
5. Testa falsos positivos:
   - profundidade ímpar × par;
   - queda na fase 0,5;
   - formato "sem fundo reto" (variação da estrela);
   - ecos de 2× e ½ do período;
   - raio grande demais para ser planeta;
   - contaminação de estrelas vizinhas.
6. Esconde o sinal achado e procura o próximo.

O guia completo, escrito para quem não é astrônomo, está em [docs/COMO-FUNCIONA.md](docs/COMO-FUNCIONA.md). Ele explica como ler cada gráfico, quais impostores imitam um planeta e o que se pode dizer com honestidade em cada caso.

## Próximos passos

O plano completo para retomar está em [docs/ROTEIRO.md](docs/ROTEIRO.md). São três frentes: estrelas variáveis no catálogo VSX, candidato a planeta no ExoFOP e NASA Exoplanet Watch. Depois delas, um artigo sobre a ferramenta no JOSS.


- **Cadastros que só uma pessoa pode fazer**, com o passo a passo: [CADASTROS.md](CADASTROS.md).
- Rodar o resto da lista de anãs vermelhas sem nada conhecido, com mais setores.
- Levar qualquer sinal que passe em todos os testes ao fórum do Planet Hunters TESS. Só depois disso, enviar como CTOI ao ExoFOP.

## Como falar dos resultados

| Situação | Frase honesta |
|---|---|
| Bateu com planeta ou TOI conhecido | "reproduzi a detecção de X com dados públicos" |
| Sinal novo que passou nos testes | "encontrei um sinal de trânsito candidato em TIC X" |
| Aceito como CTOI ou virou TOI | "submeti um candidato que virou TOI-X" |
| Confirmado por astrônomos | só aí se fala em "planeta" |

## Créditos e dados

Este trabalho usa dados da missão TESS, obtidos no MAST (Mikulski Archive for Space Telescopes), além do ExoFOP e do NASA Exoplanet Archive. A busca usa o [Lightkurve](https://docs.lightkurve.org/) e o [Astropy](https://www.astropy.org/). Quem publicar algo com estes dados deve citar a missão TESS e essas ferramentas, conforme as regras de cada uma.

Licença: [MIT](LICENSE).
