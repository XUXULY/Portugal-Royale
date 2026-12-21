const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const THREE=require('../three.min.js');
const src=fs.readFileSync(process.argv[2]||__dirname+'/../index.html','utf8');
const find=(a,b)=>{let i=src.indexOf(a);if(i<0)throw Error(a);let j=src.indexOf(b,i);if(j<0)throw Error(b);return src.slice(i,j)};
const line=a=>find(a,'\n');
const code=[
 line('const hexa'),line('const mix'),line('const clamp'),line('const rng'),line('const R3 ='),line('const T3 ='),line('const cor ='),line('const ruido ='),
 find('const G3 =','// ---------- Corpo humano'),line('const passo'),line('const salta'),
 'const MOD={'+find('  galo: { R:', '  touro: { R:')+'};',
 find('const MAT =','// Oficina:'),line('const TIRA ='),line('const eqp ='),
 // Match game's vertex buffers, without requiring a WebGL context to build the meshes.
 find('Peca.prototype.fim = function ()','// Segunda passagem:').replaceAll('matPinta()', 'new THREE.MeshBasicMaterial({vertexColors:true})').replaceAll('matPinta(t)', 'new THREE.MeshBasicMaterial({vertexColors:true})'),
 ...(src.includes('Object.assign(MOD.galo, { mk()')?[find('Object.assign(MOD.galo, { mk()', 'Object.assign(MOD.touro, { mk()')]:[]),
 line('function pousa'),
 `(() => {
 const m=faz('galo',0);
 const phases=[{mv:1,w:Math.PI/2},{mv:1,w:3*Math.PI/2},{b:1},{f:1},{c:Math.PI/2},{}];
 const tests=phases.map(s=>{pousa(m,s,0);return {left:m.j.pE.rotation.x,right:m.j.pD.rotation.x,bounce:m.j.raiz.position.y,head:m.j.cab.rotation.x,body:m.j.corpo.rotation.x,tail:m.j.rabo.rotation.z};});
 const snapshots=[];
 for(const [tm,s,dir] of [[0,{},1],[0,{},2],[0,{mv:1,w:Math.PI/2},1],[0,{f:1},1],[1,{},1]]){
   const model=faz('galo',tm);pousa(model,s,dir);model.g.updateMatrixWorld(true);
   const meshes=[];model.g.traverse(o=>{if(!o.isMesh)return;const g=o.geometry, a=g.attributes; const p=[],c=[]; const v=new THREE.Vector3();for(let i=0;i<a.position.count;i++){v.fromBufferAttribute(a.position,i).applyMatrix4(o.matrixWorld);p.push(v.x,v.y,v.z);c.push(a.color.getX(i),a.color.getY(i),a.color.getZ(i));} meshes.push({p,c,idx:Array.from(g.index.array)}); });
   const B=new THREE.Box3().setFromObject(model.g);snapshots.push({tm,s,dir,meshes,min:B.min.toArray(),max:B.max.toArray()});
 }
 return {tests,snapshots};
 })()`
].join('\n');
const r=vm.runInNewContext(code,{THREE,console,Float32Array,Float64Array,Uint16Array,Uint32Array,Int8Array,Uint8Array,Int16Array,Int32Array});
const [a,b,c,d,e,f]=r.tests;
assert(a.left>0&&a.right<0&&b.left<0&&b.right>0&&a.bounce>0&&c.head<0&&d.head>0);
assert(e.tail!==f.tail, 'idle tail moves');
for(const s of r.snapshots){assert(s.meshes.length>=5);assert(s.meshes.every(m=>m.p.every(Number.isFinite)&&m.c.every(Number.isFinite)));assert(s.min.every(Number.isFinite)&&s.max.every(Number.isFinite));assert(s.meshes.reduce((n,m)=>n+m.p.length/3,0)<40000,'vertex budget');}
console.log(JSON.stringify({tests:r.tests,bounds:r.snapshots.map(s=>({min:s.min,max:s.max,verts:s.meshes.reduce((n,m)=>n+m.p.length/3,0)}))},null,2));
if(process.argv[3])fs.writeFileSync(process.argv[3],JSON.stringify(r.snapshots));
const sprite=find('  galo(a, T) {', '  gaiteiro(a, T) {');
const marks=[];
const draw=vm.runInNewContext('({'+sprite+'})',{Math,INK:'#120f15',L:(...x)=>marks.push(x),S:(...x)=>marks.push(x),O:(...x)=>marks.push(x),sway:(a,b,fn)=>fn(),at:(a,b,c,fn)=>{marks.push([a,b,c]);fn();}}).galo;
const render=s=>{marks.length=0;draw({w:0,c:0,mv:0,k:0,...s},{m:'#2470d8'});assert(marks.length>30);assert(marks.every(x=>x.every(v=>typeof v!=='number'||Number.isFinite(v))));return JSON.stringify(marks);};
assert.notEqual(render({mv:1,w:Math.PI/2}),render({mv:1,w:3*Math.PI/2}));
assert.notEqual(render({k:0}),render({k:1}));
console.log('PASS: both team meshes, finite geometry, alternating walk, wind-up and peck, idle tail and 2D poses.');
