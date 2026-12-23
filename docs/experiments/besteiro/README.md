# Besteiro — protótipo 3D para revisão | DockBit Games

Carta de referência aprovada: `Cartas/Besteiro.png`, na branch main. Este é um modelo tridimensional original, construído em Blender 4.3.2 com malhas e materiais PBR (não é uma reconstrução gerada automaticamente da carta). O objetivo é aproximar-se da ilustração, com proporções cartoonescas. O rosto, cabelo, vestuário e pormenores são interpretações modeladas, não correspondem exatamente à imagem e ainda precisam de aprovação visual.

- Ficheiro editável: **Besteiro.blend** (texturas incorporadas; clips nas pistas NLA, ativar apenas a desejada).
- Ficheiro de importação: [Besteiro.glb](../../../unity/Assets/DockBit/Models/besteiro/Besteiro.glb), glTF 2.0 com 4 clips articulados, 5 imagens de normal incorporadas, 23 materiais; aproximadamente 178 mil triângulos. É um protótipo de alta resolução, não um modelo otimizado para o jogo final.
- Túnica, ombros e fita do capacete partilham o material `BesteiroTeamTextile`; azul por defeito, vermelho alternativo. O resto mantém-se.
- Avança em -Z (coordenadas glTF), altura aproximada 2,1 m. Os passos são in-place; as velocidades de teste de caminhada/corrida são 1,1/2,0 m/s. A animação de ataque é uma pose de mira com recuo e projétil ilustrativo; a lógica de dano/recarga pertence à futura implementação do jogo.
- Os clips são animação de hierarquia de nós articulados, não um avatar humanoide retargetable. A túnica acompanha aproximativamente as ancas; ainda não é uma simulação de tecido completa.
- Capturas renderizadas por CPU a partir da reimportação do GLB em Blender: [frente azul](azul-frente.png), [costas](azul-costas.png), [perfil vermelho](vermelho-perfil.png), [corrida](corrida.png), [ataque](ataque.png). Não são imagens de conceito nem capturas do Unity.

## Unity

Abrir a branch `unity/migration`, pasta `unity`, com Unity 6 e glTFast (já declarado nas dependências). O GLB pode ser importado diretamente. O menu **DockBit → Preparar Besteiro (protótipo)** tenta criar o prefab a partir do GLB e dos quatro clips importados. O controlador independente `BesteiroRig` permite amostrar cada clip e alternar a cor de equipa. Nenhum prefab aprovado, script do Galo/Careto ou cena existente foi modificado.

O editor Unity não estava disponível no ambiente de criação: este código e a importação Unity ainda têm de ser testados dentro do editor. Não foram efetuadas medições de desempenho Web/Android/Windows.

## Validação do ficheiro

Executar da raiz do repositório: `python tools/besteiro/verify_besteiro.py` (Python com NumPy). Verifica a estrutura e os dados binários, os quatro clips, alternância das pernas, fecho dos ciclos, comprimentos dos segmentos, estabilidade das pernas durante o ataque e ligação dos dois punhos à besta. Não substitui a avaliação estética, nem valida todas as colisões entre malhas.

Regeneração: `blender -b --python tools/besteiro/create_besteiro.py` e `blender -b --python tools/besteiro/render_besteiro.py`. O gerador usa os mapas de normal do Careto já presentes no repositório, sem alterar esses ficheiros.
