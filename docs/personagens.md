# Renovação gráfica dos personagens

Direção visual proposta: personagens 3D cartoon estilizados, com volumes expressivos, texturas artesanais, silhuetas fortes em ecrãs pequenos e elementos da cultura portuguesa. Design original; não copiar personagens, modelos ou interface de outros jogos.

## Inventário

| Unidade | ID | Estado |
|---|---|---|
| Galo de Barcelos | galo | Revisão 10 Godot (resto do personagem aprovado; patas refeitas e a aguardar aprovação visual) |
| Caretos | careto | Conceito e cores aprovados; primeiro modelo 3D em laboratório |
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

Modelo original de cerâmica portuguesa: corpo negro esmaltado, crista e barbilhão vermelhos, bico e patas dourados, coração vermelho em ambos os lados, flores, folhas e pintas tradicionais. Cauda alta de leque esculpida; uma fita em tecido no pescoço distingue a equipa azul da vermelha; as patas são douradas em ambas. Não foi utilizada uma imagem estática para representar a unidade: a malha tridimensional possui articulações nas patas, cabeça, corpo e cauda, e a carta usa a ilustração original como referência visual. O modo 2D tem um desenho equivalente.

O [conceito inicial](../assets/concepts/galo-de-briga.png) foi rejeitado e fica apenas como arquivo.

**Comportamento observado antes da alteração e confirmado depois:** custo de 2 de energia, 600 de vida, 90 de dano por bicada, intervalo de 1 segundo, velocidade de 2 casas/segundo, combate terrestre de curto alcance. Contorna a água e atravessa as pontes; não ataca tropas aéreas. Marcha alternando as patas e com pequeno salto; espera com ligeiro movimento da cabeça e da cauda; prepara e executa uma bicada. Não foram alteradas as regras de jogo ou o identificador interno `galo`.

**Testes automáticos locais:** `node tests/galo-regression.cjs` (colocação, custo, deslocação, pontes, alvos e cadência), `node tests/galo-model.cjs` (geometria de ambas as equipas, poses e fallback 2D). Validação visual adicional da malha em cinco poses/ângulos. O teste multijogador depende de um servidor próprio, ainda por configurar.

### Sprites animados — revisão 4 (HD e fita de equipa)

A revisão 2 introduziu as 16 direções e as animações de marcha, repouso e bicada. A revisão 3 conserva os mesmos 12 + 4 + 8 fotogramas, cadência, articulações e orientação, redesenhando por completo a escultura. O novo modelo é original, com volumes de porcelana arredondados, cauda de plumas curvas, crista e bico esculpidos, olhos de âmbar, coração e flores de esmalte, materiais físicos e iluminação de estúdio. Os reflexos, sombras e oclusão são renderizados offline em Blender/Cycles. Nenhum ângulo é espelhado. A revisão 4 remove os acessórios das patas e aplica uma fita colorida ao pescoço, com nó frontal.

- [Laboratório de animação](../galo.html): vista HD, escolher direção, equipa, animação, velocidade ou rotação automática.
- [Equipa azul HD](../assets/sprites/galo/azul-hd.webp) e [equipa vermelha HD](../assets/sprites/galo/vermelho-hd.webp): atlas transparentes de 6528 × 4608, células de 272 × 288 (4× os píxeis da revisão 2).
- Folhas compactas (3264 × 2304) derivadas do mesmo modelo HD para reduzir a memória nos dispositivos móveis; o desenho e as animações não mudam.
- Fonte da escultura e renderização: `blender -b -t 9 --python tools/render-galo-hd.py`; adicionar `-- --preview` para renderizar apenas a folha de estudo. Depois `python tools/pack-galo-hd.py` (Pillow) empacota e valida todos os fotogramas, sem cortes.
- `node tests/galo-sprites.cjs` valida as sequências e as dimensões das duas resoluções; `node tests/galo-regression.cjs` valida combate e movimento. O modelo anterior permanece somente como fallback até as folhas carregarem.
- Revisão limitada ao Galo de Barcelos. Não altera o custo, vida, velocidade, dano, alvos, nem torna o jogo dependente de Blender: o navegador apenas desenha imagens pré-renderizadas.

## Processo de cada unidade

1. Aprovar visual, proporções e acessórios.
2. Criar modelo tridimensional original, mantendo a silhueta e cores de equipa.
3. Preparar animações de espera, movimento, ataque, impacto e derrota, conforme o comportamento existente.
4. Atualizar o retrato da carta e garantir compatibilidade com o modo 2D.
5. Validar o desempenho, a visibilidade e as animações em batalha antes de avançar.

As estatísticas, custos e funções originais de cada unidade ficam preservados até decisão explícita de balanceamento.

## Migração para Godot 4.8

O projeto nativo está em [godot/](../godot/). O Galo é importado como GLB, com os mesmos grupos articulados da escultura e material da fita alterado em tempo real. A orientação é contínua, sem limitar os movimentos a direções predefinidas.

A primeira etapa contém uma arena 3D de testes, combate de Galos, torres, energia e adversário local, além do laboratório do personagem. A campanha, cartas restantes, progressão e multijogador ainda pertencem à versão web e serão migrados em etapas.


### Revisão 5 — estudo anterior (Blender, não capturas de Godot)

A ilustração da carta define a identidade visual: crista volumosa, olhar decidido, bico e patas dourados, coração e flores, brilho de porcelana no corpo, fita de tecido. O brilho é apenas um acabamento de superfície. A pose é tridimensional e contínua: olhos/pupilas, pálpebras (piscar), sobrancelhas, bico inferior, barbela, crista, asas, pescoço/cabeça, cauda, patas, tornozelos e pontas da fita são animados separadamente. Há também respiração e movimento secundário no corpo. As regras e valores de combate mantêm-se.

| Ilustração | Modelo 3D |
|---|---|
| ![Arte da carta](../godot/assets/galo-card.png) | ![Vista renderizada do modelo](previews/galo-portrait.jpg) |

Vistas históricas offline da revisão 5: [frente](previews/galo-front.jpg), [costas](previews/galo-back.jpg), [piscar](previews/galo-blink.jpg) e [bicada](previews/galo-peck.jpg). Estas são renderizações de Blender; não são capturas da arena em Godot. Ver também `godot/README.md` para testes e regeneração. A versão Web anterior mantém as folhas de sprites da revisão 4.


### Revisão 6 — anatomia natural e acabamento de porcelana

A captura fornecida pelo utilizador do laboratório mostrou diferenças de iluminação, textura e anatomia relativamente aos estudos offline da revisão 5. A nova escultura move-se como uma ave em vez de um boneco: silhueta alongada, crista contínua, penas curvas, asas com penas em relevo, tarsos, pés, dedos com flexão e garras. O tratamento de porcelana é o brilho no material preto. Os olhos têm cavidade e abertura mais amendoada, íris âmbar, pupila e pálpebras móveis. O pano tem geometria de superfície dobrada, trama, nó e pontas, não uma correia rígida; a seleção de equipa usa as mesmas texturas e UVs. Redução da intensidade das fontes de luz e do ambiente para evitar realces estourados.

Importação e testes de comportamento em Godot 4.8 passaram, incluindo a presença dos mapas de textura do lenço e dos novos dedos articulados. A aparência no GPU tem de ser validada **dentro do Godot**. O laboratório guarda uma captura real com um botão, e o teste de captura e workflow geram PNGs do viewport quando executados com uma janela gráfica. Os PNGs antigos da revisão 5 não são usados como validação visual da revisão 6.


### Revisão 7 — ligação da crista ao crânio

A crista vermelha foi reconstruída como uma peça contínua com base projetada sobre a superfície real do crânio, com raízes enterradas e extremidades afuniladas. A articulação da crista deixou de rodar independentemente: acompanha integralmente a cabeça nas animações. O novo teste de geometria verifica nove secções da malha importada, além de 183 poses de repouso, marcha e ataque. Os testes de funcionamento e regras de combate continuam a passar. As capturas de detalhe são produzidas no próprio laboratório do Godot 4.8, não no Blender.


### Revisão 8 — personagem cartoon 3D baseado na ilustração da carta

A carta é a referência de design, não um pedido de fotorrealismo. Foram refeitas as proporções, crista solidária com o crânio, olhos com cavidades esculpidas e íris UV, sobrancelhas, bico com narinas esculpidas, barbilhões, peito, cinco penas principais da cauda e patas arredondadas. As asas têm UVs próprias e arte esmaltada integrada, incluindo coração, contorno, pintas e folhas. A porcelana é dielétrica, não metal: albedo com microcrazing, mapas normal e rugosidade, reflexos físicos e ambiente de iluminação panorâmico HDR. O lenço conserva a geometria de duas camadas, bainhas, dobras e nó, com trama, normal map e material mate; a equipa só muda a sua cor.

A revisão foi inspecionada em três iterações de capturas do próprio Godot 4.8 e os testes funcionais passaram. A aproximação à carta continua sujeita a aprovação visual: a imagem de referência é uma única vista e não define a geometria das costas nem todos os ângulos. O modelo continua intencionalmente cartoon, e as estatísticas de combate mantêm-se. O desempenho no hardware dos jogadores ainda não está medido.

As capturas de revisão 8 permanecem no historial Git (commit `7349f164e36e2a11730261afea5a9a41eb2bc30e`).


### Revisão 9 — bico, pálpebras, patas e cauda

A partir da comparação direta com a carta, a mandíbula superior foi afilada e o bico inferior acompanha uma linha de boca discreta; as pálpebras superiores inclinam-se para produzir um olhar determinado, conservando a animação de piscar e das pupilas. As patas foram redesenhadas com canelas, pés e três dedos mais robustos e arredondados, com uma pose de repouso assimétrica. As cinco penas da cauda têm curvatura em crescente, pontas distintas e ornamentos sobre as superfícies. Corpo, crista, asas, lenço, materiais e regras de combate foram preservados.

[Capturas reais da revisão 9](https://github.com/XUXULY/Portugal-Royale/tree/a5c381b54451ea5388a7b5984251ad55f86e5804/docs/godot-captures) produzidas pelo laboratório do Godot 4.8, incluindo pormenores de bico e pálpebra, piscar, patas e cauda; não são estudos offline. A correspondência visual com a carta continua a ser uma aproximação 3D sujeita à aprovação do utilizador.


### Revisão 10 — somente as patas

O utilizador aprovou todo o restante Galo na revisão 9. Mexeu-se exclusivamente nas partes douradas das patas: canela, calcanhar e três dedos foram fundidos num volume contínuo de porcelana com transições arredondadas. Cada pata é uma malha conectada com 15 543 vértices e cinco alvos de deformação para movimento de tornozelo/dedos. Preservam-se o repouso, a marcha, a bicada, a orientação contínua e os valores de combate. Os dados geométricos das primitivas aprovadas acima das patas foram verificados, byte a byte, contra a versão 9.

[Capturas reais atualizadas da revisão 10](godot-captures/), incluindo pés em repouso, de frente e em movimento. A aprovação visual das patas e a medição de desempenho num dispositivo de jogo continuam pendentes.
