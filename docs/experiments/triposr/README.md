# Experiência de reconstrução 3D — Galo de Barcelos

**Não integrada no jogo.** A revisão 10 permanece intacta na ramificação main. A experiência usa a carta original no TripoSR open source (MIT), sem API paga, com inferência em CPU. As oito capturas foram feitas no Godot 4.8 a partir da malha gerada, não são imagens de conceito.

- [Execução bem-sucedida](https://github.com/XUXULY/Portugal-Royale/actions/runs/51160958525)
- Código TripoSR fixado no commit 107cefdc244c39106fa830359024f6a2f1c78871, modelo stabilityai/TripoSR, superfície 192³, 33 941 vértices, 67 858 triângulos, malha fechada.
- [Modelo GLB](../../../experiments/triposr/results/galo-triposr.glb) | [Projeto Blender editável](../../../experiments/triposr/results/galo-triposr.blend) | [Relatório de inferência](../../../experiments/triposr/results/report.json).
- O projeto Blender contém a malha importada original e uma cópia com suavização não destrutiva, desativada por defeito. A suavização é um estudo, não foi usada nas capturas.
- [Entrada preparada](../../../experiments/triposr/results/galo-input.png) | [Recorte do personagem](../../../experiments/triposr/results/galo-isolated.png).
- [Folha de referência](folha-referencia.png): ilustração auxiliar gerada a partir da carta, com interpretações dos ângulos não visíveis; não é uma captura 3D e não foi usada para a inferência TripoSR de imagem única.

## Capturas reais do modelo automático

![Vista 180°](triposr-180.png)

[0°](triposr-000.png) · [45°](triposr-045.png) · [90°](triposr-090.png) · [135°](triposr-135.png) · [180°](triposr-180.png) · [225°](triposr-225.png) · [270°](triposr-270.png) · [315°](triposr-315.png)

## Resultado

O TripoSR recuperou a silhueta e cores gerais, mas perdeu detalhes importantes dos olhos, flores, cauda e patas; a superfície apresenta formas irregulares e a face oposta tem cores borradas. A textura consiste nas cores inferidas dos vértices, incluindo reflexos já presentes na carta, sem materiais de porcelana e tecido fisicamente separados, nem rig ou animações. O modelo atual do jogo é visualmente mais limpo. Não se recomenda substituí-lo por esta malha; pode servir de base de proporções para escultura e retopologia no Blender.

A malha foi importada e guardada no Blender 4.3.2. Os ficheiros GLB e capturas foram obtidos diretamente dos artefactos do workflow e verificados por SHA-256. A resolução 192³ foi escolhida para a experiência em CPU.
