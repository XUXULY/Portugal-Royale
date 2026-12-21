# Renovação gráfica dos personagens

Direção visual proposta: personagens 3D cartoon estilizados, com volumes expressivos, texturas artesanais, silhuetas fortes em ecrãs pequenos e elementos da cultura portuguesa. Design original; não copiar personagens, modelos ou interface de outros jogos.

## Inventário

| Unidade | ID | Estado |
|---|---|---|
| Galo de Barcelos | galo | Implementado (3D e 2D); a aguardar aprovação visual |
| Caretos | careto | Por recriar |
| Besteiros | besteiro | Por recriar |
| Andorinhas | andorinha | Por recriar |
| Gaiteiro | gaiteiro | Por recriar |
| Touro Bravo | touro | Por recriar |
| Moura Encantada | moura | Por recriar |
| Lobisomem | lobo | Por recriar |
| Padeira da Pá | padeira | Por recriar |
| Gigantone | gigantone | Por recriar |
| A Coca | coca | Por recriar |
| Dama Pé-de-Cabra | dama | Por recriar |
| Cabrito | cabrito | Por recriar |
| Trasgo | trasgo | Por recriar |
| Pauliteiros | pauliteiro | Por recriar |
| Adamastor | adamastor | Por recriar |
| Touro Rei | reitouro | Por recriar |
| Careto-Mor | caretomor | Por recriar |
| A Grande Coca | grandecoca | Por recriar |

Também existem Moinho de Guerra, torres, castelo e cartas de feitiço (Foguetório, Trovoada, Pipa a Rolar e Sardinhada), a considerar numa fase própria.

## Primeiro personagem: Galo de Barcelos

Modelo original de cerâmica portuguesa: corpo negro esmaltado, crista e barbilhão vermelhos, bico e patas dourados, coração vermelho em ambos os lados, flores, folhas e pintas tradicionais. Cauda alta de leque esculpida; faixas discretas distinguem a equipa azul da vermelha. Não foi utilizada uma imagem estática para representar a unidade: a malha tridimensional possui articulações nas patas, cabeça, corpo e cauda, e a carta é gerada a partir do próprio modelo. O modo 2D tem um desenho equivalente.

O [conceito inicial](../assets/concepts/galo-de-briga.png) foi rejeitado e fica apenas como arquivo.

**Comportamento observado antes da alteração e confirmado depois:** custo de 2 de energia, 600 de vida, 90 de dano por bicada, intervalo de 1 segundo, velocidade de 2 casas/segundo, combate terrestre de curto alcance. Contorna a água e atravessa as pontes; não ataca tropas aéreas. Marcha alternando as patas e com pequeno salto; espera com ligeiro movimento da cabeça e da cauda; prepara e executa uma bicada. Não foram alteradas as regras de jogo ou o identificador interno `galo`.

**Testes automáticos locais:** `node tests/galo-regression.cjs` (colocação, custo, deslocação, pontes, alvos e cadência), `node tests/galo-model.cjs` (geometria de ambas as equipas, poses e fallback 2D). Validação visual adicional da malha em cinco poses/ângulos. O teste multijogador depende de um servidor próprio, ainda por configurar.

### Sprites animados — revisão 2

O desenho lateral anterior foi substituído em batalha por folhas de sprites pré-renderizadas do modelo 3D, em ambos os modos gráficos. Cada equipa tem 384 fotogramas (16 direções × 24 poses), com 12 de marcha, 4 de repouso e 8 de ataque por direção. As 16 orientações cobrem os 360° em passos de 22,5°, sem espelhar a mesma imagem. A marcha foi ajustada para alternar a pata de apoio e a pata que avança, com menor salto.

- [Laboratório de animação](../galo.html): selecionar ângulo, equipa, animação, velocidade ou rotação automática.
- [Equipa azul](../assets/sprites/galo/azul.webp) e [equipa vermelha](../assets/sprites/galo/vermelho.webp): folhas WebP transparentes de 3264 × 2304 píxeis.
- `node tools/render-galo-sprites.cjs`: regenera as folhas a partir da malha articulada e valida que nenhum fotograma está cortado. Requer Node.js e ImageMagick.
- `node tests/galo-sprites.cjs`: valida os índices das 16 direções, a sequência de marcha, a precedência do ataque e dimensões dos ficheiros. As estatísticas mantêm-se.

## Processo de cada unidade

1. Aprovar visual, proporções e acessórios.
2. Criar modelo tridimensional original, mantendo a silhueta e cores de equipa.
3. Preparar animações de espera, movimento, ataque, impacto e derrota, conforme o comportamento existente.
4. Atualizar o retrato da carta e garantir compatibilidade com o modo 2D.
5. Validar o desempenho, a visibilidade e as animações em batalha antes de avançar.

As estatísticas, custos e funções originais de cada unidade ficam preservados até decisão explícita de balanceamento.
