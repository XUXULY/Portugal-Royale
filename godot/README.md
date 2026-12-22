# Portugal Royale — Godot 4.8

Versão nativa em 3D, em desenvolvimento. A versão web anterior continua disponível na raiz do repositório; as alterações recentes do Galo são exclusivas do Godot.

## Abrir e jogar no Windows

1. Instala/abre o **Godot 4.8 Standard** (GDScript).
2. No gestor de projetos, clica em Importar e seleciona o ficheiro `godot/project.godot`.
3. Espera pela importação do GLB e das texturas; carrega em **F5**.
4. Seleciona o Galo de Barcelos (custo 2), depois clica na metade azul da arena para o colocar. O adversário controlado pelo computador coloca Galos vermelhos.

**Atalhos:** 1 seleciona a carta; Espaço pausa; R reinicia; Esc cancela uma seleção. Roda do rato faz zoom. No Laboratório do Galo podes rodar em qualquer direção, mudar a cor da fita, experimentar a marcha, o repouso e a bicada.

## Conteúdo da primeira fase

- Galo de Barcelos, revisão 7: anatomia de ave mais natural, peito e dorso alongados, crista contínua encaixada no crânio e solidária com a cabeça, cauda de penas curvas, asas com relevos de penas, canelas, dedos e garras. Preto brilhante e ornamentos de Barcelos; acabamento de porcelana, não uma estátua.
- Olhos encaixados com abertura amendoada, íris âmbar radial e movimento das pupilas, pálpebras e sobrancelhas. Bico, barbela, pescoço, asas, respiração, cauda, pernas, tornozelos e dedos animados. Lenço de tecido com dobras, nó, pontas animadas, UV, albedo e mapa normal de tecido; apenas a cor do lenço muda entre equipas. Rotação 360° contínua, sem sprites.
- A ilustração original já aparece na carta de colocação. A geometria tem níveis de detalhe gerados pelo importador do Godot; é necessário validar o desempenho em hardware real.
- Arena 3D com pontes, rio, castelos e torres protótipo; duas equipas, IA local, energia, duração, pontuação, reinício e vitória.
- Estatísticas mantidas: 600 de vida, 90 de dano, 2 de custo, 2 casas/segundo, 1 golpe/segundo.
- Logótipo do projeto mantido.

Ainda não é uma conversão integral: restantes personagens/cartas, campanha, progressão, perfis, multiplayer, efeitos, som e acabamento da arena continuam por migrar. Os modelos de torres e cenário são provisórios, para testar as tropas. O projeto usa o renderizador Compatibility para suportar computadores modestos e permitir uma futura exportação para Web.

## Exportação

O ficheiro `export_presets.cfg` contém perfis Windows Desktop e Web. Instala as **export templates da versão 4.8** (Editor > Manage Export Templates) e exporta através de Project > Export. O projeto é executável no editor sem precisar de templates.

Este ambiente tem o editor 4.8 mas não as templates de exportação. Por isso não são fornecidos executáveis Windows ou build Web compilados. O teste Web antigo permanece independente e público.

## Testes

No diretório `godot`:
```bash
godot --headless --editor --import
godot --headless --script res://tests/smoke.gd
```
O teste verifica nove secções de contacto crista/crânio e 183 poses sem separação, importação GLB, articulações corporais e faciais, cor das três peças da fita, piscar, direção do olhar, marcha, bicada, bico e asas, rotatividade, retrato da carta, colocação, energia, torres, regras de travessia das pontes, dano e reinício.
O modo headless não valida o aspeto renderizado pelo GPU. A revisão 6 foi importada e testada automaticamente no editor Godot 4.8, mas ainda carece da aprovação visual da execução gráfica. O laboratório abre numa vista de três quartos, em repouso, com iluminação equilibrada para evitar a sobre-exposição. O botão **Guardar captura do Godot** guarda a imagem real do viewport (não um render de Blender) e abre a pasta. Pode também executar, a partir da raiz:
```bash
godot --path godot --rendering-method gl_compatibility --script res://tests/capture_galo.gd
```
O script guarda oito capturas reais (três de detalhe da crista) em `user://galo-captures` e recusa produzir imagens no modo headless. O workflow `godot-galo-captures.yml` foi preparado para testar e gerar as mesmas capturas com o Godot 4.8 no GitHub Actions, usando um ecrã virtual. A produção dos artefactos depende da execução bem-sucedida do workflow.

## Regenerar a escultura

O modelo GLB está versionado em `assets/galo.glb`. A partir da raiz do repositório, o script fonte Blender gera a malha:
```bash
python tools/make-fabric-material.py
blender -b --python tools/create-galo-3d.py -- --preview
```
A opção `--preview` também renderiza cinco vistas de estudo offline em Blender, **que não são capturas do Godot e não validam a iluminação no jogo**. As antigas vistas em `docs/previews/` pertencem à revisão 5 e são apenas estudos históricos. Para as folhas da versão web anterior, usar `tools/render-galo-hd.py` e `tools/pack-galo-hd.py`.
