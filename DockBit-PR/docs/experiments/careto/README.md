# Careto de Podence — primeira versão 3D

Aprovadas as formas do conceito e as cores por equipa, com a máscara a acompanhar a cor da equipa. O Careto deriva da tradição transmontana de franjas de lã e máscara de nariz pontiagudo. A fita, as franjas predominantes e a máscara mudam de azul para vermelho; as franjas amarelas e verdes, as botas, o pau de madeira e os quatro chocalhos conservam o material original. A figura é uma escultura original, **uma aproximação tridimensional da ilustração**, não uma reconstrução fotogramétrica ou um render da imagem gerada.

- [Conceito inicial aprovado](concept.jpg) e [referência 360°](turnaround.jpg), ilustrações de referência e não capturas do modelo.
- Malha real de lã entrançada, máscara de espessura definida e aberturas recortadas, olhos separados, botas e fivelas, quatro chocalhos ocos com badalos articulados.
- Rig articulado de 27 nós, marcha/corrida, repouso, ataque de pau e pose de derrota; controlo contínuo de orientação. Franjas agrupadas por secção anatómica recebem deformação de mola amortecida em tempo real com raízes fixas e pontas livres. Chocalhos, badalos e borla do gorro têm pêndulos independentes. Esta é física aproximada para jogo, não colisão de todos os fios de lã.
- Valores preservados da versão Web: 3 Caretos por carta, custo 3, 255 pontos de vida por unidade, 80 de dano, intervalo 1 s, 2,3 casas/s, alcance .4.
- O laboratório de Godot 4.8 é independente da arena atual; a integração definitiva da carta e o teste de desempenho mobile ficam para depois de aprovação visual. Godot gera LODs no processo de importação; a malha de referência tem alta resolução.

## Revisão de locomoção: corrida e caminhada

A versão Web original (`index.html`) define `careto.spd = 2.3` casas/s, descreve os Caretos como muito rápidos, avança a fase das pernas por distância × 5,5 e usa `passo(..., 1, .8)` e `salta(..., .26)`. Portanto, o movimento normal é **corrida**, com uma passada completa a cada 0,497 s. Preservámos a velocidade e a cadência originais, substituindo a oscilação rígida por uma trajetória humanizada.

- Corrida: apoio de 42% do ciclo de cada perna, alternância esquerda/direita, breve fase de voo, elevação do calcanhar, extensão antes do contacto, impulso na ponta, inclinação do tronco e subida/descida da bacia.
- Caminhada opcional: 1,15 casas/s, 0,88 s por ciclo, apoio de 62% (duplo apoio, sem voo), movimento do calcanhar e ponta, deslocação lateral suave do peso.
- Ambos: cinemática inversa de dois segmentos com as dimensões reais do modelo; solas em contacto, pés planos fixos durante o apoio em linha reta, bacia e ombros em contrarrotação, cabeça estabilizada, braço livre em oposição à perna e mão do pau articulada separadamente. A corrida é o modo predefinido de `animate` e do teste de velocidade original.
- `verify_careto_gait.gd` valida os dois perfis em quatro orientações, com dois ciclos por orientação, contacto, deslize da bota plana, voo/duplo apoio, joelhos, braço, punho e altura da bacia. A colisão e as transições na arena ainda requerem integração; não há IK de terreno irregular.
- `capture_careto_gait.gd` grava a corrida à velocidade original ou a caminhada com o argumento `--walk`. O workflow publica os GIFs de corrida normal e em câmara lenta e da marcha, mantendo a captura completa de ataque e 360° como opção manual.

## Revisão de ataque

Animação original de 0,80 s (intervalo de ataque de 1 s preservado), com contacto visual assinalado em 0,36 s. Nove poses interpoladas com tangentes temporais, movimento conjunto da bacia e tronco, mão direita com IK de dois segmentos e orientação independente da palma, reação do braço livre e retorno contínuo à postura base. As duas solas mantêm contacto no chão. A ponta do pau descreve um arco contínuo, sem atravessar os volumes de proteção do tronco e cabeça. O teste de colisão usa volumes de proteção aproximados, não colisão física fio a fio.

`verify_careto_attack.gd` testa as duas equipas e quatro orientações, com 193 amostras por combinação, contacto das botas, comprimento constante do braço, continuidade da mão, trajetória do pau e distância dos volumes de proteção do corpo. `capture_careto_attack.gd` grava diretamente o viewport Godot a 21 poses.

## Abrir e testar

```sh
godot --path godot res://scenes/careto-lab.tscn
godot --headless --path godot --script res://tests/capture_careto.gd -- --verify-only
godot --headless --path godot --script res://tests/verify_careto_gait.gd
godot --headless --path godot --script res://tests/verify_careto_attack.gd
godot --path godot --script res://tests/capture_careto_attack.gd -- /caminho/dos/fotogramas-ataque
godot --path godot --script res://tests/capture_careto_gait.gd -- /caminho/dos/fotogramas-corrida
godot --path godot --script res://tests/capture_careto_gait.gd -- /caminho/dos/fotogramas-marcha --walk
godot --path godot --script res://tests/capture_careto.gd -- /caminho/das/capturas
```

O workflow gera capturas gráficas reais em oito orientações para ambas as equipas, marcha, ataque e seis unidades vistas de cima. Não altera nenhum ficheiro do Galo V3 aprovado.

Regeneração:
```sh
python tools/make-careto-textures.py
blender -b -t 7 --python tools/create-careto.py
python tools/export-careto-gltf.py /tmp/careto.glb godot/assets/careto
```
