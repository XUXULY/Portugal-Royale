create table if not exists jogador (
  id text primary key,
  google text unique,
  apple text unique,
  nome text not null default 'Jogador',
  avatar text not null default 'galo',
  cor text not null default 'azul',
  frase text not null default '',
  r int not null default 0, j int not null default 0, v int not null default 0, o int not null default 0, c int not null default 0, t int not null default 0,
  ult text[] not null default '{}',
  dados jsonb,
  criado timestamptz not null default now(),
  visto timestamptz not null default now()
);
create index if not exists jogador_pontos on jogador (r desc) where j > 0;
create table if not exists sessao (
  h text primary key,
  jogador text not null references jogador on delete cascade,
  criada timestamptz not null default now(),
  vista timestamptz not null default now()
);
create index if not exists sessao_jogador on sessao (jogador);
