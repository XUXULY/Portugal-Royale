# Portugal Royale — Godot 4.8

Versão nativa em 3D, em desenvolvimento. A versão web anterior continua disponível na raiz do repositório; as alterações recentes do Galo são exclusivas do Godot.

## Abrir e jogar no Windows

1. Instala/abre o **Godot 4.8 Standard** (GDScript).
2. No gestor de projetos, clica em Importar e seleciona o ficheiro `godot/project.godot`.
3. Espera pela importação do GLB e das texturas; carrega em **F5**.
4. Seleciona o Galo de Barcelos (custo 2), depois clica na metade azul da arena para o colocar. O adversário controlado pelo computador coloca Galos vermelhos.

**Atalhos:** 1 seleciona a carta; Espaço pausa; R reinicia; Esc cancela uma seleção. Roda do rato faz zoom. No Laboratório do Galo podes rodar em qualquer direção, mudar a cor da fita, experimentar a marcha, o repouso e a bicada.

## Conteúdo da primeira fase

- Galo de Barcelos, revisão 10: escultura cartoon de alta definição baseada na carta, peito e dorso arredondados, crista contínua encaixada no crânio e solidária com a cabeça, cauda de penas curvas, asas com relevos de penas, patas douradas com dedos arredondados. Preto brilhante e ornamentos de Barcelos; acabamento de porcelana, não uma estátua.
- Olhos encaixados com abertura amendoada, íris âmbar radial e movimento das pupilas, pálpebras e sobrancelhas. Bico, barbela, pescoço, asas, respiração, cauda, pernas, tornozelos e dedos animados. Lenço de tecido com dobras, nó, pontas animadas, UV, albedo e mapa normal de tecido; apenas a cor do lenço muda entre equipas. Rotação 360° contínua, sem sprites.
- A ilustração original já aparece na carta de colocação. A malha conserva a geometria detalhada, sem simplificação automática nesta fase; é necessário medir desempenho antes de aumentar o número de tropas.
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
O modo headless não valida o aspeto renderizado pelo GPU. A revisão 10 foi importada e testada automaticamente no Godot 4.8. O restante modelo foi aprovado pelo utilizador, faltando validar visualmente as patas. O laboratório abre numa vista de três quartos, em repouso, com iluminação equilibrada para evitar a sobre-exposição. O botão **Guardar captura do Godot** guarda a imagem real do viewport (não um render de Blender) e abre a pasta. Pode também executar, a partir da raiz:
```bash
godot --path godot --rendering-method gl_compatibility --script res://tests/capture_galo.gd
```
O script guarda quinze capturas reais (incluindo pormenores de crista, corpo, lenço, bico, pálpebras, piscar, patas e cauda) em `user://galo-captures` e recusa produzir imagens no modo headless. O workflow `godot-galo-captures.yml` foi preparado para testar e gerar as mesmas capturas com o Godot 4.8 no GitHub Actions, usando um ecrã virtual. A produção dos artefactos depende da execução bem-sucedida do workflow.

## Regenerar a escultura

O modelo GLB está versionado em `assets/galo.glb`. A partir da raiz do repositório, o script fonte Blender gera a malha:
```bash
python tools/make-galo-materials.py
blender -b --python tools/create-galo-3d.py
```
O jogo aplica os mapas PBR no Godot; uma pré-visualização do Blender não representa integralmente os materiais do motor. As únicas capturas de validação são as produzidas pelo laboratório do Godot. As antigas vistas em `docs/previews/` pertencem à revisão 5 e são apenas estudos históricos. Para as folhas da versão web anterior, usar `tools/render-galo-hd.py` e `tools/pack-galo-hd.py`.


## Revisão 8 — acabamento

- A imagem da carta é a referência de estilo cartoon e a ilustração permanece inalterada.
- Mapas separados para porcelana dielétrica, esmalte pintado das asas, íris texturizadas e tecido entrançado; a fita não tem verniz nem metal.
- Geometria do crânio com cavidades dos olhos, crista enraizada, narinas modeladas, bainhas do lenço, cinco penas maiores da cauda, pés articulados.
- Testes: 42 superfícies com mapas de esmalte, duas asas com arte UV integrada, duas íris independentes, lenço mate, nove secções da ligação crista/crânio e 183 poses sem separação da crista; testes de combate aprovados.
- Capturas reais em [docs/godot-captures](../docs/godot-captures/). A aparência pode variar entre GPUs; a aprovação global do design pelo utilizador e o perfil de desempenho permanecem pendentes.


## Revisão 9 — pormenores da carta

- Bico de perfil afilado e mandíbula inferior independente, com narinas esculpidas.
- Pálpebras mais inclinadas e íris parcialmente cobertas, sem remover a animação de piscar.
- Patas robustas e arredondadas, dedos articulados e pose de repouso assimétrica.
- Cinco penas individuais em crescente, com flores e folhas sobre a malha.
- Corpo, lenço, ornamentos das asas, crista e mecânicas mantidos.
- Capturas do modelo executado no Godot 4.8: [docs/godot-captures](../docs/godot-captures/).


## Revisão 10 — patas contínuas

Cada parte dourada da pata é agora uma malha única, contínua (15 543 vértices), com canela mais robusta, dedos arredondados e transições suaves, sem unhas separadas. A deformação interpolada usa cinco alvos de forma (morph targets), acionados pelas mesmas articulações lógicas de tornozelo e dedos. Os dados geométricos aprovados de todas as primitivas fora das patas são preservados exatamente. O teste smoke verifica os alvos de deformação ativos na animação e as restantes regras do jogo. As capturas de pormenor de patas são geradas pelo Godot, através de:

```bash
godot --path godot --rendering-method gl_compatibility --script res://tests/capture_galo.gd -- /tmp/galo-captures --feet-only
```

Para regenerar sem permitir que a ordem dos vértices do crânio e bico (booleanas do Blender) se altere, conserva uma cópia do GLB aprovado (revisão 9, commit `a5c381b54451ea5388a7b5984251ad55f86e5804`) e, depois da geração, executa `python tools/preserve-galo-approved.py caminho/para/galo-v9.glb godot/assets/galo.glb`. O script valida a identidade da geometria não alterada.
