const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(process.argv[2] || __dirname + '/../index.html','utf8');
const rules = html.match(/<script>\s*\/\/ ---------- Regras do jogo[^]*?<\/script>/)[0].replace(/^<script>|<\/script>$/g,'');
const result = vm.runInNewContext(rules + `
(() => {
  const d = START;
  const make = () => { const G = newGame(d,d,'normal',{noai:1}); G.e=[]; return G; };
  const G=make();
  let ticks=0;
  const a=spawn(G,'galo',0,8,22,0), t=spawn(G,'torre',1,3.5,6.5,0);
  let t0=0, crossed=false, water=false, hits=[];
  EV=(kind,obj,other)=>{if(kind==='hit' && other?.id===a.id) hits.push({t:G.t,hp:t.hp});};
  for(let i=0;i<60*20;i++){
    step(G,1/60);
    if(a.mv) ticks++;
    if(a.y<15) crossed=true;
    if(molha(U.galo,a.x,a.y)) water=true;
    if(hits.length===3) break;
  }
  const C=make(); const b=spawn(C,'galo',0,4,22,0), air=spawn(C,'andorinha',1,4,20,0), ground=spawn(C,'careto',1,5,21,0);
  const target=pick(C,b)?.k; ground.hp=0; const airTarget=pick(C,b)?.k || null;
  const D=make(); D.tm[0].h=['galo',...d.slice(1,4)]; const en=D.tm[0].en; const played=play(D,0,0,4,22);
  return {stats:U.galo,cost:CB.galo.cost,played,spent:en-D.tm[0].en,spawned:D.e.filter(x=>x.k==='galo').length,
        ticks,crossed,water,hits,target,airTarget};
})()
`,{console});
console.log(JSON.stringify(result,null,2));
assert.equal(result.stats.hp,600);assert.equal(result.stats.dmg,90);assert.equal(result.stats.spd,2);
assert.equal(result.cost,2);assert.equal(result.spent,2); assert.equal(result.spawned,1);
assert.ok(result.crossed && !result.water && result.ticks>0,'must traverse bridge without walking through water');
assert.equal(result.hits.length,3); assert.equal(result.hits[0].hp-result.hits[1].hp,90);
assert.ok(Math.abs(result.hits[1].t-result.hits[0].t-1)<.05);
assert.equal(result.target,'careto');assert.equal(result.airTarget,null);
console.log('PASS: movement, bridge routing, melee damage/cadence, targeting and cost.');
