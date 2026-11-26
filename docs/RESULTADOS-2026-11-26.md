# Resultados da primeira busca (26/11/2026)

## 1. A ferramenta acha planetas que já se sabe que existem?

Antes de procurar o novo, testei o `buscar.py` em duas estrelas com planetas
confirmados. Se ele não achasse esses, não daria para confiar em nada.

| Estrela | Planeta | Período conhecido | Período achado | Profundidade | SNR | Resultado |
|---|---|---|---|---|---|---|
| Pi Mensae (TIC 261136679), setores 64-67 | Pi Men c (TOI 144.01) | 6,26782 d | 6,26785 d | 306 ppm | 66,8 | REDESCOBERTA |
| TOI-700 (TIC 150428135), setores 3-7 | TOI-700 c (TOI 700.01) | 16,0511 d | 16,05111 d | 2633 ppm | 22,9 | REDESCOBERTA |
| TOI-700 (mesma busca, 2º sinal) | TOI-700 b (TOI 700.03) | 9,9773 d | 9,97820 d | - | 9,2 | REDESCOBERTA (fraca, SDE 8,2) |

Pi Men c saiu com raio estimado de ~2,2 vezes a Terra (o valor publicado é
~2,04). Ou seja: a ferramenta funciona e mede o tamanho certo.

## 2. Estrelas escolhidas

Critério: anãs vermelhas (estrelas pequenas e frias, onde um planeta pequeno
faz uma queda mais funda), brilhantes o bastante (magnitude TESS 8 a 10),
perto do polo sul da eclíptica (o TESS olhou para lá muitas vezes), com
pouca contaminação de vizinhas, e **sem** nenhum TOI, CTOI ou planeta
confirmado. De 21 estrelas que passaram no filtro, 18 não tinham nada
conhecido; rodei 4.

| Estrela | Setores | O que deu | Leitura honesta |
|---|---|---|---|
| TIC 219196871 | 65, 68, 87, 88 e depois 5-7 | Duas quedas isoladas de ~1,3% no setor 65; nos setores 5-7, nada | As quedas caem perto da borda de lacunas de dados e não se repetem: quase certamente ruído do instrumento |
| TIC 235048515 | 3-6 | Nada significativo (SDE 5,5 e 6,8) | Sem planeta grande e de período curto visível |
| TIC 287488930 | 10-13 | Nada significativo (SDE 6,0 e 7,1) | Idem |
| TIC 150359500 | 1-4 | Sinal fortíssimo de 1,033 d e "eco" em 0,517 d | Não é trânsito: o brilho sobe e desce como onda o tempo todo (~4%). É a estrela girando com manchas (ou uma binária de contato). Interessante como estrela, não como planeta |

**Conclusão: nenhum candidato a planeta nesta primeira rodada.** Isso é o
resultado normal: a imensa maioria das estrelas não mostra planeta em
trânsito, e as que mostram planeta fácil já viraram TOI.

## 3. O que a primeira rodada ensinou (e já foi corrigido no script)

- O teste ímpar x par marcava Pi Men c (um planeta real) como binária.
  Corrigido: agora mede só o meio de cada trânsito e usa a variação real
  entre trânsitos como margem de erro.
- A TIC 150359500 saiu como "CANDIDATO NOVO". Criei o teste de forma: se a
  queda não tem fundo reto e o brilho continua baixo fora dela, o script
  agora diz `VARIAÇÃO DA ESTRELA, não trânsito`.
- Um segundo sinal com o dobro ou a metade do período do primeiro agora sai
  como `ECO do sinal 1`, em vez de parecer um segundo objeto.
- A escolha de setores pegava setores espalhados no tempo; agora pega um
  bloco contíguo.
- O arquivo da NASA (MAST) ficou fora do ar das 15:08 às 15:24. O script
  tenta de novo, depois baixa direto pela lista de cada setor, e por último
  usa o que já estiver baixado.

## 4. Próximos passos sugeridos

1. Rodar mais estrelas da lista (18 sem nada conhecido), 3 a 5 por vez.
2. Para achar planeta pequeno, juntar mais setores (`--max-setores 8`),
   porque o sinal cresce com o número de trânsitos.
3. Em paralelo, classificar curvas no Planet Hunters TESS (precisa da conta
   no Zooniverse, que é passo seu).
