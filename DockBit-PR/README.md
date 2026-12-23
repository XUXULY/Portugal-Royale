# DockBit-PR — arquivo dos personagens aprovados

**DockBit Games · Portugal Royale · aprovação: 23/12/2026**

- Galo de Barcelos V3 — modelo, equipa azul/vermelha, movimento, bicada, piscar e física do lenço.
- Careto de Podence — equipas azul/vermelha (incluindo as máscaras), caminhada, corrida, ataque, franjas e chocalhos.

Cópia dos ficheiros originais do [checkpoint aprovado](https://github.com/XUXULY/Portugal-Royale/tree/c61f6840fc6b41bb7755bcdf27215f28db1bf04a), sem alteração dos modelos. A branch `approved/galo-caretos` mantém o projeto experimental completo. O arquivo não é uma nova versão do jogo ou uma escolha de motor.

## Modelos independentes do motor

- [Galo de Barcelos](godot/assets/galo-360/galo-360.gltf)
- [Careto](godot/assets/careto/careto.gltf)

Manter os ficheiros `.gltf`, `.bin` e as texturas `.png` dentro da respetiva pasta. As malhas, materiais e texturas são a base para uma futura importação no Godot ou Unity. As versões aprovadas usam lógica de animação, cor de equipa e física em scripts Godot; é necessário adaptar essa lógica caso seja escolhido outro motor. Não são animações todas pré-gravadas dentro dos glTF.

## Fontes, referências e testes

- `godot/scripts`: código original para animações, cores de equipa, tecido e restantes movimentos secundários.
- `godot/tests`: testes e capturas originais.
- `tools`: código de geração de modelos e materiais para Blender/Python.
- `docs/experiments`: conceitos, referências 360° e documentação de desenvolvimento. As capturas antigas do Galo nessa pasta são históricas, não representam a física final. As capturas dos testes finais estão nos runs abaixo.
- A estrutura relativa original foi preservada nesta cópia seletiva; para executar o laboratório completo com o projeto, abrir o checkpoint aprovado, não este arquivo isolado.

## Validação

Os workflows do commit aprovado concluíram com sucesso:
- [Galo — Godot](https://github.com/XUXULY/Portugal-Royale/actions/runs/51423774823)
- [Careto — Godot](https://github.com/XUXULY/Portugal-Royale/actions/runs/51423774817)

A qualidade visual e animações estão aprovadas. A otimização das malhas e o desempenho com várias unidades em combate, em Web, Android e Windows, ainda devem ser medidos. A decisão Godot/Unity está em aberto.
