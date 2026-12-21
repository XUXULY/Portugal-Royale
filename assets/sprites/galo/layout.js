/* Galo de Barcelos atlas: directions 0..15 turn clockwise from facing the camera.
   The source frames are rendered from the articulated game model; no mirroring. */
(function(root,factory){const v=factory();if(typeof module==='object')module.exports=v;else root.GaloSprites=v;})(typeof globalThis!=='undefined'?globalThis:this,function(){
  'use strict';
  const directions=16,width=136,height=144,pixelsPerUnit=44,anchorX=68,anchorY=112;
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
  const files=['assets/sprites/galo/azul.webp','assets/sprites/galo/vermelho.webp'];
  function load(base=''){
    if(typeof Image==='undefined')return Promise.resolve(false);
    return Promise.all(files.map((file,i)=>new Promise(resolve=>{
      const im=images[i]=new Image();im.onload=()=>resolve(im.naturalWidth===width*columns&&im.naturalHeight===height*directions);
      im.onerror=()=>resolve(false);im.src=base+file;
    }))).then(v=>v.every(Boolean));
  }
  function ready(team){const i=images[team?1:0];return !!(i&&i.complete&&i.naturalWidth===width*columns&&i.naturalHeight===height*directions);}
  function draw(g,team,x,y,unit,dir,pose,white=false){
    if(!ready(team))return false;
    const c=clips[pose.clip]||clips.idle,index=Math.min(c.count-1,Math.max(0,pose.index|0)),row=mod(dir|0,directions),z=unit/pixelsPerUnit;
    g.save();
    if(white)g.globalCompositeOperation='lighter';
    g.drawImage(images[team?1:0],(c.start+index)*width,row*height,width,height,x-anchorX*z,y-anchorY*z,width*z,height*z);
    g.restore();return true;
  }
  return {directions,width,height,pixelsPerUnit,anchorX,anchorY,clips,columns,direction,frame,load,ready,draw,files};
});
