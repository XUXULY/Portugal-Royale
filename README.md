# Portugal Royale — desenvolvimento independente

Jogo de estratégia e duelo de torres inspirado no folclore português. Esta cópia de desenvolvimento parte da pasta Portugal-Royale do projeto [Jardim-Magico](https://github.com/hunderburn39-beep/Jardim-Magico/tree/main/Portugal-Royale). O primeiro commit conserva os ficheiros importados.

## Godot 4.8 — nova versão 3D

A migração para Godot está em [godot/README.md](godot/README.md). Abre `godot/project.godot` no Godot **4.8** e carrega em F6/F5 para testar. O projeto nativo é independente da publicação web existente.

## Iniciar a versão web anterior localmente

1. Na raiz, executar `python3 -m http.server 8000`.
2. Abrir http://localhost:8000 no browser. A campanha e as batalhas contra o computador não precisam do servidor.
3. Para testar as salas locais, noutra consola, executar `cd servidor && npm ci && npm start`. O servidor usa a porta 8787; o cliente tenta ligar quando servido por localhost ou 127.0.0.1.

## Serviços online

A configuração está em `config.js`. Os serviços originais de produção não são contactados pela cópia. Para ativar o modo online numa publicação independente, configurar o novo servidor WebSocket, as origens permitidas e, se necessário, o serviço de contas e respetivos identificadores OAuth. Nenhuma base de dados, sessão ou credencial de produção foi copiada. Os dados locais do browser têm um prefixo separado.

## Arte e personagens

- `assets/concepts/`: propostas gráficas para aprovação, não modelos 3D finais.
- `docs/personagens.md`: inventário de personagens e plano de renovação.
- `index.html`: contém regras, modelos 3D articulados, versões 2D e animações existentes; os parâmetros de combate continuam intactos.
- `servidor/`: código de salas e contas importado. Não foi publicado.

As imagens de conceito não serão introduzidas no combate como substituto de modelos animados. Os modelos serão refeitos por personagem, após aprovação visual e testes.
