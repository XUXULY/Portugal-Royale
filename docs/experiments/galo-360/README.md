# Galo de Barcelos – reconstrução com referência de 360°

[Referência das oito vistas](turnaround-reference.png). Modelo 3D original, produzido em Blender com geometria articulada, crista unificada, volumes da cauda e proporções revistas com base nas vistas de frente e perfil. As duas texturas de esmalte (asas e cauda) são UV 4096 × 4096, sem iluminação fixa; a porcelana inclui rugosidade e normal de microcraquelado. O lenço é uma superfície têxtil separada com normal de tecido e alteração de equipa. O galo permanece na branch experimental, sem substituir o personagem aprovado na main.

## Revisão 3 – crista, olhos e tecido (22/12/2026)

- A crista segue o contorno do crânio: projeção de cada corte sobre o couro cabeludo, com raiz inserida na malha.
- Olho como superfície ótica delimitada (não uma esfera branca por trás da cabeça). Íris integrada na textura e deslocável na abertura; pálpebra com dois alvos de deformação para piscar. Contorno orbital aparado junto ao bico.
- Lenço de algodão mate com tecido fino, dobras e pontas que se deformam por morph targets, em vez de uma rotação rígida. Pequena correção do arco da cabeça na bicada para evitar atravessar o peito.
- Testes sobre o Blender e o próprio GLB reimportado: 79 posições da raiz, 21 fechos das pálpebras, 93 poses do corpo e 558 combinações de tecido/pose sem cruzamentos com crânio/pescoço e peito nas amostras. Não é uma simulação física completa de tecido nem uma prova para todas as poses possíveis.

O modelo mantém cinco penas, o bico e o restante corpo da revisão 2. Tem 249 641 triângulos. O teste de importação e de articulação em Godot 4.8 passou. As capturas em `godot-captures/` correspondem à primeira revisão; as do novo workflow são específicas à revisão 3.

## Abrir o modelo

Importe `godot/assets/galo-360/galo-360.gltf` no Blender ou Godot. Mantenha todos os `.bin` e `.png` na mesma pasta. O teste em Godot é `godot --path godot --script res://tests/capture_galo_360.gd -- /caminho/das/capturas`. Para verificar sem render gráfico, acrescente `--verify-only` depois de `--`. O script de personagem `galo_visual_360.gd` contém as poses de repouso, marcha, bicada, piscar e mudança de equipa.

## Regenerar

```
python tools/create-galo-360-textures.py
python tools/make-galo-360-v3-materials.py
blender -b -t 8 --python tools/create-galo-360.py
python tools/export-galo-360-gltf.py /tmp/galo360/galo-360.glb godot/assets/galo-360
```

A geometria tem 249641 triângulos, mais do que uma eventual edição otimizada para o jogo. O visual é uma aproximação esculpida das vistas, não uma correspondência pixel-a-pixel; a folha conceptual não consiste em câmaras calibradas (há pequenas diferenças entre poses e perspetivas). Ainda requer revisão artística e otimização antes de integração em combate.

## Física em tempo real do lenço (modelo V3 aprovado)

A geometria original, materiais, texturas, poses e cores da V3 não foram alterados. Em Godot, o nó e a volta apertada ao pescoço são a parte presa do lenço; as duas pontas seguem uma malha física de 45 partículas cada (90 no total), que deforma a malha visual original por skinning. Foram desativados os morph targets de flutter **apenas nas pontas do lenço** durante a execução.

- Solver XPBD com gravidade de 9,8, inércia, amortecimento, restrições de alongamento, cisalhamento e flexão, subpassos adaptativos para movimentos rápidos e contacto entre partículas das pontas.
- Campos de distância derivados das malhas cerâmicas reais do corpo, da cabeça/pescoço e das barbelas. Colisões são resolvidas em coordenadas globais com atrito e margem para a espessura visual.
- O teste `godot --headless --path godot --script res://tests/verify_galo_cloth.gd` simula 200 passos de repouso, deslocação, rotação, marcha, bicada, paragem e um teletransporte. Verifica raízes presas, deslocamento real dos vértices, limites de penetração e alongamento. As capturas usam o próprio solver, não um morph de flutter.
- É uma aproximação de tecido para jogos, com autocontacto por partículas (não uma simulação contínua de todas as faces). Não foi ainda medida numa arena com numerosos galos ou validada em dispositivos móveis. As pontas podem mudar de pose naturalmente sob a gravidade; o desenho e o tecido de base são os aprovados.

O colisor é reproduzível sem regenerar o personagem:

```sh
blender -b -t 4 --python tools/bake-galo-cloth-fields.py -- /tmp/galo-cloth-fields.json
godot --headless --path godot --script res://tests/bake_galo_cloth_fields.gd -- /tmp/galo-cloth-fields.json
```
