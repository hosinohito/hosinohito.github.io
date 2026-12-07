'use strict';
(async()=>{
const el=id=>document.getElementById(id),canvas=el('tree'),ctx=canvas.getContext('2d'),stage=el('stage');
const C=14000,R=11515,N=4881,TAU=Math.PI*2;
async function decode(b64){const raw=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));return JSON.parse(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).text());}
const [data,topology]=await Promise.all([decode(window.FISH_DATA),decode(window.FISH_TOPOLOGY)]);
const tips=data.tips.map((a,i)=>{let angle=TAU*(i+.5)/N-Math.PI/2;return {id:i,name:a[0],sci:a[1],order:a[2],family:a[3],status:a[4],color:a[5],angle,x:C+R*Math.cos(angle),y:C+R*Math.sin(angle),search:a.slice(0,4).join(' ').normalize('NFKC').toLowerCase()};});
if(tips.length!==N)throw new Error('Invalid data');
const F=10,CACHE_SIZE=3072;
// Most leaves are deep; diminish radial spacing as the angular lanes widen.
// The linear component retains distinct radii rather than forcing tips onto a ring.
function compactRadius(d){return 8000*(-Math.expm1(-d/4))+55*d;}
const nodes=topology.map(([parent,tip,status,label,ancestorSpecies],id)=>({id,parent,tip,status,kids:[],ancestorSpecies:typeof ancestorSpecies==='string'?ancestorSpecies.trim():''}));
for(let n of nodes)if(n.parent>=0)nodes[n.parent].kids.push(n);
ctx.font=F+'px sans-serif';
const labels=tips.map(t=>{const text=t.name==='和名なし'?t.sci:t.name;return {text,width:ctx.measureText(text).width};});
// Same graph, two radius rules. Actual ancestry is retained in both.
function layout(n,depth){
 n.depth=depth;
 if(n.tip>=0){const t=tips[n.tip];n.angle=n.lo=n.hi=t.angle;n.height=0;}
 else{for(const child of n.kids)layout(child,depth+1);n.lo=n.kids[0].lo;n.hi=n.kids[n.kids.length-1].hi;n.angle=(n.lo+n.hi)/2;n.height=1+Math.max(...n.kids.map(c=>c.height));}
}
layout(nodes[0],0);
const rootHeight=nodes[0].height;
function coordinate(r,a){return [C+r*Math.cos(a),C+r*Math.sin(a)];}
function boundsOf(x1,y1,x2,y2){return [Math.min(x1,x2),Math.min(y1,y2),Math.max(x1,x2),Math.max(y1,y2)];}
function arcBounds(r,a,b){const pts=[coordinate(r,a),coordinate(r,b)];for(let z=Math.ceil(a/(Math.PI/2))*Math.PI/2;z<=b+1e-7;z+=Math.PI/2)if(z>a&&z<b)pts.push(coordinate(r,z));return [Math.min(...pts.map(p=>p[0])),Math.min(...pts.map(p=>p[1])),Math.max(...pts.map(p=>p[0])),Math.max(...pts.map(p=>p[1]))];}
function buildGeometry(radial){
 const rr=nodes.map(n=>compactRadius(radial?n.depth:rootHeight-n.height));
 if(radial){for(const n of nodes)if(n.tip>=0){
  // Cap especially shallow terminal lengths using the angular lane at the parent.
  const parentR=rr[n.parent],laneFont=Math.min(F,.68*parentR*TAU/N);
  rr[n.id]=Math.min(rr[n.id],parentR+Math.max(35,15*laneFont));
 }}
 const segments=[],leaves=new Array(N),ancestors=[];let bound=0;
 for(const n of nodes){
  const r=rr[n.id],a=n.angle;bound=Math.max(bound,r);
  if(n.tip>=0){
   const pr=rr[n.parent],[endX,endY]=coordinate(r,a),label=labels[n.tip];
   const font=Math.min(F,.68*r*TAU/N),tw=label.width*font/F,gap=3+font*.3;
   const mid=r+gap+tw/2,[x,y]=coordinate(mid,a),rotation=a+(Math.cos(a)<0?Math.PI:0),pad=Math.max(font*1.2,1);
   const half=tw/2+pad,px=Math.cos(rotation)*half,py=Math.sin(rotation)*half;
   const bbox=[x-Math.abs(px)-pad,y-Math.abs(py)-pad,x+Math.abs(px)+pad,y+Math.abs(py)+pad];
   bound=Math.max(bound,r+gap+tw+pad);
   leaves[n.tip]={x,y,endX,endY,pr,r,angle:a,font,rotation,text:label.text,box:bbox,hitBox:[Math.min(bbox[0],endX),Math.min(bbox[1],endY),Math.max(bbox[2],endX),Math.max(bbox[3],endY)]};
  }else if(n.parent>=0&&n.ancestorSpecies){
   // Only explicitly named ancestral species qualify. The fourth topology
   // field is a taxonomy-group name and is deliberately not displayed.
   const pr=rr[n.parent],available=r-pr,tw0=ctx.measureText(n.ancestorSpecies).width;
   const font=Math.min(F,.62*Math.max(1,pr)*TAU/N,F*available*.8/Math.max(1,tw0));
   if(font>0){const tw=tw0*font/F,gap=font*.4,mid=r-gap-tw/2,[x,y]=coordinate(mid,a),rotation=a+(Math.cos(a)<0?Math.PI:0),pad=font*1.5;
    const half=tw/2+pad,px=Math.cos(rotation)*half,py=Math.sin(rotation)*half;
    ancestors.push({x,y,font,rotation,text:n.ancestorSpecies,ancestor:true,status:n.status,box:[x-Math.abs(px)-pad,y-Math.abs(py)-pad,x+Math.abs(px)+pad,y+Math.abs(py)+pad]});}
  }
  if(n.kids.length){
   const a0=n.kids[0].angle,b0=n.kids[n.kids.length-1].angle;
   if(r>0&&b0>a0){segments.push({type:1,r,a:a0,b:b0,status:n.status,box:arcBounds(r,a0,b0)});}
   for(const child of n.kids){const [x1,y1]=coordinate(r,child.angle),[x2,y2]=coordinate(rr[child.id],child.angle);segments.push({type:0,x1,y1,x2,y2,status:child.status,box:boundsOf(x1,y1,x2,y2)});}
  }
 }
 return {bound:bound+30,segments,leaves,ancestors,cache:null};
}
// Pack the actual occupied intervals of each radial subtree. Empty radial
// distances are not chosen to fill a circle; labels may reuse angular lanes
// at different distances from the center.
function buildBalancedRadial(){
 const rr=new Float64Array(nodes.length),angles=new Float64Array(nodes.length);
 // Pack actual occupied angular profiles (branches and text), not a reserved
 // sector for every terminal over the entire radius.
 const font=F,stub=font*1.6,step=font*2.6,bin=font;
 const minimum=n=>n.tip>=0?stub:Math.max(step,n.ancestorSpecies?ctx.measureText(n.ancestorSpecies).width+F*1.5:0);
 // Measure the amount of foreground at each radial interval of a compact
 // subtree. Leaves reserve the real measured text width; narrow chains
 // do not receive the same growth allowance as a crowded fan.
 const intrinsic=new Float64Array(nodes.length), demand=new Array(nodes.length),compactR=new Float64Array(nodes.length);
 for(const n of nodes)if(n.parent>=0)compactR[n.id]=compactR[n.parent]+minimum(n);
 for(let i=nodes.length-1;i>=0;i--){
  const n=nodes[i],profile=new Map(),r=compactR[i];
  function accumulate(j,w){profile.set(j,(profile.get(j)||0)+w);}
  if(n.tip>=0){const length=labels[n.tip].width+font*.6;
   for(let j=Math.floor((r+3)/bin);j<=Math.floor((r+3+length)/bin);j++)accumulate(j,1.5);
  }else{
   for(const c of n.kids){for(const [k,w] of demand[c.id])accumulate(k,w);demand[c.id]=null;}
  }
  if(n.parent>=0){const pr=compactR[n.parent];for(let j=Math.floor(pr/bin);j<=Math.floor(r/bin);j++)accumulate(j,.4);}
  intrinsic[i]=Math.max(1,...profile.values());
  demand[i]=profile;
 }
 function pack(scale){
  const offsets=new Float64Array(nodes.length), profiles=new Array(nodes.length);
  rr[0]=0;
  for(const n of nodes)if(n.parent>=0){
   const weight=Math.max(0,Math.log2(intrinsic[n.id]/8));
   rr[n.id]=rr[n.parent]+(minimum(n)+(n.tip>=0?0:font*scale*weight));
  }
  function add(profile,lo,hi,l,r){
   const a=Math.floor(lo/bin),b=Math.floor(hi/bin);
   for(let i=a;i<=b;i++){const v=profile.get(i);if(v){v[0]=Math.min(v[0],l);v[1]=Math.max(v[1],r);}else profile.set(i,[l,r]);}
  }
  function merge(p,q,shift){
   for(const [i,v] of q){const a=p.get(i),l=v[0]+shift,r=v[1]+shift;if(a){a[0]=Math.min(a[0],l);a[1]=Math.max(a[1],r);}else p.set(i,[l,r]);}
  }
  for(let i=nodes.length-1;i>=0;i--){
   const n=nodes[i],r=rr[i],pr=n.parent>=0?rr[n.parent]:0,profile=new Map();
   if(n.tip>=0){
    const label=labels[n.tip],gap=3+font*.3,half=font*.65;
    const a=Math.atan2(half,Math.max(1,r+gap-font*.2));
    add(profile,r+gap-font*.2,r+gap+label.width+font*.2,-a,a);
   }else{
    let last=0;
    for(let k=0;k<n.kids.length;k++){
     const c=n.kids[k],cp=profiles[c.id];let shift=k?last+1e-8:0;
     if(k)for(const [j,v] of cp){const a=profile.get(j);if(a)shift=Math.max(shift,a[1]-v[0]+Math.atan2(font*.25,Math.max(bin,j*bin)));}
     offsets[c.id]=shift;last=shift;merge(profile,cp,shift);profiles[c.id]=null;
    }
    const center=(offsets[n.kids[0].id]+last)/2;
    for(const c of n.kids)offsets[c.id]-=center;
    for(const v of profile.values()){v[0]-=center;v[1]-=center;}
    if(r>0){const a=Math.atan2(font*.15,r);add(profile,r-font*.15,r+font*.15,offsets[n.kids[0].id]-a,offsets[n.kids.at(-1).id]+a);}
    if(n.ancestorSpecies){const text=ctx.measureText(n.ancestorSpecies).width,a=Math.atan2(font*.7,Math.max(1,r-text-font));add(profile,Math.max(pr,r-text-font),r,-a,a);}
   }
   if(n.parent>=0){
    // Child edges meet at the parent fork; allow their common root at radius zero.
    const lo=Math.max(pr,font*2);
    if(r>=lo){for(let j=Math.floor(lo/bin);j<=Math.floor(r/bin);j++){
     const a=Math.atan2(font*.12,Math.max(font*2,j*bin));const v=profile.get(j);
     if(v){v[0]=Math.min(v[0],-a);v[1]=Math.max(v[1],a);}else profile.set(j,[-a,a]);
    }}
   }
   profiles[i]=profile;
  }
  let lo=0,hi=0;for(const v of profiles[0].values()){lo=Math.min(lo,v[0]);hi=Math.max(hi,v[1]);}
  return {offsets,span:hi-lo};
 }
 // Find a compact scale whose measured contours fit in one revolution.
 let low=0,high=4,packed=pack(high);
 while(packed.span>TAU*.99&&high<32){low=high;high*=2;packed=pack(high);}
 if(packed.span>TAU*.99)throw new Error('Radial packing exceeded available angle');
 for(let i=0;i<7;i++){const mid=(low+high)/2,z=pack(mid);if(z.span>TAU*.99)low=mid;else high=mid;}
 packed=pack(high);
 angles[0]=-Math.PI/2;
 for(const n of nodes)if(n.parent>=0)angles[n.id]=angles[n.parent]+packed.offsets[n.id];
 const leaves=new Array(N),segments=[],ancestors=[];let bound=0;
 for(const n of nodes){
  const r=rr[n.id],a=angles[n.id];
  if(n.tip>=0){
   const label=labels[n.tip],font=F;
   const tw=label.width*font/F,gap=3+font*.3,mid=r+gap+tw/2,rotation=a+(Math.cos(a)<0?Math.PI:0);
   const [x,y]=coordinate(mid,a),[endX,endY]=coordinate(r,a),pad=font*.8;
   const hx=Math.abs(Math.cos(rotation))*(tw/2+pad)+Math.abs(Math.sin(rotation))*pad;
   const hy=Math.abs(Math.sin(rotation))*(tw/2+pad)+Math.abs(Math.cos(rotation))*pad;
   const box=[x-hx,y-hy,x+hx,y+hy];
   leaves[n.tip]={x,y,endX,endY,r,pr:rr[n.parent],angle:a,font,rotation,text:label.text,box,hitBox:[Math.min(box[0],endX),Math.min(box[1],endY),Math.max(box[2],endX),Math.max(box[3],endY)]};
   bound=Math.max(bound,r+gap+tw+pad);
  }else if(n.parent>=0&&n.ancestorSpecies){
   const pr=rr[n.parent],tw0=ctx.measureText(n.ancestorSpecies).width;
   const font=Math.min(F,F*(r-pr)*.8/Math.max(1,tw0));
   if(font>0){const tw=tw0*font/F,mid=r-font*.4-tw/2,[x,y]=coordinate(mid,a),rotation=a+(Math.cos(a)<0?Math.PI:0),pad=font*1.5,hx=Math.abs(Math.cos(rotation))*(tw/2+pad)+pad,hy=Math.abs(Math.sin(rotation))*(tw/2+pad)+pad;
    ancestors.push({x,y,font,rotation,text:n.ancestorSpecies,ancestor:true,status:n.status,box:[x-hx,y-hy,x+hx,y+hy]});}
  }
  if(n.kids.length){
   const a0=angles[n.kids[0].id],b0=angles[n.kids.at(-1).id];
   if(r>0&&b0>a0)segments.push({type:1,r,a:a0,b:b0,status:n.status,box:arcBounds(r,a0,b0)});
   for(const c of n.kids){const [x1,y1]=coordinate(r,angles[c.id]),[x2,y2]=coordinate(rr[c.id],angles[c.id]);segments.push({type:0,x1,y1,x2,y2,status:c.status,box:boundsOf(x1,y1,x2,y2)});}
  }
 }
 return {bound:bound+30,segments,leaves,ancestors,cache:null,maxK:Math.max(32,18/Math.min(...leaves.map(p=>p.font)))};
}
const geometries={radial:buildBalancedRadial(),circle:buildGeometry(false)};
function intersects(box,l,t,r,b){return box[2]>=l&&box[0]<=r&&box[3]>=t&&box[1]<=b;}
function makePaths(g,l,t,r,b){
 const ps=[new Path2D(),new Path2D()];let count=0;
 for(const e of g.segments){
  if(!intersects(e.box,l,t,r,b))continue;count++;let p=ps[e.status];
  if(e.type===1){let [x,y]=coordinate(e.r,e.a);p.moveTo(x,y);p.arc(C,C,e.r,e.a,e.b);}
  else{p.moveTo(e.x1,e.y1);p.lineTo(e.x2,e.y2);}
 }
 return {ps,count};
}
function paintLines(c,ps,k,cache=false){
 c.lineWidth=Math.max(.9,(cache?2.4:.65)/k);c.strokeStyle='#617b90';c.setLineDash([]);c.stroke(ps[0]);c.strokeStyle='#b97b42';
 c.setLineDash([Math.max(6,2/k),Math.max(4,1.5/k)]);c.stroke(ps[1]);c.setLineDash([]);
}
function paintLabel(c,t,p,hit){
 c.save();c.translate(p.x,p.y);c.rotate(p.rotation);c.font=p.font+'px sans-serif';c.textAlign='center';c.textBaseline=p.ancestor?'bottom':'middle';
 c.fillStyle=!hit?'#808793':t.status?'#a75f1e':'#244d64';c.fillText(p.text,0,p.ancestor?-Math.max(.35,p.font*.25):0);c.restore();
}
function paintTip(c,t,p,k,hit,filtered){
 c.strokeStyle=filtered?(hit?'#6e459d':'#dce1e5'):t.color;c.lineWidth=hit&&filtered?Math.max(1.3/k,1.3):Math.max(.7/k,.7);
 const dx=Math.cos(p.angle),dy=Math.sin(p.angle);c.beginPath();c.moveTo(p.endX-dx*5,p.endY-dy*5);c.lineTo(p.endX,p.endY);c.stroke();
}
// A reusable overview texture retains all 4,881 actual text labels at low zoom.
// It is rendered only once per layout; detail stays vector-based and viewport-culled.
function ensureCache(g){
 if(g.cache)return g.cache;
 const image=document.createElement('canvas');image.width=image.height=CACHE_SIZE;const c=image.getContext('2d'),k=CACHE_SIZE/(2*g.bound),min=C-g.bound;
 c.setTransform(k,0,0,k,-min*k,-min*k);
 const {ps,count}=makePaths(g,-Infinity,-Infinity,Infinity,Infinity);paintLines(c,ps,k,true);
 for(const t of tips){let p=g.leaves[t.id];paintTip(c,t,p,k,true,false);paintLabel(c,t,p,true);}for(const p of g.ancestors)paintLabel(c,p,p,true);
 g.cache={image,k,min,count};return g.cache;
}
let mode='radial',matched=new Set(tips.map(v=>v.id)),results=tips,selected=null,page=0,scale=1,x=0,y=0,w=0,h=0,base=1,frame=0,ratio=1,ox=0,oy=0;
const byOrder=new Map();for(const t of tips)byOrder.set(t.order,(byOrder.get(t.order)||0)+1);
for(const [name,count] of [...byOrder].sort((a,b)=>a[0].localeCompare(b[0],'ja'))){let o=document.createElement('option');o.value=name;o.textContent=name+'（'+count+'）';el('order').append(o);}
let flightFrame=0;
function cancelFlight(){if(flightFrame){cancelAnimationFrame(flightFrame);flightFrame=0;}}
function schedule(){if(!frame)frame=requestAnimationFrame(draw);}
function computeBase(){ox=oy=C;base=Math.min(w,h)/(geometries[mode].bound*2.12);}
function reset(){cancelFlight();scale=1;computeBase();x=w/2;y=h/2;schedule();}
function resize(){cancelFlight();let ow=w,oh=h;w=stage.clientWidth;h=stage.clientHeight;ratio=Math.min(2,devicePixelRatio||1);canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);if(!ow)reset();else{let k=base*scale;computeBase();scale=k/base;x+=(w-ow)/2;y+=(h-oh)/2;schedule();}}
function coords(t){return geometries[mode].leaves[t.id];}
function screen(t){let k=base*scale,p=coords(t);return [x+(p.x-ox)*k,y+(p.y-oy)*k];}
function zoom(f,px=w/2,py=h/2){cancelFlight();let ns=Math.max(.65,Math.min(Math.max(150,(geometries[mode].maxK||32)/base),scale*f));let q=ns/scale;x=px+(x-px)*q;y=py+(y-py)*q;scale=ns;schedule();}
function switchMode(m){mode=m;el('mode-tree').setAttribute('aria-pressed',String(m==='radial'));el('mode-circle').setAttribute('aria-pressed',String(m==='circle'));el('mode-hint').textContent=m==='radial'?'親 → 子（扇形・分岐位置を最適化）':'末端を円周に配置';el('tree').setAttribute('aria-label',m==='radial'?'魚類の放射状樹形図':'魚類の円周型系統樹');reset();}
function draw(){
 frame=0;const start=performance.now(),k=base*scale,g=geometries[mode];ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);ctx.save();ctx.translate(x,y);ctx.scale(k,k);ctx.translate(-ox,-oy);
 const left=ox-x/k,right=ox+(w-x)/k,top=oy-y/k,bottom=oy+(h-y)/k,filtered=matched.size<N;
 let branchCount=0,labelCount=0,cached=false;
 // Avoid reconstructing/dashing thousands of offscreen segments on each wheel or animation frame.
 const cacheK=CACHE_SIZE/(2*g.bound);
 if(k*ratio<=cacheK*.65){
  const cache=ensureCache(g);ctx.drawImage(cache.image,cache.min,cache.min,2*g.bound,2*g.bound);cached=true;
  if(filtered){for(const t of results){const p=g.leaves[t.id];if(p.endX>=left&&p.endX<=right&&p.endY>=top&&p.endY<=bottom){ctx.fillStyle='#6e459d';ctx.beginPath();ctx.arc(p.endX,p.endY,1.6/k,0,TAU);ctx.fill();}}}
 }else{
  const pad=3/k;const {ps,count}=makePaths(g,left-pad,top-pad,right+pad,bottom+pad);branchCount=count;paintLines(ctx,ps,k);
  for(const p of g.ancestors)if(intersects(p.box,left,top,right,bottom)){paintLabel(ctx,p,p,true);labelCount++;}
  for(const t of tips){
   const p=g.leaves[t.id],hit=matched.has(t.id);
   if(p.endX>=left-pad&&p.endX<=right+pad&&p.endY>=top-pad&&p.endY<=bottom+pad)paintTip(ctx,t,p,k,hit,filtered);
   if(intersects(p.box,left,top,right,bottom)){paintLabel(ctx,t,p,hit);labelCount++;}
  }
 }
 ctx.restore();
 if(selected){const p=coords(selected),sx=x+(p.endX-ox)*k,sy=y+(p.endY-oy)*k;if(sx>=0&&sx<=w&&sy>=0&&sy<=h){ctx.strokeStyle='#6d458f';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(sx,sy,Math.max(2,Math.min(6,3*k)),0,TAU);ctx.stroke();}}
 const z=Math.round(scale*100)+'%';if(el('zoom').textContent!==z)el('zoom').textContent=z;
 canvas.dataset.renderMode=cached?'cache':'vector';canvas.dataset.renderMs=(performance.now()-start).toFixed(2);canvas.dataset.segments=String(branchCount);canvas.dataset.labels=String(labelCount);
}
// Smooth camera path. World-space centers and logarithmic field-of-view
// are interpolated together; distant jumps zoom out temporarily to keep the
// movement legible, then descend into the chosen tip.
function cameraPath(x0,y0,d0,x1,y1,d1){
 const dx=x1-x0,dy=y1-y0,dd=Math.hypot(dx,dy),rho=Math.SQRT2;
 if(dd<1e-8*Math.max(1,d0,d1)){
  return {distance:Math.abs(Math.log(d1/d0))/rho,at:t=>[x0+t*dx,y0+t*dy,d0*Math.exp(Math.log(d1/d0)*t)]};
 }
 const b0=(d1*d1-d0*d0+4*dd*dd)/(4*d0*dd),b1=(d1*d1-d0*d0-4*dd*dd)/(4*d1*dd);
 const r0=-Math.asinh(b0),r1=-Math.asinh(b1),S=(r1-r0)/rho;
 return {distance:Math.abs(S),at:t=>{
  const q=rho*S*t+r0;
  const u=d0/(2*dd)*(Math.cosh(r0)*Math.tanh(q)-Math.sinh(r0));
  return [x0+u*dx,y0+u*dy,d0*Math.cosh(r0)/Math.cosh(q)];
 }};
}
function focus(t){
 if(!t)return;cancelFlight();
 const p=coords(t),font=p.font,goalScale=Math.max(13.5/font/base,scale);
 const span=Math.max(w,h),oldK=base*scale,newK=base*goalScale;
 const startX=ox+(w/2-x)/oldK,startY=oy+(h/2-y)/oldK;
 const goalX=p.x+.09*w/newK,goalY=p.y;
 const path=cameraPath(startX,startY,span/oldK,goalX,goalY,span/newK);
 const duration=Math.max(550,Math.min(1650,450+path.distance*170)),start=performance.now();
 function step(now){
  const t=Math.min(1,Math.max(0,(now-start)/duration)),e=t*t*(3-2*t);
  if(t>=1){scale=goalScale;x=w*.41-(p.x-ox)*newK;y=h*.50-(p.y-oy)*newK;flightFrame=0;schedule();return;}
  const [cx,cy,d]=path.at(e),k=span/d;scale=k/base;x=w/2-(cx-ox)*k;y=h/2-(cy-oy)*k;schedule();flightFrame=requestAnimationFrame(step);
 }
 flightFrame=requestAnimationFrame(step);
}
function setDetail(t){selected=t;const d=el('detail');d.replaceChildren();const title=document.createElement('h3');title.textContent=t.name;d.append(title);for(const s of [t.sci,t.order+' ／ '+t.family,t.status?'分類による暫定配置':'分子系統樹との学名一致']){let p=document.createElement('p');p.textContent=s;d.append(p);}renderList();schedule();}
function filter(){let q=el('search').value.normalize('NFKC').trim().toLowerCase().split(/\s+/).filter(Boolean),o=el('order').value,s=el('status').value;results=tips.filter(t=>(!o||t.order===o)&&(s===''||String(t.status)===s)&&q.every(word=>t.search.includes(word)));matched=new Set(results.map(t=>t.id));page=0;renderList();schedule();}
function renderList(){let out=el('results');out.replaceChildren();const LIMIT=80,max=Math.max(1,Math.ceil(results.length/LIMIT));page=Math.min(max-1,Math.max(0,page));el('page').textContent=(page+1)+' / '+max;el('count').textContent=results.length.toLocaleString()+' 件';el('prev').disabled=page===0;el('next').disabled=page>=max-1;for(let t of results.slice(page*LIMIT,(page+1)*LIMIT)){let b=document.createElement('button');b.type='button';b.className='result'+(selected?.id===t.id?' selected':'');b.setAttribute('aria-pressed',selected?.id===t.id?'true':'false');let h=document.createElement('strong');h.textContent=t.name;let badge=document.createElement('span');badge.className='badge';badge.textContent=t.status?'分類補足':'学名一致';h.append(badge);let s=document.createElement('small');s.textContent=t.sci+' ｜ '+t.family;b.append(h,s);b.addEventListener('click',()=>{setDetail(t);focus(t);});out.append(b);}if(!results.length){let p=document.createElement('p');p.style.padding='10px';p.textContent='該当する魚がありません。';out.append(p);}}
function nearest(px,py,radius=12){
 const k=base*scale,g=geometries[mode],wx=ox+(px-x)/k,wy=oy+(py-y)/k,rad=radius/k;let best=null,dist=rad*rad;
 for(const t of tips){const p=g.leaves[t.id];if(!intersects(p.hitBox,wx-rad,wy-rad,wx+rad,wy+rad))continue;
  const dx=p.endX-p.x,dy=p.endY-p.y,len=dx*dx+dy*dy,q=len?Math.max(0,Math.min(1,((wx-p.x)*dx+(wy-p.y)*dy)/len)):0;
  const xx=p.x+q*dx-wx,yy=p.y+q*dy-wy,d=xx*xx+yy*yy;if(d<dist){dist=d;best=t;}
 }
 return best;
}
let pointers=new Map(),dragged=false,down=null;const local=e=>{let r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top];};
canvas.addEventListener('pointerdown',e=>{cancelFlight();canvas.setPointerCapture(e.pointerId);let p=local(e);pointers.set(e.pointerId,p);if(pointers.size===1){dragged=false;down=p;}else dragged=true;el('tip').hidden=true;});
canvas.addEventListener('pointermove',e=>{let p=local(e);if(!pointers.has(e.pointerId)){let t=nearest(...p);let ttip=el('tip');ttip.hidden=!t;if(t){ttip.textContent=t.name+' ｜ '+t.sci;ttip.style.left=Math.min(w-270,p[0]+12)+'px';ttip.style.top=Math.min(h-45,p[1]+12)+'px';}return;}
let old=pointers.get(e.pointerId);if(pointers.size===1){if(Math.hypot(p[0]-down[0],p[1]-down[1])>4)dragged=true;x+=p[0]-old[0];y+=p[1]-old[1];}else if(pointers.size===2){let other=[...pointers.entries()].find(([id])=>id!==e.pointerId)[1],od=Math.hypot(old[0]-other[0],old[1]-other[1]),nd=Math.hypot(p[0]-other[0],p[1]-other[1]);let ox=(old[0]+other[0])/2,oy=(old[1]+other[1])/2;zoom(nd/Math.max(1,od),ox,oy);x+=(p[0]-old[0])/2;y+=(p[1]-old[1])/2;}pointers.set(e.pointerId,p);schedule();});
function up(e){let p=local(e);if(!dragged&&e.type==='pointerup'){let t=nearest(...p,18);if(t)setDetail(t);}pointers.delete(e.pointerId);if(pointers.size===1){down=[...pointers.values()][0];dragged=true;}}
canvas.addEventListener('pointerup',up);canvas.addEventListener('pointercancel',up);canvas.addEventListener('pointerleave',()=>el('tip').hidden=true);
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0015),...local(e));},{passive:false});
canvas.addEventListener('keydown',e=>{if(e.key==='+'||e.key==='=')zoom(1.3);else if(e.key==='-')zoom(1/1.3);else if(e.key==='Home')reset();else return;e.preventDefault();});
el('mode-tree').onclick=()=>switchMode('radial');el('mode-circle').onclick=()=>switchMode('circle');el('plus').onclick=()=>zoom(1.5);el('minus').onclick=()=>zoom(1/1.5);el('reset').onclick=reset;el('focus').onclick=()=>focus(selected);el('prev').onclick=()=>{page--;renderList();el('results').scrollTop=0;};el('next').onclick=()=>{page++;renderList();el('results').scrollTop=0;};el('search').oninput=filter;el('order').onchange=filter;el('status').onchange=filter;
new ResizeObserver(resize).observe(stage);renderList();resize();switchMode('radial');el('loading').hidden=true;
})().catch(err=>{console.error(err);document.getElementById('loading').textContent='系統図の読み込みに失敗しました。ページを再読み込みしてください。';});


