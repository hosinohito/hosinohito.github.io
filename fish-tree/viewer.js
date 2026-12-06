'use strict';
(async()=>{
const el=id=>document.getElementById(id),canvas=el('tree'),ctx=canvas.getContext('2d'),stage=el('stage');
const C=14000,R=11515,N=4881,TAU=Math.PI*2;
async function decode(b64){const raw=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));return JSON.parse(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).text());}
const [data,topology]=await Promise.all([decode(window.FISH_DATA),decode(window.FISH_TOPOLOGY)]);
const tips=data.tips.map((a,i)=>{let angle=TAU*(i+.5)/N-Math.PI/2;return {id:i,name:a[0],sci:a[1],order:a[2],family:a[3],status:a[4],color:a[5],angle,x:C+R*Math.cos(angle),y:C+R*Math.sin(angle),search:a.slice(0,4).join(' ').normalize('NFKC').toLowerCase()};});
if(tips.length!==N)throw new Error('Invalid data');
const paths=data.paths.map(x=>new Path2D(x));
const F=10,DEPTH_STEP=420,radialFont=10;
const nodes=topology.map(([parent,tip,status,label],id)=>({id,parent,tip,status,kids:[]}));
for(let n of nodes)if(n.parent>=0)nodes[n.parent].kids.push(n);
const leafNodes=new Array(N);let radialBound=0;
ctx.font=F+'px sans-serif';
function labelWidth(s){return ctx.measureText(s).width;}
// Each edge increases radial distance; leaves end at their actual graph depth,
// not on a common circumference. Angles reserve consecutive sectors for clades.
function layout(n,depth){
 n.r=depth*DEPTH_STEP;
 if(n.tip>=0){const t=tips[n.tip];n.angle=n.lo=n.hi=t.angle;leafNodes[n.tip]=n;
  // Reserve room within neighboring rays. This world-space font is unchanged by zoom.
  n.font=Math.min(F,.68*n.r*TAU/N);
  radialBound=Math.max(radialBound,n.r+labelWidth(t.name==='和名なし'?t.sci:t.name)*n.font/F+30);
 }else{
  for(const child of n.kids)layout(child,depth+1);
  n.lo=n.kids[0].lo;n.hi=n.kids[n.kids.length-1].hi;n.angle=(n.lo+n.hi)/2;
 }
 n.x=C+n.r*Math.cos(n.angle);n.y=C+n.r*Math.sin(n.angle);
}
layout(nodes[0],0);
const pathsRadial=[new Path2D(),new Path2D()];
for(const n of nodes){
 if(!n.kids.length)continue;
 const p=pathsRadial[n.status],a=n.kids[0].angle,b=n.kids[n.kids.length-1].angle;
 if(n.r>0&&b>a){p.moveTo(C+n.r*Math.cos(a),C+n.r*Math.sin(a));p.arc(C,C,n.r,a,b);}
 for(const child of n.kids){const q=pathsRadial[child.status];q.moveTo(C+n.r*Math.cos(child.angle),C+n.r*Math.sin(child.angle));q.lineTo(child.x,child.y);}
}
let mode='radial',matched=new Set(tips.map(v=>v.id)),results=tips,selected=null,page=0,scale=1,x=0,y=0,w=0,h=0,base=1,frame=0,ratio=1,ox=0,oy=0;
const byOrder=new Map();for(const t of tips)byOrder.set(t.order,(byOrder.get(t.order)||0)+1);
for(const [name,count] of [...byOrder].sort((a,b)=>a[0].localeCompare(b[0],'ja'))){let o=document.createElement('option');o.value=name;o.textContent=name+'（'+count+'）';el('order').append(o);}
let flightFrame=0;
function cancelFlight(){if(flightFrame){cancelAnimationFrame(flightFrame);flightFrame=0;}}
function schedule(){if(!frame)frame=requestAnimationFrame(draw);}
function computeBase(){ox=oy=C;base=Math.min(w,h)/(mode==='radial'?radialBound*2.12:R*2.26);}
function reset(){cancelFlight();scale=1;computeBase();x=w/2;y=h/2;schedule();}
function resize(){cancelFlight();let ow=w,oh=h;w=stage.clientWidth;h=stage.clientHeight;ratio=Math.min(2,devicePixelRatio||1);canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);if(!ow)reset();else{let k=base*scale;computeBase();scale=k/base;x+=(w-ow)/2;y+=(h-oh)/2;schedule();}}
function coords(t){return mode==='radial'?leafNodes[t.id]:t;}
function screen(t){let k=base*scale,p=coords(t);return [x+(p.x-ox)*k,y+(p.y-oy)*k];}
function zoom(f,px=w/2,py=h/2){cancelFlight();let ns=Math.max(.65,Math.min(Math.max(150,32/base),scale*f));let q=ns/scale;x=px+(x-px)*q;y=py+(y-py)*q;scale=ns;schedule();}
function switchMode(m){mode=m;el('mode-tree').setAttribute('aria-pressed',String(m==='radial'));el('mode-circle').setAttribute('aria-pressed',String(m==='circle'));el('mode-hint').textContent=m==='radial'?'親 → 子（中心から外側）':'末端を円周に配置';el('tree').setAttribute('aria-label',m==='radial'?'魚類の放射状樹形図':'魚類の円周型系統樹');reset();}
function draw(){
 frame=0;let k=base*scale;ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);ctx.save();ctx.translate(x,y);ctx.scale(k,k);ctx.translate(-ox,-oy);
 let branchPaths=mode==='radial'?pathsRadial:paths;
 ctx.lineWidth=Math.max(.65/k,.9);ctx.strokeStyle='#617b90';ctx.setLineDash([]);ctx.stroke(branchPaths[0]);ctx.strokeStyle='#b97b42';
 ctx.setLineDash(mode==='radial'?[Math.max(6,2/k),Math.max(4,1.5/k)]:[Math.max(12,2/k),Math.max(9,1.5/k)]);ctx.stroke(branchPaths[1]);ctx.setLineDash([]);
 // Labels use fixed world-space font sizes, including at the full-tree scale.
 // Only cull outside the visible world bounds (never by zoom).
 const left=ox-x/k,right=ox+(w-x)/k,top=oy-y/k,bottom=oy+(h-y)/k;
 ctx.font=F+'px sans-serif';ctx.textAlign='left';ctx.textBaseline='middle';
 const filtered=matched.size<N;
 for(const t of tips){
   let p=coords(t),hit=matched.has(t.id),label=t.name==='和名なし'?t.sci:t.name;
   let font=mode==='radial'?p.font:radialFont;ctx.font=font+'px sans-serif';let margin=labelWidth(label)+30;
   if(p.x<left-margin||p.x>right+margin||p.y<top-margin||p.y>bottom+margin)continue;
   let dx=Math.cos(t.angle),dy=Math.sin(t.angle);
   ctx.strokeStyle=filtered?(hit?'#6e459d':'#dce1e5'):t.color;ctx.lineWidth=hit&&filtered?Math.max(1.3/k,1.3):Math.max(.7/k,.7);ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(p.x+dx*5,p.y+dy*5);ctx.stroke();
   ctx.fillStyle=!hit?'#808793':t.status?'#a75f1e':'#244d64';ctx.font=font+'px sans-serif';ctx.save();ctx.translate(p.x+dx*8,p.y+dy*8);
   let flip=dx<0;ctx.rotate(t.angle+(flip?Math.PI:0));ctx.textAlign=flip?'right':'left';
   ctx.textBaseline='middle';ctx.fillText(label,0,0);ctx.restore();
 }
 ctx.restore();
 // Selection marker is screen-space, never adds a floating label that obscures the tree.
 if(selected){let [sx,sy]=screen(selected);if(sx>=0&&sx<=w&&sy>=0&&sy<=h){ctx.strokeStyle='#6d458f';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(sx,sy,Math.max(2,Math.min(6,3*k)),0,TAU);ctx.stroke();}}
 el('zoom').textContent=Math.round(scale*100)+'%';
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
 const p=coords(t),font=mode==='radial'?p.font:radialFont,goalScale=Math.max(13.5/font/base,scale);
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
function nearest(px,py,radius=12){let best=null,dist=radius;for(const t of tips){let [sx,sy]=screen(t),d=Math.hypot(sx-px,sy-py);if(d<dist){dist=d;best=t;}}return best;}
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
