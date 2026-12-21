// Salas do Portugal Royale.
// Três formas de duas pessoas se verem: mesmo código de grupo; as duas no largo (livres ou à procura de batalha); ou um duelo entre as duas.
// Não guarda nada em disco. A classificação vive em memória e cada jogador traz de volta, assinadas, as linhas que conhece.
const http = require('http'), { createHash, createHmac, randomBytes } = require('crypto'), { WebSocketServer } = require('ws');
const PORTA = process.env.PORT || 8787, ORIGENS = (process.env.ORIGENS || '').split(',').map(s => s.trim()).filter(Boolean);
const MAX_SALAS = 400, MAX_SALA = 16, MAX_LIG = 500, MAX_IP = 24, MAX_MSG = 8192, MAX_ESTADO = 7000, MSG_S = 45, MAX_TAB = 500;
const CODIGO = /^[A-HJ-NP-Z2-9]{5}$/, ID = /^[\w-]{6,40}$/, salas = new Map(), ips = new Map(), gente = new Map(), tabela = new Map();
const CHAVE = process.env.CHAVE || process.env.RENDER_SERVICE_ID || randomBytes(16).toString('hex');
const LEVE = ['g', 'nm', 'st', 'pt', 'b', 'ch', 'ac', 'no'], PESO = ['s', 'c']; // o que se vê no largo · o que só interessa a quem está no duelo
const num = (v, m) => Math.min(m, Math.max(0, Math.floor(+v) || 0));
const linha = e => ({ n: String(e?.n ?? 'Jogador').slice(0, 14), r: num(e?.r, 5000), j: num(e?.j, 1e5), v: num(e?.v, 1e5), o: num(e?.o, 1e5), c: num(e?.c, 1e4), t: num(e?.t, 3) });
const assina = (i, e) => createHmac('sha256', CHAVE).update(i + JSON.stringify(linha(e))).digest('base64url').slice(0, 16);
const dono = s => 'v' + createHash('sha256').update('pr:' + s).digest('hex').slice(0, 15);
const manda = (p, o) => { if (p.ws.readyState === 1 && p.ws.bufferedAmount < 262144) p.ws.send(typeof o === 'string' ? o : JSON.stringify(o)); };
const todos = (l, o, menos) => { const t = JSON.stringify(o); for (const p of l) if (p !== menos) manda(p, t); };
const so = (d, campos) => { const o = {}; let n = 0; for (const c of campos) if (c in d && JSON.stringify(d[c] ?? null).length < 700) { o[c] = d[c]; n++; } return n ? o : null; };

const srv = http.createServer((q, r) => {
  r.setHeader('Access-Control-Allow-Origin', '*'); r.setHeader('Cache-Control', 'no-store'); r.setHeader('Content-Type', 'text/plain; charset=utf-8');
  if (q.method === 'GET' && (q.url === '/' || q.url.startsWith('/vivo'))) return r.end('Portugal Royale: salas a funcionar'); r.statusCode = 404; r.end('Nada aqui');
});
const wss = new WebSocketServer({ noServer: true, maxPayload: MAX_MSG, perMessageDeflate: false });
srv.on('upgrade', (q, s, h) => {
  const nao = c => { s.write(`HTTP/1.1 ${c} \r\nConnection: close\r\n\r\n`); s.destroy(); }; let u; try { u = new URL(q.url, 'http://x'); } catch { return nao(400); }
  if (u.pathname !== '/sala') return nao(404); if (ORIGENS.length && !ORIGENS.includes(q.headers.origin)) return nao(403);
  const g = u.searchParams.get('g') || '', id = u.searchParams.get('p') || '', eu = u.searchParams.get('u') || '', k = u.searchParams.get('k') || ''; if (!CODIGO.test(g) || !ID.test(id) || !ID.test(eu) || !ID.test(k)) return nao(400);
  const ip = String(q.headers['x-forwarded-for'] || q.socket.remoteAddress).split(',')[0].trim(); if ((ips.get(ip) || 0) >= MAX_IP) return nao(429); if (!salas.has(g) && salas.size >= MAX_SALAS || gente.size >= MAX_LIG) return nao(503);
  wss.handleUpgrade(q, s, h, ws => entra(ws, g, id, eu, k, ip));
});

// Relação entre duas pessoas de grupos diferentes: 0 não se veem · 1 as duas no largo · 2 em duelo uma com a outra
const nivel = (a, b) => a.e.vs === b.id && b.e.vs === a.id ? 2 : a.e.b && b.e.b ? 1 : 0, retrato = (p, n) => n > 1 ? p.e : so(p.e, LEVE) || {};
function reve(p) {
  for (const q of gente.values()) {
    if (q === p || q.g === p.g) continue; const n = nivel(p, q), a = p.rel.get(q.id) || 0; if (n === a) continue;
    if (n) { p.rel.set(q.id, n); q.rel.set(p.id, n); } else { p.rel.delete(q.id); q.rel.delete(p.id); }
    if (n > a) { manda(p, { f: q.id, u: q.u, v: 1, d: retrato(q, n) }); manda(q, { f: p.id, u: p.u, v: 1, d: retrato(p, n) }); } else if (!n) { manda(p, { x: q.id }); manda(q, { x: p.id }); }
  }
}
function espalha(p, d) { // passa as novidades de p a quem o vê
  const S = salas.get(p.g), peso = p.e.vs && PESO.some(c => c in d), leve = peso ? Object.fromEntries(Object.entries(d).filter(([c]) => !PESO.includes(c))) : d, dt = JSON.stringify({ f: p.id, u: p.u, d }), lt = peso ? JSON.stringify({ f: p.id, u: p.u, d: leve }) : dt, vazio = !Object.keys(leve).length;
  for (const q of S.p.values()) if (q !== p) { if (!peso || q.id === p.e.vs) manda(q, dt); else if (!vazio) manda(q, lt); }
  let l; for (const [i, n] of p.rel) { const q = gente.get(i); if (!q) continue; if (n > 1) manda(q, JSON.stringify({ f: p.id, u: p.u, v: 1, d })); else { l ??= so(d, LEVE) || 0; if (l) manda(q, { f: p.id, u: p.u, v: 1, d: l }); } }
}

// ---------- Classificação ----------
function poe(i, e) { const a = tabela.get(i); if (a && JSON.stringify(a) === JSON.stringify(e)) return 0; tabela.set(i, e); if (tabela.size > MAX_TAB) { const f = [...tabela].sort((x, y) => x[1].r - y[1].r || x[1].j - y[1].j)[0][0]; tabela.delete(f); if (f === i) return 0; } return 1; }
const comSelo = l => l.map(([i, e]) => [i, e, assina(i, e)]);
function minha(p, e) { // cada um só mexe na sua linha, e só o que cabe nas partidas que jogou
  if (!p.dono) return; e = linha(e); const a = tabela.get(p.u); if (!e.j) return;
  if (a) { const n = e.j - a.j; if (n < 0 || n > 40) return manda(p, { r: comSelo([[p.u, a]]) }); e.r = Math.min(e.r, a.r + 60 * n); e.v = Math.min(e.v, a.v + n); } else { e.r = Math.min(e.r, 60 * e.j, 600); e.v = Math.min(e.v, e.j); }
  if (poe(p.u, e)) todos(gente.values(), { r: comSelo([[p.u, e]]) }); else manda(p, { r: comSelo([[p.u, tabela.get(p.u) || e]]) });
}
function trazidas(l) { const novo = []; for (const x of l.slice(0, 60)) { if (!Array.isArray(x) || !ID.test(x[0])) continue; const e = linha(x[1]), a = tabela.get(x[0]); if (a && a.j >= e.j || assina(x[0], e) !== x[2]) continue; if (poe(x[0], e)) novo.push([x[0], e]); } if (novo.length) todos(gente.values(), { r: comSelo(novo) }); }

let onT = 0, onN = -1; const quantos = () => { if (onT) return; onT = setTimeout(() => { onT = 0; if (gente.size === onN) return; onN = gente.size; todos(gente.values(), { o: onN }); }, 1500); };
function entra(ws, g, id, eu, k, ip) {
  let S = salas.get(g); if (!S) salas.set(g, S = { p: new Map() }); const velho = gente.get(id);
  if (velho && (velho.k !== k || velho.g !== g) || !velho && S.p.size >= MAX_SALA) { ws.close(velho ? 4003 : 4004); if (!S.p.size) salas.delete(g); return; } // lugar de outra pessoa, ou grupo cheio
  if (velho) { velho.troca = 1; velho.ws.terminate(); } ips.set(ip, (ips.get(ip) || 0) + 1);
  const p = { ws, id, g, k, u: eu, e: velho?.e || {}, rel: velho?.rel || new Map(), dono: 0, n: 0, t: Date.now(), vivo: 1 }; S.p.set(id, p); gente.set(id, p);
  manda(p, { l: [...S.p.values()].filter(q => q !== p).map(q => [q.id, q.u, q.e]), r: comSelo([...tabela].sort((a, b) => b[1].r - a[1].r).slice(0, 100)), o: gente.size });
  for (const [i, n] of p.rel) { const q = gente.get(i); if (q) manda(p, { f: i, u: q.u, v: 1, d: retrato(q, n) }); } if (!velho) todos(S.p.values(), { f: id, u: eu, d: p.e }, p); quantos();
  ws.on('pong', () => { p.vivo = 1; });
  ws.on('message', (b, bin) => {
    const a = Date.now(); p.vivo = 1; if (a - p.t > 1000) { p.t = a; p.n = 0; } if (++p.n > MSG_S) { if (p.n > MSG_S * 6) ws.close(4008); return; } if (bin || p.fora) return; let m; try { m = JSON.parse(b); } catch { return; } if (!m || typeof m !== 'object') return;
    if (typeof m.eu === 'string' && m.eu.length < 60) p.dono = dono(m.eu) === p.u ? 1 : 0;
    if (Array.isArray(m.r)) trazidas(m.r); if (m.m && typeof m.m === 'object') minha(p, m.m);
    if (m.d && typeof m.d === 'object' && !Array.isArray(m.d)) { const e = { ...p.e }, d = {}; for (const c of Object.keys(m.d).slice(0, 24)) { if (!/^[a-z]{1,3}$/.test(c)) continue; d[c] = m.d[c]; if (m.d[c] === null) delete e[c]; else e[c] = m.d[c]; } if (JSON.stringify(e).length > MAX_ESTADO) return; p.e = e; espalha(p, d); if ('b' in d || 'vs' in d) reve(p); }
  });
  const sai = () => { if (p.fora) return; p.fora = 1; const n = (ips.get(ip) || 1) - 1; n > 0 ? ips.set(ip, n) : ips.delete(ip); if (p.troca || gente.get(id) !== p) return; gente.delete(id); S.p.delete(id); for (const i of p.rel.keys()) { const q = gente.get(i); if (q) { q.rel.delete(id); manda(q, { x: id }); } } if (S.p.size) todos(S.p.values(), { x: id }); else salas.delete(g); quantos(); }; ws.on('close', sai); ws.on('error', () => ws.terminate());
}
setInterval(() => { for (const p of gente.values()) { if (!p.vivo) { p.ws.terminate(); continue; } p.vivo = 0; try { p.ws.ping(); } catch { } } }, 20000);
srv.listen(PORTA, () => console.log('salas em', PORTA));
process.on('SIGTERM', () => { for (const p of gente.values()) p.ws.close(1012); srv.close(() => process.exit(0)); setTimeout(() => process.exit(0), 3000); });
