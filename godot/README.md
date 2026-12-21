# Portugal Royale — Godot 4.8

Versão nativa em 3D, em desenvolvimento. A versão web anterior continua disponível na raiz do repositório; as alterações recentes do Galo são exclusivas do Godot.

## Abrir e jogar no Windows

1. Instala/abre o **Godot 4.8 Standard** (GDScript).
2. No gestor de projetos, clica em Importar e seleciona o ficheiro `godot/project.godot`.
3. Espera pela importação do GLB e das texturas; carrega em **F5**.
4. Seleciona o Galo de Barcelos (custo 2), depois clica na metade azul da arena para o colocar. O adversário controlado pelo computador coloca Galos vermelhos.

**Atalhos:** 1 seleciona a carta; Espaço pausa; R reinicia; Esc cancela uma seleção. Roda do rato faz zoom. No Laboratório do Galo podes rodar em qualquer direção, mudar a cor da fita, experimentar a marcha, o repouso e a bicada.

## Conteúdo da primeira fase

- Galo de Barcelos original, escultura real em GLB redesenhada a partir da ilustração da carta: peito mais volumoso, coração, crista, cauda, patas douradas e acabamento polido azul-negro. Fita de tecido no pescoço, com as pontas animadas; as patas são iguais nas duas equipas.
- Olhos, pupilas, pálpebras e sobrancelhas animados de forma independente. Bico, barbela, crista, cabeça, asas, respiração do corpo, cauda, pernas e tornozelos têm movimentos em tempo real. Rotação 360° contínua; nenhuma folha de sprites utilizada pelo Godot.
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
O teste verifica importação GLB, articulações corporais e faciais, cor das três peças da fita, piscar, direção do olhar, marcha, bicada, bico e asas, rotatividade, retrato da carta, colocação, energia, torres, regras de travessia das pontes, dano e reinício.
O modo headless não valida o aspeto renderizado pelo GPU; recomenda-se abrir o laboratório no PC antes de iniciar os próximos personagens.

## Regenerar a escultura

O modelo GLB está versionado em `assets/galo.glb`. A partir da raiz do repositório, o script fonte Blender gera a malha:
```bash
blender -b --python tools/create-galo-3d.py -- --preview
```
A opção `--preview` também renderiza cinco vistas de estudo em Blender. As [vistas do novo modelo](../docs/previews/galo-portrait.jpg) são renderizações do modelo 3D, não da ilustração. Para as folhas da versão web anterior, usar `tools/render-galo-hd.py` e `tools/pack-galo-hd.py`.
