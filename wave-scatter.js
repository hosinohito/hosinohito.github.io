(() => {
  'use strict';
  if(new URLSearchParams(location.search).get('wave')!=='reflect')return;
  const layer=document.getElementById('effects');
  if(!layer || !window.MutationObserver)return;
  const canvas=document.createElement('canvas');
  const ctx=canvas.getContext('2d');
  if(!ctx)return;
  canvas.setAttribute('aria-hidden','true');
  canvas.style.cssText='position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:1';
  layer.prepend(canvas);

  let width=0,height=0,scale=1,frame=0,lastGeometry=-Infinity,lastX=Infinity,lastY=Infinity,segments=[],corners=[],pulses=[];
  const LIMIT=180;
  const MAX_PULSES=10;
  const MAX_HITS=14;
  const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
  function fit(){
    const w=layer.clientWidth,h=layer.clientHeight,d=Math.min(1.5,window.devicePixelRatio||1);
    if(w===width&&h===height&&d===scale)return;
    width=w;height=h;scale=d;
    canvas.width=Math.round(w*d);canvas.height=Math.round(h*d);
    ctx.setTransform(d,0,0,d,0,0);
    lastGeometry=-Infinity;
  }
  const visible=r=>r.width>1&&r.height>1&&r.bottom>0&&r.top<height&&r.right>0&&r.left<width;
  function collect(now,x,y){
    if(now-lastGeometry<400&&Math.hypot(x-lastX,y-lastY)<32)return;
    lastGeometry=now;lastX=x;lastY=y;
    segments=[];corners=[];
    const seen=new Set();
    function add(axis,v,a,b,gain,edges){
      if(segments.length>=420 || b-a<4)return;
      const key=[axis,v,a,b].map(n=>typeof n==='number'?Math.round(n):n).join(':');
      if(seen.has(key))return;
      seen.add(key);segments.push({axis,v,a,b,gain,edges});
    }
    const curve=(pair,x,y,angle,enabled,gain=.9)=>{
      const [rx,ry]=pair;
      if(!enabled||!rx||!ry||corners.length>=100)return;
      const points=[];
      for(let i=0;i<=12;i++){
        const a=angle+Math.PI*i/24;
        const nx=Math.cos(a)/rx,ny=Math.sin(a)/ry, l=Math.hypot(nx,ny);
        points.push({x:x+rx*Math.cos(a),y:y+ry*Math.sin(a),nx:nx/l,ny:ny/l});
      }
      corners.push({points,gain});
    };
    for(const el of document.querySelectorAll('.site-wrap,header,nav,section,aside,article,hr,button,.welcome-links a,.window-bar,.work-entry,.reference-card')){
      const r=el.getBoundingClientRect();
      if(!visible(r))continue;
      const css=getComputedStyle(el);
      if(css.visibility!=='visible'||css.opacity==='0')continue;
      const top=parseFloat(css.borderTopWidth)>0, right=parseFloat(css.borderRightWidth)>0;
      const bottom=parseFloat(css.borderBottomWidth)>0, left=parseFloat(css.borderLeftWidth)>0;
      const radius=value=>{
        const [p,q=p]=(value||'0').split(/\s+/);
        const px=(n,size)=>(parseFloat(n)||0)*(n.endsWith('%')?size/100:1);
        return [px(p,r.width),px(q,r.height)];
      };
      const radii=[css.borderTopLeftRadius,css.borderTopRightRadius,css.borderBottomRightRadius,css.borderBottomLeftRadius].map(radius);
      const [tl,tr,br,bl]=radii;
      const size=Math.min(1,r.width/(tl[0]+tr[0]),r.width/(bl[0]+br[0]),r.height/(tl[1]+bl[1]),r.height/(tr[1]+br[1]));
      radii.forEach(pair=>{pair[0]*=size;pair[1]*=size; if(Math.min(...pair)<2)pair.fill(0);});
      if(top)add('h',r.top,r.left+tl[0],r.right-tr[0],.9,!tl[0]&&!tr[0]);
      if(bottom)add('h',r.bottom,r.left+bl[0],r.right-br[0],.9,!bl[0]&&!br[0]);
      if(left)add('v',r.left,r.top+tl[1],r.bottom-bl[1],.9,!tl[1]&&!bl[1]);
      if(right)add('v',r.right,r.top+tr[1],r.bottom-br[1],.9,!tr[1]&&!br[1]);
      curve(tl,r.left+tl[0],r.top+tl[1],Math.PI,top&&left);
      curve(tr,r.right-tr[0],r.top+tr[1],1.5*Math.PI,top&&right);
      curve(br,r.right-br[0],r.bottom-br[1],0,bottom&&right);
      curve(bl,r.left+bl[0],r.bottom-bl[1],.5*Math.PI,bottom&&left);
    }
    const root=document.querySelector('.site-wrap')||document.body;
    const range=document.createRange();
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    const nearby=[];
    for(let i=0,node;(node=walker.nextNode())&&i<700;i++){
      const el=node.parentElement,txt=node.data.trim();
      if(!txt||!el||el.closest('script,style,svg,textarea,[hidden],[inert]'))continue;
      const box=el.getBoundingClientRect();
      if(!visible(box))continue;
      const d=Math.hypot(clamp(x,box.left,box.right)-x,clamp(y,box.top,box.bottom)-y);
      if(d<135&&getComputedStyle(el).visibility==='visible')nearby.push({node,d});
    }
    nearby.sort((a,b)=>a.d-b.d);
    const graphemes=typeof Intl.Segmenter==='function'?new Intl.Segmenter('ja',{granularity:'grapheme'}):null;
    let glyphs=0;
    for(const {node} of nearby.slice(0,28)){
      let offset=0;
      for(const item of graphemes?graphemes.segment(node.data):Array.from(node.data)){
        const ch=typeof item==='string'?item:item.segment;
        const start=offset;offset+=ch.length;if(!ch.trim())continue;
        range.setStart(node,start);range.setEnd(node,offset);
        const r=range.getBoundingClientRect();
        if(!visible(r)||Math.hypot(clamp(x,r.left,r.right)-x,clamp(y,r.top,r.bottom)-y)>125)continue;
        const x1=r.left+.07*r.width,x2=r.right-.07*r.width;
        const y1=r.top+.18*r.height,y2=r.bottom-.18*r.height;
        const radius=Math.min(3,(x2-x1)*.23,(y2-y1)*.22);
        add('h',y1,x1+radius,x2-radius,.67,false);
        add('h',y2,x1+radius,x2-radius,.67,false);
        add('v',x1,y1+radius,y2-radius,.67,false);
        add('v',x2,y1+radius,y2-radius,.67,false);
        curve([radius,radius],x1+radius,y1+radius,Math.PI,true,.68);
        curve([radius,radius],x2-radius,y1+radius,1.5*Math.PI,true,.68);
        curve([radius,radius],x2-radius,y2-radius,0,true,.68);
        curve([radius,radius],x1+radius,y2-radius,.5*Math.PI,true,.68);
        if(++glyphs>=36)return;
      }
    }
  }
  function targets(x,y,now){
    collect(now,x,y);
    return segments.map(s=>{
      const axis=s.axis==='h', across=axis?y:x, along=axis?x:y;
      const n=Math.sign(across-s.v), offset=Math.abs(across-s.v);
      return {...s,n,offset,along,dist:Math.hypot(offset,clamp(along,s.a,s.b)-along)};
    }).filter(s=>s.offset>2&&s.dist<LIMIT)
      .sort((a,b)=>a.dist/a.gain-b.dist/b.gain).slice(0,MAX_HITS);
  }
  function stroke(rgb,opacity,thickness){
    for(const [width,amount] of [[thickness*2.7,.25],[thickness,.75]]){
      ctx.strokeStyle='rgba('+rgb+','+opacity*amount+')';
      ctx.lineWidth=width;ctx.stroke();
    }
  }
  function reflect(s,r,rgb,alpha,thickness){
    if(r<=s.dist)return;
    const cap=Math.acos(clamp(s.offset/r,0,1));
    const lo=Math.max(-cap,Math.atan2(s.a-s.along,s.offset));
    const hi=Math.min(cap,Math.atan2(s.b-s.along,s.offset));
    if(hi<=lo)return;
    ctx.beginPath();
    const pieces=Math.max(2,Math.ceil((hi-lo)*r/7));
    for(let i=0;i<=pieces;i++){
      const angle=lo+(hi-lo)*i/pieces;
      const u=s.along+r*Math.sin(angle), v=s.v+s.n*(r*Math.cos(angle)-s.offset);
      const x=s.axis==='h'?u:v, y=s.axis==='h'?v:u;
      if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
    }
    stroke(rgb,alpha*s.gain,thickness);
  }
  function cornerTargets(p){
    return corners.map(({points,gain})=>{
      const dist=Math.min(...points.map(q=>Math.hypot(q.x-p.x,q.y-p.y)));
      return {points,gain,dist};
    }).filter(c=>c.dist<LIMIT).sort((a,b)=>a.dist/a.gain-b.dist/b.gain).slice(0,18);
  }
  function cornerReflection(c,p,r,rgb,alpha,thickness){
    if(r<=c.dist)return;
    ctx.beginPath();
    let down=false;
    for(const q of c.points){
      const x=q.x-p.x,y=q.y-p.y,d=Math.hypot(x,y);
      if(d<.5||d>r){down=false;continue;}
      const dot=(x*q.nx+y*q.ny)/d;
      const t=r-d, vx=x/d-2*dot*q.nx,vy=y/d-2*dot*q.ny;
      const px=q.x+t*vx,py=q.y+t*vy;
      if(down)ctx.lineTo(px,py);else ctx.moveTo(px,py);
      down=true;
    }
    stroke(rgb,alpha*c.gain,thickness);
  }
  const turn=2*Math.PI;
  const bearing=(x,y)=>(Math.atan2(x,-y)+turn)%turn;
  function shadowIntervals(p,r){
    const spans=[];
    function block(x1,y1,x2,y2){
      x1-=p.x;y1-=p.y;x2-=p.x;y2-=p.y;
      const dx=x2-x1,dy=y2-y1,a=dx*dx+dy*dy;
      if(a<.001)return;
      const mid=-(x1*dx+y1*dy)/a, side=(x1*dy-y1*dx)**2/a;
      if(side>=r*r)return;
      const range=Math.sqrt((r*r-side)/a);
      const lo=Math.max(0,mid-range),hi=Math.min(1,mid+range);
      if(lo>=hi)return;
      function seed(t){
        const x=x1+dx*t,y=y1+dy*t;
        return {x,y,d:Math.hypot(x,y),angle:bearing(x,y)};
      }
      let a1=seed(lo),a2=seed(hi);
      if((a2.angle-a1.angle+turn)%turn>Math.PI)[a1,a2]=[a2,a1];
      if(a1.angle<=a2.angle)spans.push({lo:a1.angle,hi:a2.angle,start:a1,end:a2});
      else spans.push({lo:a1.angle,hi:turn,start:a1,end:null},{lo:0,hi:a2.angle,start:null,end:a2});
    }
    for(const s of p.targets){
      if(s.axis==='h')block(s.a,s.v,s.b,s.v);else block(s.v,s.a,s.v,s.b);
    }
    for(const c of p.corners)for(let i=1;i<c.points.length;i++){
      const a=c.points[i-1],b=c.points[i];block(a.x,a.y,b.x,b.y);
    }
    spans.sort((a,b)=>a.lo-b.lo);
    const merged=[];
    for(const span of spans){
      const last=merged[merged.length-1];
      if(last&&span.lo<=last.hi+1e-5){
        if(span.hi>last.hi){last.hi=span.hi;last.end=span.end;}
      }else merged.push(span);
    }
    return merged;
  }
  function maskIncident(p,spans){
    if(!spans.length)return;
    const unit=n=>(n*180/Math.PI).toFixed(3)+'deg';
    const stops=[];let previous=0;
    for(const {lo,hi} of spans){
      if(lo>previous)stops.push('#000 '+unit(previous)+' '+unit(lo));
      stops.push('transparent '+unit(lo)+' '+unit(hi));previous=hi;
    }
    if(previous<turn)stops.push('#000 '+unit(previous)+' 360deg');
    const mask='conic-gradient('+stops.join(',')+')';
    if(mask!==p.mask){p.el.style.maskImage=mask;p.mask=mask;}
  }
  // Pick the leading point reached along this ray by either edge wave.
  // On the shadow boundary the edge and original circle are tangent at r.
  function edgeRadius(edge,ux,uy,r){
    if(!edge||r-edge.d<.005)return null;
    const proj=edge.x*ux+edge.y*uy;
    const side=edge.x*uy-edge.y*ux,discriminant=(r-edge.d)**2-side*side;
    if(discriminant<0)return null;
    const result=proj+Math.sqrt(discriminant);
    return result>0?result:null;
  }
  function connectedDiffraction(p,spans,r,rgb,opacity,sigma){
    if(!spans.length)return;
    const sectors=spans.slice();
    if(sectors.length>1 && sectors[0].lo===0 && sectors[sectors.length-1].hi===turn){
      const head=sectors.shift(),tail=sectors.pop();
      sectors.push({lo:tail.lo,hi:head.hi+turn,start:tail.start,end:head.end});
    }
    if(sectors.length===1&&sectors[0].hi-sectors[0].lo>=turn-1e-5)return;
    ctx.beginPath();
    let any=false;
    for(const {lo,hi,start,end} of sectors){
      let down=false,last=0;
      const extra=Math.min(.8/r,.012);
      const left=start&&r-start.d>.005,right=end&&r-end.d>.005;
      const a=lo-(left?extra:0),b=hi+(right?extra:0);
      const count=clamp(Math.ceil((b-a)*r/1.05),3,440);
      for(let i=0;i<=count;i++){
        const angle=a+(b-a)*i/count,ux=Math.sin(angle),uy=-Math.cos(angle);
        const reach=angle<lo||angle>hi?r:Math.max(edgeRadius(start,ux,uy,r)??0,edgeRadius(end,ux,uy,r)??0);
        if(!reach){down=false;continue;}
        const x=p.x+ux*reach,y=p.y+uy*reach;
        if(down&&Math.abs(reach-last)<Math.max(15,3*sigma))ctx.lineTo(x,y);
        else ctx.moveTo(x,y);
        any=true;down=true;last=reach;
      }
    }
    if(!any)return;
    // A soft crest matches the primary ring at the shared endpoints.
    stroke(rgb,opacity,Math.max(.8,2.1*sigma));
  }
  function render(now){
    frame=0;
    if(!canvas.isConnected)return;
    fit();ctx.clearRect(0,0,width,height);
    pulses=pulses.filter(p=>p.el.isConnected);
    for(const p of pulses){
      const style=p.el.style;
      const r=parseFloat(style.getPropertyValue('--wave-radius'));
      const opacity=parseFloat(style.getPropertyValue('--wave-opacity'));
      if(!Number.isFinite(r)||r<2||opacity<=0)continue;
      if(!p.targets){p.targets=targets(p.x,p.y,now);p.corners=cornerTargets(p);}
      const spans=shadowIntervals(p,r);
      maskIncident(p,spans);
      if(opacity<.008)continue;
      const baseColor=style.getPropertyValue('--wave-rgb');
      const rgb=baseColor.split(',').map(v=>Math.round(Number(v)*.9)).join(',');
      const sigma=parseFloat(style.getPropertyValue('--wave-sigma'));
      const thickness=clamp(1.55*sigma,1.15,5);
      connectedDiffraction(p,spans,r,baseColor,opacity,sigma);
      // Reflections keep the normal of each sample along a rounded boundary.
      for(const c of p.corners)cornerReflection(c,p,r,rgb,opacity*.86,thickness);
      for(const s of p.targets)reflect(s,r,rgb,opacity*.85,thickness);
    }
    if(pulses.length)frame=requestAnimationFrame(render);
  }
  function observe(records){
    for(const record of records)for(const el of record.addedNodes){
      if(el.nodeType!==1||!el.isConnected||!el.classList.contains('click-ripple'))continue;
      pulses=pulses.filter(p=>p.el.isConnected);
      // Never leave a ripple running without its collision mask during rapid clicks.
      if(pulses.length>=MAX_PULSES)pulses.shift().el.remove();
      pulses.push({el,x:parseFloat(el.style.left),y:parseFloat(el.style.top),targets:null});
    }
    if(!frame&&pulses.length)frame=requestAnimationFrame(render);
  }
  // The effect toggle clears the layer; restore only this inert canvas on demand.
  new MutationObserver(records=>{
    if(!canvas.isConnected && records.some(r=>[...r.addedNodes].some(n=>n.nodeType===1&&n.classList.contains('click-ripple'))))layer.prepend(canvas);
    observe(records);
  }).observe(layer,{childList:true});
  window.addEventListener('scroll',()=>{
    lastGeometry=-Infinity;
    // Existing contacts are viewport-relative, so do not move them onto other text.
    for(const p of pulses)p.el.remove();
    pulses=[];
    if(frame){cancelAnimationFrame(frame);frame=0;}
    ctx.clearRect(0,0,width,height);
  },{passive:true});
})();
