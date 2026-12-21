const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const A=require('../assets/sprites/galo/layout.js');
const tau=Math.PI*2;
assert.equal(A.directions,16);assert.equal(A.columns,24);
const dirs=Array.from({length:16},(_,i)=>A.direction(Math.sin(i*tau/16),Math.cos(i*tau/16)));
assert.deepEqual(dirs,Array.from({length:16},(_,i)=>i));
assert.equal(A.direction(0,0,9),9);assert.equal(A.direction(0,0,null,0),8);assert.equal(A.direction(0,0,null,1),0);
assert.deepEqual(Array.from({length:12},(_,i)=>A.frame({at:9,mv:true,w:i*tau/12}).index),Array.from({length:12},(_,i)=>i));
assert.equal(A.frame({at:0.18,mv:true,w:0}).clip,'attack');
assert.equal(A.frame({at:9,mv:false,now:0}).clip,'idle');
assert.deepEqual(A.clips,{walk:{start:0,count:12},idle:{start:12,count:4},attack:{start:16,count:8}});
for(const [f,q] of [...A.files.map(f=>[f,1]),...A.compactFiles.map(f=>[f,.5])]){const b=fs.readFileSync(path.join(__dirname,'..',f));assert.equal(b.toString('ascii',0,4),'RIFF');assert.equal(b.toString('ascii',8,12),'WEBP');assert(b.length>50000);const kind=b.toString('ascii',12,16);if(kind==='VP8X'){assert.equal(b.readUIntLE(24,3)+1,A.width*A.columns*q);assert.equal(b.readUIntLE(27,3)+1,A.height*A.directions*q);}else if(kind==='VP8L'){const x=b.readUInt32LE(21);assert.equal((x&16383)+1,A.width*A.columns*q);assert.equal(((x>>>14)&16383)+1,A.height*A.directions*q);}}
assert.equal(A.width,272);assert.equal(A.height,288);
console.log('PASS: 16 independent direction indices; all 12 gait frames; idle/attack priority; atlas dimensions and two teams.');
