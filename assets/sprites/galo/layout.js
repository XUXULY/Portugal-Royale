/* Galo de Barcelos atlas: directions 0..15 turn clockwise from facing the camera.
   Blender-rendered high-poly original model; no mirroring. HD plus memory-saving mobile sheets. */
(function(root,factory){const v=factory();if(typeof module==='object')module.exports=v;else root.GaloSprites=v;})(typeof globalThis!=='undefined'?globalThis:this,function(){
  'use strict';
  const directions=16,width=272,height=288,pixelsPerUnit=88,anchorX=136,anchorY=224;
  const clips={walk:{start:0,count:12},idle:{start:12,count:4},attack:{start:16,count:8}};
  const columns=24,tau=2*Math.PI;
  const mod=(a,b)=>((a%b)+b)%b;
  const quant=(a,n)=>mod(Math.round(a/tau*n),n);
  function direction(dx,dy,old,team=0){
    if(!Number.isFinite(dx)||!Number.isFinite(dy)||Math.hypot(dx,dy)<.08)return Number.isInteger(old)?old:team?0:8;
    const angle=Math.atan2(dx,dy);
    if(Number.isInteger(old)&&Math.abs(Math.atan2(Math.sin(angle-old*tau/directions),Math.cos(angle-old*tau/directions)))<tau/directions*.63)return old;
    return quant(angle,directions);
  }
  function frame(s){
    if(s.at>=0&&s.at<.36)return {clip:'attack',index:Math.min(7,Math.max(0,Math.round(s.at/.36*7)))};
    if(s.mv)return {clip:'walk',index:quant(s.w||0,12)};
    return {clip:'idle',index:quant((s.now||0)*2.6+(s.id||0)*1.7,4)};
  }
  const images=[];
  const files=['assets/sprites/galo/azul-hd.webp','assets/sprites/galo/vermelho-hd.webp'];
  const compactFiles=['assets/sprites/galo/azul.webp','assets/sprites/galo/vermelho.webp'];
  const scales=[1,1];
  function load(base='',preferCompact=false){
    if(typeof Image==='undefined')return Promise.resolve(false);
    return Promise.all(files.map((file,i)=>new Promise(resolve=>{
      function attempt(compact){
        const scale=compact?.5:1;
        const im=images[i]=new Image();
        im.onload=()=>{
          if(im.naturalWidth===width*columns*scale&&im.naturalHeight===height*directions*scale){scales[i]=scale;resolve(true);}
          else if(!compact)attempt(true);else resolve(false);
        };
        im.onerror=()=>compact?resolve(false):attempt(true);
        im.src=base+(compact?compactFiles[i]:file)+'?v=4';
      }
      attempt(preferCompact);
    }))).then(v=>v.every(Boolean));
  }
  function ready(team){const i=images[team?1:0],s=scales[team?1:0];return !!(i&&i.complete&&i.naturalWidth===width*columns*s&&i.naturalHeight===height*directions*s);}
  function draw(g,team,x,y,unit,dir,pose,white=false){
    if(!ready(team))return false;
    const c=clips[pose.clip]||clips.idle,index=Math.min(c.count-1,Math.max(0,pose.index|0)),row=mod(dir|0,directions),z=unit/pixelsPerUnit;
    g.save();
    if(white)g.globalCompositeOperation='lighter';
    const q=scales[team?1:0];
    g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
    g.drawImage(images[team?1:0],(c.start+index)*width*q,row*height*q,width*q,height*q,x-anchorX*z,y-anchorY*z,width*z,height*z);
    g.restore();return true;
  }
  return {directions,width,height,pixelsPerUnit,anchorX,anchorY,clips,columns,direction,frame,load,ready,draw,files,compactFiles};
});
