# Careto de Podence — primeira versão 3D

Aprovadas as formas do conceito e as cores por equipa, com a máscara a acompanhar a cor da equipa. O Careto deriva da tradição transmontana de franjas de lã e máscara de nariz pontiagudo. A fita, as franjas predominantes e a máscara mudam de azul para vermelho; as franjas amarelas e verdes, as botas, o pau de madeira e os quatro chocalhos conservam o material original. A figura é uma escultura original, **uma aproximação tridimensional da ilustração**, não uma reconstrução fotogramétrica ou um render da imagem gerada.

- [Conceito inicial aprovado](concept.jpg) e [referência 360°](turnaround.jpg), ilustrações de referência e não capturas do modelo.
- Malha real de lã entrançada, máscara de espessura definida e aberturas recortadas, olhos separados, botas e fivelas, quatro chocalhos ocos com badalos articulados.
- Rig articulado de 27 nós, marcha/corrida, repouso, ataque de pau e pose de derrota; controlo contínuo de orientação. Franjas agrupadas por secção anatómica recebem deformação de mola amortecida em tempo real com raízes fixas e pontas livres. Chocalhos, badalos e borla do gorro têm pêndulos independentes. Esta é física aproximada para jogo, não colisão de todos os fios de lã.
- Valores preservados da versão Web: 3 Caretos por carta, custo 3, 255 pontos de vida por unidade, 80 de dano, intervalo 1 s, 2,3 casas/s, alcance .4.
- O laboratório de Godot 4.8 é independente da arena atual; a integração definitiva da carta e o teste de desempenho mobile ficam para depois de aprovação visual. Godot gera LODs no processo de importação; a malha de referência tem alta resolução.

## Revisão de marcha

Cadeias de cinemática inversa de dois segmentos, com joelhos para a frente e tornozelos independentes. O ciclo alterna as pernas com um desfasamento de meio ciclo e 60% de apoio em cada pé. A altura do tornozelo é calculada a partir dos vértices reais da sola; calcanhar e ponta rolam sem atravessar o chão. A passada acompanha os 2,3 m/s de deslocação do modelo à velocidade normal; os pés planos ficam fixos em coordenadas globais durante o apoio em linha reta. Não se trata ainda de IK adaptativa a terreno irregular.

`verify_careto_gait.gd` testa quatro orientações, dois ciclos inteiros por orientação, contacto, deslize da bota plana, altura da perna em balanço, flexão do joelho e apoios em repouso/ataque.

## Abrir e testar

```sh
godot --path godot res://scenes/careto-lab.tscn
godot --headless --path godot --script res://tests/capture_careto.gd -- --verify-only
godot --headless --path godot --script res://tests/verify_careto_gait.gd
godot --path godot --script res://tests/capture_careto_gait.gd -- /caminho/dos/fotogramas
godot --path godot --script res://tests/capture_careto.gd -- /caminho/das/capturas
```

O workflow gera capturas gráficas reais em oito orientações para ambas as equipas, marcha, ataque e seis unidades vistas de cima. Não altera nenhum ficheiro do Galo V3 aprovado.

Regeneração:
```sh
python tools/make-careto-textures.py
blender -b -t 7 --python tools/create-careto.py
python tools/export-careto-gltf.py /tmp/careto.glb godot/assets/careto
```
