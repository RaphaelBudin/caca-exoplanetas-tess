# Roteiro: as três frentes de astronomia

Este é o plano para retomar depois. Nada daqui foi implementado ainda. Cada frente tem uma issue no GitHub para acompanhar.

Todas seguem a mesma regra: a IA faz o trabalho pesado, e uma pessoa confere, assina e responde por cada envio. Onde houver campo de métodos ou de uso de IA, declare: "pipeline escrito e executado com Claude Code sob direção e revisão de Raphael Budin".

As três se somam numa história só: ferramenta própria, candidatos enviados, dados usados por outros cientistas.

---

## Frente A: estrelas variáveis novas no AAVSO VSX

**Por que primeiro:** é o crédito permanente mais rápido. O VSX é o índice internacional de estrelas variáveis, e o registro de cada estrela guarda o nome de quem a descobriu. A própria AAVSO avisa que o crédito é modesto, mas ele fica no catálogo e é verificável.

**O que existe para reaproveitar:** `buscar.py` já baixa curvas TESS e acha períodos. Na primeira busca, a TIC 150359500 mostrou uma variação de 1,033 d. É o tipo de estrela que o VSX cataloga, e pode ser o primeiro caso, se ainda não estiver lá.

**Trabalho da IA:**
1. Modo `--variavel` no `buscar.py`: periodograma Lomb-Scargle além do BLS, amplitude, formato da curva e uma classificação provisória (EA/EB/EW, RR Lyr, delta Scuti, BY Dra/rotação).
2. Cruzamento automático com o VSX, o VizieR (GCVS, ASAS-SN, ZTF, Gaia DR3 variáveis) e o SIMBAD. Só segue o que não estiver em nenhum.
3. Ficha pronta para o formulário "New Star" do VSX: coordenadas, identificadores, período, época, amplitude, tipo e gráfico de fase.
4. Lote de alvos: anãs vermelhas e estrelas brilhantes com muitos setores TESS e contaminação baixa.

**Passos humanos:**
1. Criar conta no VSX: <https://vsx.aavso.org>.
2. Ler as regras atuais de envio, incluindo o limite diário (em 2017 era 1 envio por dia): <https://www.aavso.org/index.php/node/83028>.
3. Revisar cada ficha e enviar pelo formulário.

**Pronto quando:** a primeira estrela aparece no VSX com "Raphael Budin" como descobridor.

Guia da AAVSO para quem descobre uma variável: <https://aavso.org/node/74808>.

---

## Frente B: candidato a planeta (CTOI) no ExoFOP

**Por que importa:** pela política de publicação do grupo de acompanhamento do TESS (TFOP), quem identificou primeiro um CTOI deve ser convidado como autor do primeiro artigo sobre ele, salvo se o objeto já era TOI. É o crédito de maior peso das três frentes. O difícil é achar um sinal que ainda não esteja na lista.

**O que existe:** `buscar.py`, validado com π Men c e TOI-700 b/c, e uma lista de 18 anãs vermelhas sem nada conhecido. Quatro já foram vistas, sem candidato.

**Trabalho da IA:**
1. Rodar o resto da lista com `--max-setores 8`, e ampliar a lista com o mesmo filtro.
2. Para mais sensibilidade a planetas pequenos, trocar ou complementar o BLS pelo TLS (Transit Least Squares).
3. Acrescentar o teste de centroide (o sinal vem mesmo da estrela-alvo?), usando os pixels (TPF).
4. Para cada sinal que passe em tudo, montar um relatório de vetting de uma página e os parâmetros que o ExoFOP pede: t0 em BTJD, período, profundidade, duração e raio.

**Passos humanos:** estão em [CADASTROS.md](../CADASTROS.md).
1. Postar o sinal no Talk do Planet Hunters TESS e esperar a opinião de alguém experiente.
2. Pedir a conta no ExoFOP.
3. Enviar o CTOI.

Não use script no Planet Hunters TESS. Lá a classificação é humana de propósito.

**Pronto quando:** o primeiro CTOI aparece em <https://exofop.ipac.caltech.edu/tess/view_ctoi.php> com o seu nome.

---

## Frente C: NASA Exoplanet Watch

**Por que importa:** o horário previsto dos trânsitos de planetas conhecidos se perde com os anos. O Exoplanet Watch junta curvas de luz de voluntários para manter esse horário em dia, e assim os telescópios grandes (como o James Webb) não perdem observação. Não precisa de telescópio próprio: dá para analisar imagens que o projeto já tem. Quem entrega uma curva de luz usada num artigo entra como coautor.

**Trabalho da IA:**
1. Instalar o EXOTIC (o software oficial do projeto, em Python) e rodar local, sem depender do Colab.
2. Pedir os conjuntos de dados disponíveis e processar um trânsito de ponta a ponta. Depois, processar em lote.
3. Conferir a qualidade de cada curva (estrelas de comparação, ajuste, resíduos) antes de passar para revisão humana.

**Passos humanos:**
1. Cadastro na AAVSO para ter o código de observador. O mesmo cadastro serve para a Frente A, e não precisa ser americano.
2. Revisar e enviar cada curva à AAVSO.
3. Antes de enviar dezenas de curvas, perguntar no Slack do projeto se envio em lote é bem-vindo.

**Pronto quando:** a primeira curva aparece nos resultados públicos do Exoplanet Watch.

Links:
- Como contribuir: <https://science.nasa.gov/citizen-science/exoplanet-watch/how-to-contribute/>
- Como analisar os dados: <https://science.nasa.gov/citizen-science/exoplanet-watch/how-to-contribute/how-to-analyze-your-data/>
- Publicações e regra de coautoria: <https://science.nasa.gov/citizen-science/exoplanet-watch/publications/>

---

## Depois das três: artigo da ferramenta no JOSS

Com um CTOI ou estrelas no VSX feitos com esta ferramenta, ela passa a ter uso científico demonstrado. Aí vale submeter um artigo curto ao *Journal of Open Source Software*: revisado por pares, com DOI e com o seu nome como autor. O JOSS aceita IA com declaração e revisão humana obrigatórias: <https://joss.readthedocs.io/en/latest/policies.html>.

Antes disso, um release do GitHub arquivado no Zenodo já dá um DOI citável. Veja [CADASTROS.md](../CADASTROS.md).

## Ordem sugerida

| Ordem | Frente | Seu tempo | Primeiro crédito |
|---|---|---|---|
| 1 | A: VSX | cadastro, mais uns 10 min por estrela | 2 a 8 semanas |
| 2 | C: Exoplanet Watch | cadastro na AAVSO (o mesmo da A), mais a revisão | 1 a 4 semanas |
| 3 | B: CTOI | Talk, conta no ExoFOP, envio | 1 a 6 meses para o CTOI |
| 4 | JOSS | submissão e respostas aos revisores | 2 a 6 meses |
