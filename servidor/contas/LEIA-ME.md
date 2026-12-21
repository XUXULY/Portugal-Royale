# Contas do Portugal Royale

Programa que trata das contas (Google e Apple), dos perfis, do progresso e da classificação. Corre no Neon, no projeto `portugal-royale`, como função `contas`, ao lado da base de dados. Não tem palavras-passe: o Neon dá-lhe a ligação.

- `contas.mjs`: o programa. `esquema.sql`: as duas tabelas. `teste.mjs`: testes com uma base de dados em memória (`npm i @electric-sql/pglite jose` e `node teste.mjs`).
- A função no Neon é só um carregador: vai buscar `contas.mjs` a um commit certo deste repositório (configuração `COD`) e só o corre se o SHA-256 for igual ao da configuração `SHA`. Para atualizar, muda-se o ficheiro, faz-se commit e mudam-se `COD` e `SHA`.
- `GOOGLE_ID` e `APPLE_ID` são os identificadores públicos de cada forma de entrar. Sem eles, essa forma fica desligada. `ORIGENS` são os sites autorizados.

De cada pessoa guarda-se apenas o número que a Google ou a Apple dão à conta, o nome e o aspeto que ela escolheu, o progresso e os pontos. Nem o email nem o nome verdadeiro. Apagar a conta no jogo apaga tudo.
