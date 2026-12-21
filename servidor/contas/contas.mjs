// Contas do Portugal Royale: entrar com Google ou Apple, perfil editável, progresso e classificação.
// De cada pessoa guarda só o número que a Google ou a Apple dão à conta. Nem o email nem o nome verdadeiro.
import { createHash, randomBytes } from 'node:crypto';
const E = process.env, BD = E.DATABASE_URL, SQL = E.SQL_URL || 'https://' + new URL(BD).hostname.replace(/^[^.]+/, 'api') + '/sql', ORIG = (E.ORIGENS || '').split(',');
const QUEM = {
  google: { id: E.GOOGLE_ID, iss: ['https://accounts.google.com', 'accounts.google.com'], url: E.GOOGLE_CHAVES || 'https://www.googleapis.com/oauth2/v3/certs' },
  apple: { id: E.APPLE_ID, iss: ['https://appleid.apple.com'], url: 'https://appleid.apple.com/auth/keys' },
};
const AV = 'galo careto besteiro andorinha gaiteiro touro moura lobo padeira gigantone coca dama trasgo pauliteiro adamastor cabrito'.split(' '), COR = 'azul vermelho verde amarelo roxo laranja'.split(' ');
const num = (v, a, b) => Math.min(b, Math.max(a, Math.trunc(+v) || 0)), sha = t => createHash('sha256').update(t).digest('hex');
async function q(query, ...params) {
  const r = await fetch(SQL, { method: 'POST', headers: { 'Neon-Connection-String': BD, 'Neon-Raw-Text-Output': 'false', 'Neon-Array-Mode': 'false', 'Content-Type': 'application/json' }, body: JSON.stringify({ query, params }) }), j = await r.json();
  if (!r.ok) throw Error('bd: ' + j.message); return j.rows;
}
class Nao extends Error { constructor(c, t) { super(t); this.c = c; } }

// ---------- Textos que os outros veem ----------
const MAUS = /pnenyu|chgn|sbqn|zreqn|pnoenb|cnaryrveb|cvebpn|ohprgn|cbeen|shpx|fuvg|avtt|uvgyre|anmv|pnoebrf|ivnqb/, TROCA = { 0: 'o', 1: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't', 8: 'b', '@': 'a', $: 's' };
function texto(t, n) {
  t = String(t ?? '').replace(/[\p{C}<>]/gu, '').replace(/\s+/g, ' ').trim().slice(0, n);
  const s = t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[0134578@$]/g, c => TROCA[c]).replace(/[^a-z]/g, '').replace(/[a-z]/g, c => String.fromCharCode((c.charCodeAt(0) - 84) % 26 + 97));
  return MAUS.test(s) ? '' : t;
}

// ---------- Confirmar com a Google ou a Apple ----------
const chaves = {};
async function chave(p, kid) {
  let c = chaves[p]; if (!c || Date.now() - c.t > 36e5 || !c.k[kid] && Date.now() - c.t > 3e4) { const r = await fetch(QUEM[p].url); c = chaves[p] = { t: Date.now(), k: Object.fromEntries((await r.json()).keys.map(k => [k.kid, k])) }; }
  if (!c.k[kid]) throw new Nao(401, 'assinatura'); return crypto.subtle.importKey('jwk', c.k[kid], { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
}
async function confirma(p, jwt) {
  const P = QUEM[p]; if (!P?.id) throw new Nao(400, 'indisponivel'); const [a, b, s] = String(jwt).split('.'); let h, d; try { h = JSON.parse(Buffer.from(a, 'base64url')); d = JSON.parse(Buffer.from(b, 'base64url')); } catch { throw new Nao(401, 'formato'); }
  if (h.alg !== 'RS256' || !s || !await crypto.subtle.verify('RSASSA-PKCS1-v1_5', await chave(p, h.kid), Buffer.from(s, 'base64url'), Buffer.from(a + '.' + b))) throw new Nao(401, 'assinatura');
  const t = Date.now() / 1000; if (!P.iss.includes(d.iss) || d.aud !== P.id || !(d.exp > t - 30) || d.iat > t + 300 || !d.sub) throw new Nao(401, 'bilhete'); return String(d.sub);
}

// ---------- Jogadores ----------
const PUB = "id, nome, avatar, cor, r, j, v, o, c, t", POS = '(select count(*) + 1 from jogador b where b.j > 0 and b.r > a.r)::int pos';
const perfil = async (id, dados) => (await q(`select ${PUB}, frase, google is not null g, apple is not null a, extract(epoch from criado)::int criado, ${POS}${dados ? ', dados' : ''} from jogador a where id = $1`, id))[0];
async function dono(req) {
  const t = (req.headers.get('authorization') || '').replace(/^Bearer /, ''); if (t.length < 40) throw new Nao(401, 'sessao');
  const [s] = await q("update sessao set vista = now() where h = $1 and vista > now() - interval '200 days' returning jogador", sha(t)); if (!s) throw new Nao(401, 'sessao'); return { id: s.jogador, h: sha(t) };
}
const deDados = d => { const s = JSON.stringify(d ?? null); if (!d || typeof d !== 'object' || Array.isArray(d) || s.length > 6000) throw new Nao(400, 'dados'); return { s, c: num(d.tv, 0, 9999), t: [3, 7, 11].filter(i => d.camp?.[i] > 0).length }; };
const OPS = {
  async entrar(m, req) {
    const p = m.google ? 'google' : 'apple', sub = await confirma(p, m[p]); let eu = null; try { eu = await dono(req); } catch { }
    let [g] = await q(`select id from jogador where ${p} = $1`, sub), novo = 0;
    if (!g && eu) { [g] = await q(`update jogador set ${p} = $2 where id = $1 and ${p} is null returning id`, eu.id, sub); if (!g) throw new Nao(409, 'outra conta'); } // junta a segunda forma de entrar ao mesmo perfil
    if (!g) {
      const a = m.antes || {}, j = num(a.j, 0, 5000), r = Math.min(num(a.r, 0, 600), 60 * j), v = num(a.v, 0, j), d = a.dados ? deDados(a.dados) : { s: null, c: 0, t: 0 };
      [g] = await q(`insert into jogador (id, ${p}, nome, r, j, v, o, c, t, dados) values ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::jsonb) on conflict (${p}) do update set visto = now() returning id`, 'v' + randomBytes(8).toString('hex').slice(0, 15), sub, texto(a.nome, 14) || 'Jogador', r, j, v, num(a.o, 0, v), d.c, d.t, d.s); novo = 1;
    }
    const s = randomBytes(32).toString('base64url'); await q('insert into sessao (h, jogador) values ($1, $2)', sha(s), g.id); await q('delete from sessao where h in (select h from sessao where jogador = $1 order by vista desc offset 12)', g.id);
    return { s, novo, p: await perfil(g.id, 1) };
  },
  async eu(m, req) { const { id } = await dono(req); await q('update jogador set visto = now() where id = $1', id); return { p: await perfil(id, 1) }; },
  async perfil(m, req) {
    const { id } = await dono(req), nome = texto(m.nome, 14), frase = texto(m.frase, 40); if (!nome) throw new Nao(400, 'nome'); if (m.frase && !frase) throw new Nao(400, 'frase');
    await q('update jogador set nome = $2, avatar = $3, cor = $4, frase = $5 where id = $1', id, nome, AV.includes(m.avatar) ? m.avatar : 'galo', COR.includes(m.cor) ? m.cor : 'azul', frase); tab = null; return { p: await perfil(id) };
  },
  async guarda(m, req) { const { id } = await dono(req), d = deDados(m.dados); await q("update jogador set dados = $2::jsonb, c = $3, t = $4 where id = $1 and coalesce((dados->>'ts')::numeric, 0) <= coalesce(($2::jsonb->>'ts')::numeric, 0)", id, d.s, d.c, d.t); return { ok: 1 }; },
  async jogo(m, req) { // resultados: cada um tem um código e só conta uma vez
    const { id } = await dono(req), l = (Array.isArray(m.l) ? m.l : []).slice(0, 15), f = ritmo('j' + id, 45, 36e5, l.length);
    if (f) for (const x of l) { const w = x?.w === 1 ? 1 : 0, o = x?.o ? 1 : 0; if (!/^[a-z0-9]{6,14}$/.test(x?.i)) continue; await q('update jogador set r = least(5000, greatest(0, r + $3)), j = j + 1, v = v + $4, o = o + $5, ult = (ult || $2::text)[greatest(1, cardinality(ult) - 38):] where id = $1 and not ($2::text = any(ult))', id, x.i, o ? num(x.d, -60, 60) : num(x.d, -32, 38), w, w && o); }
    tab = null; return { p: await perfil(id), cheio: f ? 0 : 1 };
  },
  async ver(m) { const p = await perfil(String(m.id)); if (!p) throw new Nao(404, 'ninguem'); const { g, a, ...r } = p; return { p: r }; },
  async tabela() { if (!tab || Date.now() - tab.t > 8000) tab = { t: Date.now(), l: await q(`select ${PUB} from jogador where j > 0 order by r desc, v desc, j limit 100`) }; return { l: tab.l }; },
  async sair(m, req) { const { h } = await dono(req); await q('delete from sessao where h = $1', h); return { ok: 1 }; },
  async apagar(m, req) { const { id } = await dono(req); await q('delete from jogador where id = $1', id); tab = null; return { ok: 1 }; },
};
let tab = null; const RT = new Map();
function ritmo(k, max, ms, n = 1) { const t = Date.now(), a = RT.get(k); if (!a || t > a.f) { RT.set(k, { n, f: t + ms }); if (RT.size > 5000) for (const [i, v] of RT) if (t > v.f) RT.delete(i); return n <= max; } if (a.n + n > max) return false; a.n += n; return true; }

export default {
  async fetch(req) {
    const o = req.headers.get('origin') || '', H = { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', Vary: 'Origin', ...(ORIG.includes(o) ? { 'Access-Control-Allow-Origin': o, 'Access-Control-Allow-Headers': 'authorization, content-type', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Max-Age': '86400' } : {}) }, diz = (c, x) => new Response(c === 204 ? null : JSON.stringify(x), { status: c, headers: H });
    if (req.method === 'OPTIONS') return diz(204); if (req.method === 'GET') return diz(200, { jogo: 'Portugal Royale', google: !!E.GOOGLE_ID, apple: !!E.APPLE_ID }); if (req.method !== 'POST' || !ORIG.includes(o)) return diz(403, { erro: 'origem' });
    try {
      const b = await req.text(); if (b.length > 12000) throw new Nao(413, 'tamanho'); let m; try { m = JSON.parse(b); } catch { throw new Nao(400, 'formato'); } if (!m || !Object.hasOwn(OPS, m.op)) throw new Nao(400, 'pedido');
      const ip = (req.headers.get('x-forwarded-for') || '').split(',')[0]; if (!ritmo('i' + ip, 240, 6e4) || m.op === 'entrar' && !ritmo('e' + ip, 20, 6e4)) throw new Nao(429, 'devagar'); return diz(200, await OPS[m.op](m, req));
    } catch (e) { if (e instanceof Nao) return diz(e.c, { erro: e.message }); console.error(e); return diz(500, { erro: 'servidor' }); }
  },
};
