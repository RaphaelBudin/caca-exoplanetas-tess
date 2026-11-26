# Cadastros e passos humanos

A ferramenta roda sozinha. Criar conta, aceitar termos e enviar um candidato com o seu nome continua sendo papel de uma pessoa. Aqui estão esses passos, na ordem em que fazem sentido. Os links foram conferidos em 26/11/2026.

## 1. Zooniverse: Planet Hunters TESS (comece por aqui)

**Para quê:** é o caminho mais curto para participar de uma descoberta de verdade. Voluntários olham curvas de luz do TESS e marcam trânsitos. Cientistas de lá já publicaram vários planetas achados assim, com os voluntários nos agradecimentos e, em casos de contribuição decisiva, como coautores.

1. Crie a conta (gratuita): <https://www.zooniverse.org/accounts/register>.
   - Escolha um **nome de usuário** que você queira ver publicado. É ele que aparece em agradecimentos e listas de descobridores.
   - Se quiser crédito com o nome real, preencha o **nome de exibição** com "Raphael Budin" nas configurações da conta. Na hora de assinar um artigo, a equipe pergunta por e-mail.
2. Entre no projeto: <https://www.zooniverse.org/projects/nora-dot-eisner/planet-hunters-tess>.
3. Clique em **Classify** e faça o tutorial (5 minutos). Depois é marcar trânsitos nas curvas que aparecem.
4. Use o **Talk** (o fórum do projeto) para levar um sinal desta ferramenta à equipe:
   <https://www.zooniverse.org/projects/nora-dot-eisner/planet-hunters-tess/talk>
   - Poste o TIC ID, o período, a profundidade e os 3 PNGs de `resultados/TIC<id>/`.
   - Pergunte se alguém já viu o sinal e se ele se sustenta.
5. Leia as regras de envio e de uso de ferramentas automáticas no próprio projeto antes de postar resultados em massa. Classificar à mão e levar sinais ao Talk é o uso esperado. Não automatize os cliques de classificação.

## 2. ExoFOP: enviar um CTOI (só quando houver um candidato forte)

**Para quê:** o CTOI (Community TESS Object of Interest) é o meio oficial para quem não é da equipe da missão propor um candidato. Pelas regras do grupo de acompanhamento (TFOP), quem submete um CTOI que depois vira artigo deve ser **convidado como coautor**, salvo se o objeto já era TOI antes.

1. Peça uma conta. O cadastro não é automático; uma pessoa da equipe aprova:
   <https://exofop.ipac.caltech.edu/account.php>
   - Use nome real e e-mail pessoal. Na justificativa, diga que é pesquisador independente com uma ferramenta própria de busca em dados TESS e cite este repositório.
   - Dúvidas: exofop-support@ipac.caltech.edu.
2. Leia as regras de envio (seção sobre candidatos): <https://exofop.ipac.caltech.edu/tess/help.php>.
   - Confira o candidato contra os CTOIs, os TOIs e os planetas confirmados antes de enviar. Duplicata é apagada e pode suspender a conta.
   - Se o período for igual a um conhecido, ou múltiplo dele (2×, 3×), **não** crie candidato novo. Acrescente seus parâmetros ao objeto que já existe.
3. Antes de enviar, só leve um sinal ao ExoFOP se ele passou nisto:
   - SNR ≥ 7, SDE ≥ 9, 3 ou mais trânsitos, nenhum alerta `!` no `resumo.txt`;
   - aparece com mais setores (`--max-setores 8`) e com o outro pipeline (`--autor QLP`);
   - alguém experiente no Talk do Planet Hunters concordou que se sustenta.
4. O formulário pede: TIC ID, época (t0, em BTJD), período, profundidade (ppm), duração (h), raio estimado e notas. Tudo isso está no `resumo.json`.
5. Lista pública de CTOIs, para ver como os outros descrevem os seus: <https://exofop.ipac.caltech.edu/tess/view_ctoi.php>.

## 3. Opcionais

- **ORCID** (<https://orcid.org/register>): identificador gratuito de pesquisador. Se algum dia entrar como coautor, a revista pede.
- **Zenodo** (<https://zenodo.org/>): conectado a este repositório do GitHub, gera um **DOI** para cada versão publicada da ferramenta. Assim ela vira um software citável, com o seu nome.
  - Passo humano: entrar com a conta do GitHub, ligar o repositório em *GitHub → Settings* no Zenodo e criar um *release* aqui.
- **MAST** (<https://archive.stsci.edu/>): não precisa de conta para baixar dados TESS públicos.

## Resumo

| Passo | Quando | Tempo seu |
|---|---|---|
| Conta no Zooniverse e tutorial | já | 15 min |
| Postar um sinal no Talk | quando a ferramenta achar algo que passe nos testes | 10 min por sinal |
| Pedir conta no ExoFOP | junto com o primeiro sinal forte (a aprovação pode levar dias) | 10 min |
| Enviar um CTOI | depois do ok no Talk | 20 min |
| ORCID e Zenodo | quando quiser deixar a ferramenta citável | 20 min |
