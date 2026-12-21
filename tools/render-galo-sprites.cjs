/* Historical revision-2 sprite renderer: projects the fallback game's rigged Three.js meshes.
 * No browser/GPU needed. Outputs premultiplied-sample antialiased RGBA atlases.
 * Historical reference only; run with --legacy to export into a temporary directory.
 * Use Blender render-galo-hd.py + pack-galo-hd.py for active assets. */
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),cp=require('node:child_process');
if(!process.argv.includes('--legacy'))throw Error('Use render-galo-hd.py for current sprites; --legacy exports old artwork to a temporary directory.');
const legacyDir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'galo-legacy-'));
const THREE=require('../three.min.js'), A=require('../assets/sprites/galo/layout.js');
const root=path.join(__dirname,'..'),src=fs.readFileSync(path.join(root,'index.html'),'utf8');
const find=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i);if(i<0||j<0)throw Error(a);return src.slice(i,j)};
const line=a=>find(a,'\n');
const code=[line('const hexa'),line('const mix'),line('const clamp'),line('const rng'),line('const R3 ='),line('const T3 ='),line('const cor ='),line('const ruido ='),find('const G3 =','// ---------- Corpo humano'),line('const passo'),line('const salta'),'const MOD={'+find('  galo: { R:','  touro: { R:')+'};',find('const MAT =','// Oficina:'),find('Peca.prototype.fim = function ()','// Segunda passagem:').replaceAll('matPinta()', 'new THREE.MeshBasicMaterial({vertexColors:true})').replaceAll('matPinta(t)', 'new THREE.MeshBasicMaterial({vertexColors:true})'),line('function pousa'),line('function curva'),'({faz,pousa,curva})'].join('\n');
const rig=vm.runInNewContext(code,{THREE,console,Float32Array,Float64Array,Uint16Array,Uint32Array,Int8Array,Uint8Array,Int16Array,Int32Array});
const SS=2,W=A.width*SS,H=A.height*SS,S=A.pixelsPerUnit*SS,AX=A.anchorX*SS,AY=A.anchorY*SS;
const aw=A.width*A.columns,ah=A.height*A.directions,depth=new Float32Array(W*H),rgba=new Uint8Array(W*H*4);
const elev=.53,sy=Math.sin(elev),cy=Math.cos(elev), norm=new THREE.Matrix3(),v=new THREE.Vector3(),n=new THREE.Vector3();
const vec=(x,y,z)=>new THREE.Vector3(x,y,z).normalize();
const light=vec(-.48,.84,.62),fill=vec(.78,.28,.32),rim=vec(.4,.65,-.85),view=vec(0,sy,cy),half=light.clone().add(view).normalize(),half2=rim.clone().add(view).normalize();
const srgb=x=>Math.round(255*Math.min(1,Math.max(0,x<=.0031308?12.92*x:1.055*Math.pow(x,1/2.4)-.055)));
const lut=Uint8Array.from({length:4096},(_,i)=>srgb(i/4095));const cv=x=>lut[Math.min(4095,Math.max(0,Math.round(x*4095)))];
function render(m,dir,pose,atlas,col){
  rig.pousa(m,pose,dir/2);m.g.updateMatrixWorld(true);
  depth.fill(-Infinity);rgba.fill(0);
  m.g.traverse(o=>{
    if(!o.isMesh)return;const g=o.geometry,{position:p,normal:nn,color:c,mt}=g.attributes,ix=g.index.array,N=p.count;
    const data=new Float32Array(N*6);norm.getNormalMatrix(o.matrixWorld);
    for(let i=0;i<N;i++){
      v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld);n.fromBufferAttribute(nn,i).applyMatrix3(norm).normalize();
      const f=1.02*Math.max(0,n.dot(light))+.26*Math.max(0,n.dot(fill))+.18*Math.max(0,n.dot(rim))+.36+.14*Math.max(0,n.y);
      const gloss=mt?mt.getX(i):.5;
      const shine=(Math.pow(Math.max(0,n.dot(half)),22)*.16+Math.pow(Math.max(0,n.dot(half2)),15)*.055)*(.35+gloss);
      const edging=.021*Math.pow(1-Math.max(0,n.dot(view)),2)*Math.max(0,n.dot(rim));
      const j=i*6;data[j]=AX+v.x*S;data[j+1]=AY-(v.y*cy-v.z*sy)*S;data[j+2]=v.y*sy+v.z*cy;
      data[j+3]=c.getX(i)*f+shine+edging;data[j+4]=c.getY(i)*f+shine*.96+edging;data[j+5]=c.getZ(i)*f+shine*.89+edging*1.25;
    }
    for(let i=0;i<ix.length;i+=3){
      const a=ix[i]*6,b=ix[i+1]*6,c=ix[i+2]*6;
      const ax=data[a],ay=data[a+1],bx=data[b],by=data[b+1],cx=data[c],cy0=data[c+1];
      const den=(by-cy0)*(ax-cx)+(cx-bx)*(ay-cy0);if(Math.abs(den)<.00001)continue;
      const x0=Math.max(0,Math.floor(Math.min(ax,bx,cx))),x1=Math.min(W-1,Math.ceil(Math.max(ax,bx,cx))),y0=Math.max(0,Math.floor(Math.min(ay,by,cy0))),y1=Math.min(H-1,Math.ceil(Math.max(ay,by,cy0)));
      const inv=1/den,dx0=(by-cy0)*inv,dx1=(cy0-ay)*inv;
      for(let y=y0;y<=y1;y++){
        let fa=((by-cy0)*(x0+.5-cx)+(cx-bx)*(y+.5-cy0))*inv,fb=((cy0-ay)*(x0+.5-cx)+(ax-cx)*(y+.5-cy0))*inv;
        for(let x=x0;x<=x1;x++,fa+=dx0,fb+=dx1){
          const fc=1-fa-fb;if(fa<-.00001||fb<-.00001||fc<-.00001)continue;
          const pp=y*W+x,z=fa*data[a+2]+fb*data[b+2]+fc*data[c+2];if(z<=depth[pp])continue;depth[pp]=z;
          const d=pp*4;
          rgba[d]=cv(fa*data[a+3]+fb*data[b+3]+fc*data[c+3]);
          rgba[d+1]=cv(fa*data[a+4]+fb*data[b+4]+fc*data[c+4]);
          rgba[d+2]=cv(fa*data[a+5]+fb*data[b+5]+fc*data[c+5]);rgba[d+3]=255;
        }
      }
    }
  });
  let opaque=0,border=0;
  for(let y=0;y<A.height;y++)for(let x=0;x<A.width;x++){
    let r=0,g=0,b=0,a=0;
    for(let j=0;j<SS;j++)for(let i=0;i<SS;i++){
      const k=((y*SS+j)*W+x*SS+i)*4;if(rgba[k+3]){r+=rgba[k];g+=rgba[k+1];b+=rgba[k+2];a++;}
    }
    if(!a)continue;opaque++;if(x===0||y===0||x===A.width-1||y===A.height-1)border++;
    const out=((dir*A.height+y)*aw+col*A.width+x)*4;
    atlas[out]=Math.round(r/a);atlas[out+1]=Math.round(g/a);atlas[out+2]=Math.round(b/a);atlas[out+3]=Math.round(a*255/(SS*SS));
  }
  if(opaque<60||border)throw Error('Empty or clipped sprite: dir='+dir+' col='+col+' border='+border+' pixels='+opaque);
}
function states(){let a=[];for(let i=0;i<12;i++)a.push({mv:1,w:i/12*2*Math.PI});for(let i=0;i<4;i++)a.push({c:i/4*2*Math.PI});for(let i=0;i<8;i++){const t=i*.36/7,[b,f]=rig.curva(t,.36);a.push({t,b,f});}return a;}
const modes=process.argv.includes('--blue-only')?[0]:[0,1];
for(const tm of modes){
  const atlas=Buffer.alloc(aw*ah*4),model=rig.faz('galo',tm),poses=states(),t0=Date.now();
  for(let d=0;d<A.directions;d++){for(let c=0;c<poses.length;c++)render(model,d,poses[c],atlas,c);console.log('Equipa '+tm+' — direção '+(d+1)+'/16');}
  const out=path.join(legacyDir,path.basename(A.files[tm]));cp.execFileSync('magick',['-size',aw+'x'+ah,'-depth','8','rgba:-','-define','webp:lossless=true','-define','webp:method=4',out],{input:atlas,maxBuffer:10*1024*1024});console.log(out,fs.statSync(out).size,'bytes /',((Date.now()-t0)/1000).toFixed(1),'s');
}
