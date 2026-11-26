# Caça a exoplanetas com dados do TESS

Kit para procurar planetas fora do Sistema Solar em dados públicos da NASA, sem
precisar saber astronomia. Montado em 26/11/2026.

## A ideia em 1 minuto

- O **TESS** é um telescópio espacial da NASA que fotografa o céu e mede o
  **brilho** de milhões de estrelas a cada poucos minutos, durante semanas.
- Quando um planeta passa **na frente** da estrela (visto daqui), ele tapa um
  pedacinho dela e o brilho cai um pouco, por algumas horas. Isso é um
  **trânsito**. Depois o brilho volta ao normal.
- Se a queda se repete **sempre no mesmo intervalo** (o **período**, que é o
  "ano" do planeta), há um bom motivo para suspeitar de um planeta.
- O tamanho da queda (a **profundidade**) diz o tamanho do planeta comparado à
  estrela. Exemplo: uma Terra na frente do Sol derruba o brilho em ~0,008 %
  (84 ppm, "partes por milhão"); um Júpiter, em ~1 %.
- Cada estrela tem um número de catálogo, o **TIC ID** (TESS Input Catalog).
  É ele que você passa para o script.

## Como rodar

```bash
cd caca-exoplanetas-tess
.venv/bin/python -I buscar.py 261136679          # Pi Mensae (teste, planeta conhecido)
.venv/bin/python -I buscar.py 150428135 --sinais 3
```

Opções úteis:

| opção | para quê |
|---|---|
| `--max-setores 4` | quantos "setores" baixar. Um setor = ~27 dias de observação. Mais setores pegam planetas de período maior, mas pesam mais. |
| `--sinais 2` | quantos sinais procurar em sequência (acha um, esconde, procura o próximo). |
| `--autor SPOC` ou `QLP` | de qual "esteira" da NASA vêm os dados. SPOC: medidas a cada 2 min, só para estrelas escolhidas. QLP: a cada 10 a 30 min, para muito mais estrelas. O padrão tenta SPOC e cai para QLP. |
| `--pmin` / `--pmax` | período mínimo e máximo procurado, em dias. |

Cada estrela leva de 1 a 5 minutos (a maior parte é download). O que ele faz:

1. Pergunta ao **ExoFOP** e ao **NASA Exoplanet Archive** se a estrela já tem
   TOI, CTOI ou planeta confirmado (veja o glossário abaixo).
2. Baixa poucos setores da curva de luz (para não pesar a máquina) em `dados/`.
3. Limpa a curva: tira a variação lenta da estrela ("achatar") e tira picos
   para cima (explosões na estrela, raios cósmicos).
4. Roda o **BLS** (Box Least Squares): testa dezenas de milhares de períodos e
   vê qual deles faz as quedas se encaixarem melhor.
5. Esconde o sinal achado e procura de novo (para achar um 2º planeta).
6. Salva tudo em `resultados/TIC<número>/` e anota uma linha por sinal em
   `resultados/registro.csv`.

## Como ler os 3 gráficos

**1_curva_de_luz.png**: o brilho da estrela ao longo do tempo. Em cima, cru;
embaixo, achatado. As linhas verticais coloridas marcam onde o script acha
que houve trânsito. Bom sinal: as quedas aparecem embaixo de cada linha.
Lacunas no meio são normais (o satélite manda dados para a Terra a cada
órbita dele).

**2_periodograma.png**: para cada período testado (eixo horizontal), quão
bem as quedas se encaixam (eixo vertical). Um planeta real faz um **pico
estreito e alto**, bem acima do "capim" em volta. Picos menores em 2x, 1/2x
do período principal são ecos normais do mesmo sinal. Linhas azuis
tracejadas = planetas/TOIs já conhecidos nessa estrela.

**3_curva_dobrada.png**: o gráfico mais importante. Pega todas as passagens
e empilha uma em cima da outra, alinhadas pelo período. Três quadros por
sinal:
- **Esquerda**: o trânsito empilhado. Planeta parece um "U" ou uma
  "banheira" de fundo chato, com laterais curtas. Pontos coloridos = média.
- **Meio, ímpar x par**: as passagens 1, 3, 5... (vermelho) contra 2, 4,
  6... (azul). Num planeta, as duas são iguais. Se uma for bem mais funda
  que a outra, provavelmente são **duas estrelas** se eclipsando (veja
  abaixo).
- **Direita, meia órbita depois**: se houver uma segunda queda exatamente
  no meio do caminho, provavelmente é uma estrela companheira passando
  atrás. Planeta pequeno não deixa queda visível ali.

## Os números que o script imprime

- **período**: de quantos em quantos dias a queda se repete.
- **profundidade (ppm)**: quanto o brilho cai. 1000 ppm = 0,1 %.
- **duração (h)**: quantas horas a queda dura.
- **SNR**: quantas vezes o sinal é maior que o ruído. O script mede o ruído
  em blocos do tamanho do trânsito, o que já leva em conta oscilações lentas.
  **Abaixo de ~7, trate como ruído.**
- **SDE**: quão acima do "capim" está o pico do periodograma. **Abaixo de
  ~9, desconfie.**
- **trânsitos com dados**: quantas quedas reais entraram na conta. Com 1,
  não há período confirmado. Com 2, é frágil. 3 ou mais é o mínimo
  razoável.
- **raio (R_Terra)**: tamanho estimado do objeto, usando o raio da estrela
  do catálogo. Acima de ~20 vezes a Terra já é tamanho de estrela, não de
  planeta.
- **status**: `REDESCOBERTA de TOI ...` (o sinal bate com algo já conhecido),
  `CANDIDATO NOVO` (não bate com nada listado), `SINAL NÃO LISTADO numa
  estrela que já tem TOI`, `VARIAÇÃO DA ESTRELA, não trânsito` (a curva
  sobe e desce como onda, sem fundo reto) ou `nada significativo`.
- **linhas com `!`**: alertas automáticos de falso positivo.

## Falsos positivos: o que imita um planeta

A maioria dos sinais **não** é planeta. Os impostores mais comuns:

1. **Binária eclipsante**: duas estrelas girando uma em volta da outra. Uma
   tapa a outra e o brilho cai, igual a um trânsito. Pistas: queda muito
   funda (vários %), formato em "V" em vez de "U", profundidade ímpar
   diferente da par, queda também na fase 0,5, raio estimado enorme.
2. **Contaminação (binária de fundo)**: cada pixel do TESS tem ~21 segundos
   de arco de lado, então cabem várias estrelas nele. Uma binária
   eclipsante **vizinha**, mais fraca, pode diluir no pixel e parecer um
   trânsito raso na **sua** estrela. O script mostra a "contaminação TIC"
   (quanto da luz no pixel vem de vizinhas); acima de 0,2 já merece
   cuidado. Só observação de telescópio no chão resolve de vez.
3. **Ruído do instrumento**: o satélite dá pequenos trancos (acionamento
   das rodas de reação), e a borda das lacunas de dados costuma ter
   degraus. Pista: as "quedas" caem sempre perto de uma lacuna, ou só em
   um setor.
4. **Atividade da estrela**: anãs vermelhas têm manchas e explosões. As
   manchas fazem o brilho ondular; se o achatamento falhar, sobra
   "queda" falsa. Pista: no gráfico dobrado a curva parece uma onda
   (sobe e desce o tempo todo), em vez de uma linha reta com um buraco.
   O script avisa com o alerta "queda sem fundo reto".
5. **Período errado**: o BLS às vezes acha o dobro ou a metade do período
   real. Se o gráfico ímpar x par mostrar queda só num deles, o período
   certo pode ser o dobro.

Regra de bolso: só considere interessante um sinal com **SNR ≥ 7, SDE ≥ 9,
3 ou mais trânsitos, sem alertas**, e cujo gráfico dobrado você olhe e veja
uma queda clara.

## Se achar algo que pareça bom

Ordem sugerida, da mais fácil à mais trabalhosa:

1. **Confira de novo**: rode com mais setores (`--max-setores 8`) e com o
   outro pipeline (`--autor QLP`). Um sinal real aparece nos dois e em todos
   os setores.
2. **Confira se alguém já viu**: procure o TIC ID em
   <https://exofop.ipac.caltech.edu/tess/target.php?id=NUMERO> (o script já
   faz isso, mas lá você vê notas e observações de outros).
3. **Planet Hunters TESS (Zooniverse)**: o caminho mais natural para um
   amador. Em 26/11/2026 o projeto está **ativo** e aceitando classificações
   (fluxo "Do you see a Transit?", 10.798 curvas de luz carregadas):
   <https://www.zooniverse.org/projects/nora-dot-eisner/planet-hunters-tess>.
   - Você olha curvas de luz no navegador e marca trânsitos. Não precisa
     instalar nada.
   - No fórum **Talk** do projeto
     (<https://www.zooniverse.org/projects/nora-dot-eisner/planet-hunters-tess/talk>)
     dá para postar um TIC ID com seus gráficos e pedir a opinião de
     voluntários experientes e dos cientistas.
   - Crédito: quem ajuda a achar um planeta é agradecido nos artigos e tem o
     nome de usuário listado no MAST junto do candidato. Coautoria em artigo
     é negociada com a equipe quando o resultado depende de fato da sua
     contribuição.
   - Precisa de uma conta no Zooniverse (gratuita). Veja [CADASTROS.md](../CADASTROS.md).
4. **CTOI (Community TOI) no ExoFOP**: é o caminho "oficial" para qualquer
   pessoa propor um candidato à missão TESS.
   - Precisa de uma conta no ExoFOP, que é **pedida** (não é cadastro
     automático): na página de envio aparece "If you do not have an account,
     request one here". O envio é por formulário ou por upload em lote
     ("BULK UPLOADS: ... CTOIs/parameters"). Pedido de conta:
     <https://exofop.ipac.caltech.edu/account.php>.
   - Pede TIC ID, período, época (t0), profundidade, duração e notas.
   - A equipe TOI da missão analisa e, se o candidato passar no padrão
     deles, ele vira um TOI com número.
   - Pela política do grupo de acompanhamento (TFOP WG, versão 17), quem
     submeteu o CTOI deve ser **convidado como coautor** do primeiro artigo
     sobre aquele candidato, salvo se ele já era TOI antes do envio.
   - Há hoje ~5.100 CTOIs na lista: <https://exofop.ipac.caltech.edu/tess/view_ctoi.php>.
   - Recomendação honesta: faça isso **depois** de alguém experiente (Talk do
     Planet Hunters) concordar que o sinal se sustenta. CTOI ruim gasta tempo
     de quem faz acompanhamento.

## O que você pode dizer com honestidade

- Achou um sinal que bate com um TOI ou planeta conhecido: "**reproduzi** a
  detecção do TOI-xxx com dados públicos". É ótimo para aprender, mas não é
  descoberta.
- Achou um sinal novo que passou nos testes: "achei um **sinal de trânsito
  candidato** em TIC xxx". Nunca "descobri um planeta".
- Virou CTOI ou TOI: "submeti um **candidato** a planeta" / "um candidato que
  identifiquei virou TOI-xxx".
- Só depois que astrônomos confirmam (medindo a massa por velocidade radial,
  ou descartando todos os impostores) ele vira "**planeta confirmado**". Isso
  leva meses ou anos e é feito por equipes profissionais com telescópios no
  chão.

## Glossário curto

- **TIC ID**: número da estrela no catálogo do TESS.
- **Setor**: bloco de ~27 dias em que o TESS olha a mesma região do céu.
- **SPOC / QLP**: as duas principais "esteiras" de processamento dos dados
  (SPOC: 2 min, estrelas escolhidas; QLP: imagens do campo inteiro).
- **TOI** (TESS Object of Interest): candidato oficial apontado pela equipe
  da missão.
- **CTOI** (Community TOI): candidato apontado por alguém de fora da equipe.
- **ExoFOP**: site onde ficam TOIs, CTOIs e as observações de acompanhamento.
- **ppm**: partes por milhão. 10.000 ppm = 1 %.
- **BTJD**: o relógio do TESS, em dias.
- **Anã M (anã vermelha)**: estrela pequena e fria. Planeta pequeno faz
  queda maior nela (a estrela é menor), por isso são bons alvos.

## Arquivos

- `buscar.py`: o script.
- `.venv/`: o Python isolado com as dependências de `requirements.txt` (não vai para o git).
- `dados/` (não vai para o git): curvas de luz baixadas (pode apagar para liberar espaço; baixa de
  novo quando precisar).
- `resultados/TIC<id>/`: gráficos, `resumo.txt` e `resumo.json` de cada
  estrela.
- `resultados/registro.csv`: uma linha por sinal de cada busca feita.
- `docs/RESULTADOS-2026-11-26.md`: o que deu no primeiro teste e nas primeiras
  estrelas.
