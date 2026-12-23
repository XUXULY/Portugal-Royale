# Portugal Royale — DockBit Games | laboratório Unity

Primeira migração dos modelos **Galo de Barcelos V3** e **Careto de Podence** para Unity 6 LTS / URP. Não inclui a arena nem o jogo completo. Os modelos, binários, mapas de textura e iluminação são cópias byte a byte do checkpoint aprovado; o Godot e `DockBit-PR/` não são alterados.

## Abrir e testar

1. No Unity Hub, instalar **Unity 6.0 LTS 6000.0.60f1** (ou um patch LTS compatível). Para futuras builds, instalar Web Build Support e Android Build Support (SDK/NDK/OpenJDK); para Windows, Windows Build Support.
2. Descarregar/clonar a branch `unity/migration` do Portugal-Royale. Adicionar a pasta **unity** ao Unity Hub e abrir o projeto; aguardar a resolução dos pacotes URP 17.0.4 e Unity glTFast 6.10.3.
3. No menu superior **DockBit → Preparar laboratório aprovado**, gerar os prefabs, os materiais e a cena. A importação usa os glTF originais, sem converter para sprites ou recalcular a geometria.
4. Carregar em **Play**. Selecione Galo ou Careto, azul/vermelho, repouso, caminhada, corrida (Careto) e ataque. Use a rotação e a opção de pausa. O Galo não tem uma animação de corrida distinta — conserva a marcha aprovada.
5. O botão **Validar personagens** executa um teste de fumo local em ambos os prefabs, equipas e orientações, com movimento, ataque e física. Inspecionar também a consola e a qualidade visual de cada ângulo.

Os prefabs gerados ficam em `Assets/DockBit/Generated`, assim como a cena `CharacterLab.unity`. A pasta é gerada localmente para não partilhar identificadores/ficheiros dependentes da importação. O menu inclui essa cena na lista de build. Para testar no browser, abrir Build Profiles, selecionar Web e fazer Build And Run.

## Implementação

- Os modelos glTF 2.0 e respetivos mapas foram conservados. O importador glTFast 6.10.3 faz a conversão de coordenadas (reflexão de X); o código respeita essa convenção. O Galo mantém as superfícies PBR de porcelana importadas e os morph targets. O lenço e olhos têm materiais URP próprios; o Careto usa mapas de albedo/normal e cores de equipa.
- **Careto:** as trajectórias de repouso, marcha, corrida, ataque e derrota são amostras das poses reais aprovadas em Godot (240 Hz; interpolação de posições, escalas e quatérnios). Não são movimentos inventados nem uma captura de vídeo. A velocidade nominal é 2,3 casas/s, o período de corrida é 0,4967 s e o ataque dura 0,8 s com contacto em 0,36 s. As franjas, fitas, chocalhos e borla recebem uma resposta dinâmica em C#.
- **Galo:** o controlador C# traduz as fórmulas originais de respiração, marcha, bicada, pupila, piscar, tornozelo e dedos. Física do lenço: 90 partículas em dois panos, malhas de skinning originais, campos de distância extraídos da cerâmica, gravidade, inércia, tethers, colisões e autocontacto aproximado. Pesos de pele normalizados após a quantização de Godot. A renderização é URP; materiais e iluminação devem ser revistos no editor.
- A geometria de referência é de alta definição; ainda não foi simplificada para o jogo final.

## Validação e limites

A origem aprovada foi testada em Godot 4.8: `verify_careto_gait.gd`, `verify_careto_attack.gd`, `verify_galo_cloth.gd`, todos com saída 0. O validador Python `python Tools/verify_data.py` confirma os glTF, dependências, morph targets, as amostras, ciclos, volumes de colisão e pesos de cada vértice do lenço. **O editor Unity não estava instalado no ambiente que preparou esta migração. Não houve compilação, execução, capturas Unity ou desempenho medido em Web/Android/Windows.** O laboratório e o teste de fumo acima devem ser executados antes de considerar a migração visualmente validada.

Para regenerar os dados (a partir do projeto Godot exatamente no checkpoint aprovado):

```sh
godot --headless --path godot --script /caminho/Portugal-Royale/unity/Tools/export-approved.gd -- /caminho/Portugal-Royale/unity/Assets/DockBit/Data
```

O exportador produz binários brutos; compactar os três `.bytes` com gzip antes de usar no Unity. O arquivo original dos personagens está em `DockBit-PR` e na branch `approved/galo-caretos`.
