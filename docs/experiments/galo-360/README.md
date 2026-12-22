# Galo de Barcelos – reconstrução com referência de 360°

[Referência das oito vistas](turnaround-reference.png). Modelo 3D original, produzido em Blender com geometria articulada, crista unificada, volumes da cauda e proporções revistas com base nas vistas de frente e perfil. As duas texturas de esmalte (asas e cauda) são UV 4096 × 4096, sem iluminação fixa; a porcelana inclui rugosidade e normal de microcraquelado. O lenço é uma superfície têxtil separada com normal de tecido e alteração de equipa. O galo permanece na branch experimental, sem substituir o personagem aprovado na main.

## Revisão 2 – ajustes pedidos (22/12/2026)

- Crista única de cinco pontas, fina no eixo lateral, ligada ao crânio.
- Cinco penas na cauda, num leque compacto (antes onze).
- Narinas recuadas em relação à ponta, no trecho entre a face e o centro do bico.
- Cantos das pálpebras e órbitas recortados; teste de interseção com o bico superior em 30 poses de piscar.
- Lenço de algodão com vincos, espessura reduzida, cor e normal de trama; rugosidade 0,96, sem verniz.

A revisão 2 contém 265 443 triângulos. O teste de importação e de articulação em Godot 4.8 passou. As capturas em `godot-captures/` correspondem à revisão **anterior**; a revisão 2 terá capturas próprias pelo workflow.

## Abrir o modelo

Importe `godot/assets/galo-360/galo-360.gltf` no Blender ou Godot. Mantenha todos os `.bin` e `.png` na mesma pasta. O teste em Godot é `godot --path godot --script res://tests/capture_galo_360.gd -- /caminho/das/capturas`. Para verificar sem render gráfico, acrescente `--verify-only` depois de `--`. O script de personagem `galo_visual_360.gd` contém as poses de repouso, marcha, bicada, piscar e mudança de equipa.

## Regenerar

```
python tools/create-galo-360-textures.py
python tools/make-galo-360-fabric.py
blender -b -t 8 --python tools/create-galo-360.py
python tools/export-galo-360-gltf.py /tmp/galo360/galo-360.glb godot/assets/galo-360
```

A geometria tem 265443 triângulos, mais do que uma eventual edição otimizada para o jogo. O visual é uma aproximação esculpida das vistas, não uma correspondência pixel-a-pixel; a folha conceptual não consiste em câmaras calibradas (há pequenas diferenças entre poses e perspetivas). Ainda requer revisão artística e otimização antes de integração em combate.
