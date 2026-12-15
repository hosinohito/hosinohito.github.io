(() => {
  'use strict';
  const waveMode=new URLSearchParams(location.search).get('wave');
  if(waveMode==='plain'||waveMode==='lighter')return;
  const layer=document.getElementById('effects');
  if(!layer || !window.MutationObserver)return;
  const canvas=document.createElement('canvas');
  const ctx=canvas.getContext('2d');
  if(!ctx)return;
  canvas.setAttribute('aria-hidden','true');
  canvas.style.cssText='position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:1';
  layer.prepend(canvas);

  const TURN=2*Math.PI, REACH=640, EPS=1e-6;
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const cross=(x,y,u,v)=>x*v-y*u;
  const bearing=(x,y)=>(Math.atan2(x,-y)+TURN)%TURN;
  const angleDelta=(a,b)=>(b-a+TURN)%TURN;
  let width=0,height=0,scale=0,frame=0,built=-Infinity,faces=[],pulses=[],obstacle=0;
  const rayCache=new Map();
  const welcome=document.querySelector('.welcome');
  let barrier=null,dirty=null,texts=[],closedCards=[],paintClips=null;
  const CACHE_ENTRIES=24;
  function fit(){
    const w=layer.clientWidth,h=layer.clientHeight,d=Math.min(1.5,window.devicePixelRatio||1);
    if(w===width&&h===height&&d===scale)return;
    width=w;height=h;scale=d;built=-Infinity;barrier=null;dirty=null;paintClips=null;
    for(const p of pulses)p.faces=null;
    canvas.width=Math.round(w*d);canvas.height=Math.round(h*d);
    ctx.setTransform(d,0,0,d,0,0);
    ctx.lineCap='butt';ctx.lineJoin='round';
  }
  const visible=r=>r.width>0&&r.height>0&&r.bottom>0&&r.top<height&&r.right>0&&r.left<width;
  function makeFaces(now){
    if(now-built<120)return faces;
    const oldFaces=faces,oldTexts=texts,oldCards=closedCards;
    built=now;faces=[];texts=[];closedCards=[];obstacle=0;
    const root=document.querySelector('.site-wrap')||document.body;
    const seen=new Set(), styles=new WeakMap(), clipping=new WeakMap(), states=new WeakMap();
    const screen={left:0,top:0,right:width,bottom:height};
    const cssOf=el=>{let s=styles.get(el);if(!s){s=getComputedStyle(el);styles.set(el,s);}return s;};
    const mask=(v)=>v&&v!=='none'&&v!=='auto';
    function alpha(color){
      if(!color)return 1;
      if(color==='transparent')return 0;
      const slash=color.match(/\/\s*([.\d]+)(%?)\s*\)$/);
      const legacy=color.match(/^rgba\([^,]+,[^,]+,[^,]+,\s*([.\d]+)(%?)\s*\)$/i);
      const m=slash||legacy;
      return m?Number(m[1])/(m[2]?100:1):1;
    }
    function paint(el){
      if(!el)return 1;
      if(states.has(el))return states.get(el);
      const css=cssOf(el), parent=paint(el.parentElement);
      const amount=css.opacity===''||css.opacity===undefined?1:Number(css.opacity);
      const filter=css.filter||'';
      const filterAlpha=[...filter.matchAll(/opacity\(\s*([.\d]+)(%?)\s*\)/g)]
        .reduce((n,m)=>n*Number(m[1])/(m[2]?100:1),1);
      const blurred=[...filter.matchAll(/blur\(\s*([.\d]+)px\s*\)/g)].some(m=>Number(m[1])>.6);
      // A clipped/masked shape isn't its layout rectangle. Don't add a false wall.
      const value=css.display==='none'||css.visibility!=='visible'||css.contentVisibility==='hidden'||
        el.hasAttribute('hidden')||mask(css.clipPath)||mask(css.clip)||mask(css.maskImage)||blurred
        ?0:parent*amount*filterAlpha;
      states.set(el,value);
      return value;
    }
    const clips=v=>/^(hidden|clip|auto|scroll)$/.test(v);
    function clipBounds(el){
      if(!el)return screen;
      if(clipping.has(el))return clipping.get(el);
      const parent=clipBounds(el.parentElement),css=cssOf(el);
      if(!clips(css.overflowX)&&!clips(css.overflowY)){clipping.set(el,parent);return parent;}
      const r=el.getBoundingClientRect();
      const left=r.left+el.clientLeft,top=r.top+el.clientTop;
      const b={
        left:clips(css.overflowX)?Math.max(parent.left,left):parent.left,
        right:clips(css.overflowX)?Math.min(parent.right,left+el.clientWidth):parent.right,
        top:clips(css.overflowY)?Math.max(parent.top,top):parent.top,
        bottom:clips(css.overflowY)?Math.min(parent.bottom,top+el.clientHeight):parent.bottom
      };
      clipping.set(el,b);return b;
    }
    let bounds=screen;
    function face(a,b,gain){
      // Clip a real edge rather than turning the clipped box into a new wall.
      let lo=0,hi=1;
      for(const [origin,end,min,max] of [[a.x,b.x,bounds.left,bounds.right],[a.y,b.y,bounds.top,bounds.bottom]]){
        const d=end-origin;
        if(Math.abs(d)<EPS){if(origin<min||origin>max)return;continue;}
        const l=(min-origin)/d,u=(max-origin)/d;
        lo=Math.max(lo,Math.min(l,u));hi=Math.min(hi,Math.max(l,u));
        if(lo>=hi)return;
      }
      if(lo>0||hi<1){
        const ref={a,b}; a=lerpFace(ref,lo);b=lerpFace(ref,hi);
      }
      if(Math.hypot(a.x-b.x,a.y-b.y)<.5)return;
      const key=[a.x,a.y,b.x,b.y].map(n=>Math.round(n*4)).join(':');
      if(seen.has(key))return;
      seen.add(key);faces.push({a,b,gain,obstacle});
    }
    function outline(r,css,enabled,gain){
      obstacle++;
      const [top,right,bottom,left]=enabled;
      const radius=value=>{
        const [p,q=p]=(value||'0').split(/\s+/);
        const px=(n,size)=>(parseFloat(n)||0)*(n.endsWith('%')?size/100:1);
        return [Math.max(0,px(p,r.width)),Math.max(0,px(q,r.height))];
      };
      const radii=[css.borderTopLeftRadius,css.borderTopRightRadius,css.borderBottomRightRadius,css.borderBottomLeftRadius].map(radius);
      const [tl,tr,br,bl]=radii;
      const size=Math.min(1,r.width/(tl[0]+tr[0]),r.width/(bl[0]+br[0]),r.height/(tl[1]+bl[1]),r.height/(tr[1]+br[1]));
      radii.forEach(pair=>{pair[0]*=size;pair[1]*=size;if(Math.min(...pair)<.65)pair.fill(0);});
      const point=(x,y,nx,ny)=>({x,y,nx,ny});
      const side=(x,y,u,v,nx,ny)=>face(point(x,y,nx,ny),point(u,v,nx,ny),gain);
      if(top)side(r.left+tl[0],r.top,r.right-tr[0],r.top,0,-1);
      if(right)side(r.right,r.top+tr[1],r.right,r.bottom-br[1],1,0);
      if(bottom)side(r.right-br[0],r.bottom,r.left+bl[0],r.bottom,0,1);
      if(left)side(r.left,r.bottom-bl[1],r.left,r.top+tl[1],-1,0);
      function corner([rx,ry],x,y,angle,on){
        if(!on||!rx||!ry)return;
        const steps=clamp(Math.ceil(Math.max(rx,ry)*.53),6,20);let previous=null;
        for(let k=0;k<=steps;k++){
          const a=angle+(Math.PI/2)*k/steps,ux=Math.cos(a),uy=Math.sin(a);
          const norm=Math.hypot(ux/rx,uy/ry);
          const q=point(x+rx*ux,y+ry*uy,ux/rx/norm,uy/ry/norm);
          if(previous)face(previous,q,gain);
          previous=q;
        }
      }
      corner(tl,r.left+tl[0],r.top+tl[1],Math.PI,top&&left);
      corner(tr,r.right-tr[0],r.top+tr[1],1.5*Math.PI,top&&right);
      corner(br,r.right-br[0],r.bottom-br[1],0,bottom&&right);
      corner(bl,r.left+bl[0],r.bottom-bl[1],.5*Math.PI,bottom&&left);
    }
    const hasBorder=(s,side,opacity)=>parseFloat(s['border'+side+'Width'])>0&&
      !['none','hidden'].includes(s['border'+side+'Style'])&&alpha(s['border'+side+'Color'])*opacity>=.07;
    for(const el of [root,...root.querySelectorAll('*')]){
      if(el.namespaceURI!=='http://www.w3.org/1999/xhtml'||el.closest('[hidden],#effects'))continue;
      const r=el.getBoundingClientRect();
      if(!visible(r))continue;
      const css=cssOf(el),opacity=paint(el);
      if(opacity<.07)continue;
      const sides=['Top','Right','Bottom','Left'].map(side=>hasBorder(css,side,opacity));
      if(!sides.some(Boolean))continue;
      const isCard=el.matches('.work-entry,.featured-entry,.activity-item,.side-panel,.note-entry,.ref-entry,.memory-entry');
      bounds=clipBounds(el.parentElement);
      outline(r,css,sides,isCard?1:.88);
      if(sides.every(Boolean)&&el.matches('.work-entry,.featured-entry,.activity-item')){
        const token=css.borderTopLeftRadius||'0';
        const radius=clamp((parseFloat(token)||0)*(token.includes('%')?Math.min(r.width,r.height)/100:1),0,Math.min(r.width,r.height)/2);
        closedCards.push({left:r.left,top:r.top,right:r.right,bottom:r.bottom,radius});
      }
    }
    // A rectangle for each laid-out line of a text run. No per-character collision.
    const range=document.createRange(), walk=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    for(let n;(n=walk.nextNode());){
      const value=n.data.trim(),el=n.parentElement;
      // Image placeholders remain in the DOM under the product photo.
      if(!value||!el||el.closest('script,style,svg,textarea,[hidden],[inert],#effects,.cover-fallback,.featured-symbol'))continue;
      if(!visible(el.getBoundingClientRect()))continue;
      const css=cssOf(el),opacity=paint(el);
      if(opacity*alpha(css.webkitTextFillColor||css.color)<.07)continue;
      const start=n.data.indexOf(value);
      range.setStart(n,start);range.setEnd(n,start+value.length);
      bounds=clipBounds(el);
      for(const r of range.getClientRects()){
        if(!visible(r)||r.width<3||r.height<3)continue;
        const paintedWidth=Math.min(r.right,bounds.right)-Math.max(r.left,bounds.left);
        const paintedHeight=Math.min(r.bottom,bounds.bottom)-Math.max(r.top,bounds.top);
        if(paintedWidth<3||paintedHeight<Math.max(3,r.height*.4))continue;
        outline(r,{},[true,true,true,true],.53);
        texts.push({left:Math.max(r.left,bounds.left),top:Math.max(r.top,bounds.top),
          right:Math.min(r.right,bounds.right),bottom:Math.min(r.bottom,bounds.bottom)});
      }
    }
    const samePoint=(a,b)=>a.x===b.x&&a.y===b.y&&a.nx===b.nx&&a.ny===b.ny;
    const unchanged=faces.length===oldFaces.length&&faces.every((f,i)=>{
      const old=oldFaces[i];
      return f.gain===old.gain&&f.obstacle===old.obstacle&&samePoint(f.a,old.a)&&samePoint(f.b,old.b);
    });
    if(unchanged)faces=oldFaces;
    else rayCache.clear();
    const sameRects=(a,b)=>a.length===b.length&&a.every((r,i)=>r.left===b[i].left&&r.top===b[i].top&&r.right===b[i].right&&r.bottom===b[i].bottom&&r.radius===b[i].radius);
    if(!sameRects(texts,oldTexts)||!sameRects(closedCards,oldCards))paintClips=null;
    return faces;
  }
  function lerpFace(f,t){
    const {a,b}=f, mix=(u,v)=>u+(v-u)*t;
    return {x:mix(a.x,b.x),y:mix(a.y,b.y),nx:mix(a.nx,b.nx),ny:mix(a.ny,b.ny)};
  }
  function cast(f,p,angle){
    return castUnit(f,p,Math.sin(angle),-Math.cos(angle));
  }
  function castUnit(f,p,ux,uy){
    const ax=f.a.x-p.x,ay=f.a.y-p.y;
    const dx=f.b.x-f.a.x,dy=f.b.y-f.a.y,den=cross(ux,uy,dx,dy);
    if(Math.abs(den)<EPS)return null;
    const t=cross(ax,ay,ux,uy)/den,d=cross(ax,ay,dx,dy)/den;
    return t>=-EPS&&t<=1+EPS&&d>.15?{t:clamp(t,0,1),d}:null;
  }
  // Angular sweep. Only the nearest face may receive the original pulse.
  function firstFaces(p,scene){
    const events=[];
    function add(a,b,f){if(b-a>EPS)events.push({a,f,on:true},{a:b,f,on:false});}
    for(const f of scene){
      if(Math.hypot(clamp(p.x,Math.min(f.a.x,f.b.x),Math.max(f.a.x,f.b.x))-p.x,clamp(p.y,Math.min(f.a.y,f.b.y),Math.max(f.a.y,f.b.y))-p.y)>REACH)continue;
      let a=bearing(f.a.x-p.x,f.a.y-p.y),b=bearing(f.b.x-p.x,f.b.y-p.y);
      if(angleDelta(a,b)>Math.PI)[a,b]=[b,a];
      if(a<=b)add(a,b,f);else{add(a,TURN,f);add(0,b,f);}
    }
    events.sort((u,v)=>u.a-v.a);
    const active=new Set(), spans=[];
    function nearest(a){
      let face=null,d=Infinity;
      const ux=Math.sin(a),uy=-Math.cos(a);
      for(const f of active){
        const hit=castUnit(f,p,ux,uy);
        if(hit&&hit.d<d){face=f;d=hit.d;}
      }
      return face;
    }
    function split(lo,hi,depth=0){
      const mid=(lo+hi)/2,f=nearest(mid);
      if(!f)return;
      // Inside an endpoint-delimited interval, the order can switch only where
      // real edges cross. Split exactly at crossings with the current winner.
      let at=Infinity;
      if(depth<12){
        const dx=f.b.x-f.a.x,dy=f.b.y-f.a.y;
        for(const other of active){
          if(other===f)continue;
          const ex=other.b.x-other.a.x,ey=other.b.y-other.a.y,den=cross(dx,dy,ex,ey);
          if(Math.abs(den)<EPS)continue;
          const ox=other.a.x-f.a.x,oy=other.a.y-f.a.y;
          const t=cross(ox,oy,ex,ey)/den,u=cross(ox,oy,dx,dy)/den;
          if(t<0||t>1||u<0||u>1)continue;
          const a=bearing(f.a.x+t*dx-p.x,f.a.y+t*dy-p.y);
          if(a>lo+EPS&&a<hi-EPS)at=Math.min(at,a);
        }
      }
      if(at<Infinity){split(lo,at,depth+1);split(at,hi,depth+1);return;}
      const last=spans[spans.length-1];
      if(last&&last.f===f&&Math.abs(last.hi-lo)<EPS)last.hi=hi;
      else spans.push({lo,hi,f});
    }
    let previous=0;
    for(let i=0;i<events.length;){
      const angle=events[i].a;
      if(active.size&&angle-previous>EPS)split(previous,angle);
      while(i<events.length&&events[i].a===angle){
        const e=events[i++]; if(e.on)active.add(e.f);else active.delete(e.f);
      }
      previous=angle;
    }
    return spans.map(({lo,hi,f})=>{
      const inset=Math.min(1e-8,(hi-lo)/8);
      const a=cast(f,p,lo+inset),b=cast(f,p,hi-inset);
      return a&&b?{a:lerpFace(f,a.t),b:lerpFace(f,b.t),gain:f.gain,obstacle:f.obstacle,lo,hi}:null;
    }).filter(Boolean);
  }
  function clip(p,f,r){
    const ax=f.a.x-p.x,ay=f.a.y-p.y,dx=f.b.x-f.a.x,dy=f.b.y-f.a.y;
    const mag=dx*dx+dy*dy;if(mag<EPS)return null;
    const proj=-(ax*dx+ay*dy)/mag, perp=cross(ax,ay,dx,dy)**2/mag;
    if(perp>=r*r)return null;
    const rr=Math.sqrt((r*r-perp)/mag),lo=Math.max(0,proj-rr),hi=Math.min(1,proj+rr);
    return lo<hi?{lo,hi,mag}:null;
  }
  function stroke(rgb,opacity,thickness){
    for(const [width,amount] of [[thickness*2.7,.24],[thickness,.76]]){
      ctx.strokeStyle='rgba('+rgb+','+opacity*amount+')';ctx.lineWidth=width;ctx.stroke();
    }
  }
  function shadowFront(p,r){
    const spans=[];
    for(const f of p.faces){
      const part=clip(p,f,r);if(!part)continue;
      const a=lerpFace(f,part.lo),b=lerpFace(f,part.hi);
      const seed=q=>({x:q.x-p.x,y:q.y-p.y,d:Math.hypot(q.x-p.x,q.y-p.y),angle:bearing(q.x-p.x,q.y-p.y)});
      let a1=seed(a),a2=seed(b);
      if(angleDelta(a1.angle,a2.angle)>Math.PI)[a1,a2]=[a2,a1];
      if(a1.angle<=a2.angle)spans.push({lo:a1.angle,hi:a2.angle,start:a1,end:a2});
      else spans.push({lo:a1.angle,hi:TURN,start:a1,end:null},{lo:0,hi:a2.angle,start:null,end:a2});
    }
    spans.sort((a,b)=>a.lo-b.lo);
    const merged=[];
    for(const span of spans){
      const last=merged[merged.length-1];
      if(last&&span.lo<=last.hi+.00005){
        if(span.hi>last.hi){last.hi=span.hi;last.end=span.end;}
      }else merged.push(span);
    }
    return merged;
  }

  // Trace the secondary fronts against the same boundaries as the direct front.
  // A small spatial index bounds the cost without throwing away active clicks.
  const CELL=72, LOSS=.64, MIN_GAIN=.048;
  let indexed=null, spatial=null;
  function sceneGrid(scene){
    if(scene===indexed)return spatial;
    indexed=scene;spatial=new Map();
    for(const f of scene){
      const x1=Math.floor(Math.min(f.a.x,f.b.x)/CELL),x2=Math.floor(Math.max(f.a.x,f.b.x)/CELL);
      const y1=Math.floor(Math.min(f.a.y,f.b.y)/CELL),y2=Math.floor(Math.max(f.a.y,f.b.y)/CELL);
      for(let y=y1;y<=y2;y++)for(let x=x1;x<=x2;x++){
        const key=x+':'+y;
        if(spatial.has(key))spatial.get(key).push(f);else spatial.set(key,[f]);
      }
    }
    return spatial;
  }
  function firstImpact(grid,x,y,vx,vy,budget){
    if(budget<.4)return null;
    const ox=x+.20*vx,oy=y+.20*vy;
    const probe={x:ox,y:oy}, angle=bearing(vx,vy), ux=Math.sin(angle),uy=-Math.cos(angle), seen=new Set();
    let ix=Math.floor(ox/CELL),iy=Math.floor(oy/CELL);
    const sx=Math.sign(vx),sy=Math.sign(vy);
    const strideX=Math.abs(vx)>EPS?CELL/Math.abs(vx):Infinity,strideY=Math.abs(vy)>EPS?CELL/Math.abs(vy):Infinity;
    let rx=strideX===Infinity?Infinity:((ix+(sx>0?1:0))*CELL-ox)/vx;
    let ry=strideY===Infinity?Infinity:((iy+(sy>0?1:0))*CELL-oy)/vy;
    let best=budget-.20,hit=null;
    while(true){
      for(const f of grid.get(ix+':'+iy)||[]){
        if(seen.has(f))continue;
        seen.add(f);
        const q=castUnit(f,probe,ux,uy);
        if(q&&q.d<best){
          best=q.d;
          hit={...lerpFace(f,q.t),gain:f.gain,obstacle:f.obstacle,d:q.d+.20};
        }
      }
      if(Math.min(rx,ry)>=best)break;
      if(rx<ry){ix+=sx;rx+=strideX;}
      else if(ry<rx){iy+=sy;ry+=strideY;}
      else{ix+=sx;iy+=sy;rx+=strideX;ry+=strideY;}
    }
    return hit;
  }
  function bounced(vx,vy,nx,ny){
    const length=Math.hypot(nx,ny);
    if(length<EPS)return [vx,vy];
    nx/=length;ny/=length;
    const dot=vx*nx+vy*ny;
    return [vx-2*dot*nx,vy-2*dot*ny];
  }
  function traceRay(grid,x,y,vx,vy,at,gain,phase,origin){
    const legs=[];
    while(at<REACH&&gain>=MIN_GAIN){
      const hit=firstImpact(grid,x,y,vx,vy,REACH-at);
      const end=hit?at+hit.d:REACH;
      legs.push({x,y,vx,vy,at,end,gain,hit,phase,origin});
      if(!hit)break;
      [vx,vy]=bounced(vx,vy,hit.nx,hit.ny);
      origin=hit.obstacle;
      x=hit.x;y=hit.y;at=end;phase++;
      gain*=LOSS*hit.gain;
    }
    return legs;
  }
  function fan(grid,x,y,angle,dir,spread,at,gain,phase){
    const rays=[],count=clamp(Math.ceil(spread*21),7,30);
    for(let i=0;i<=count;i++){
      const a=angle+dir*spread*(i+.10)/(count+.20);
      rays.push(traceRay(grid,x,y,Math.sin(a),-Math.cos(a),at,gain,phase,null));
    }
    return rays;
  }
  function propagation(p,scene){
    const grid=sceneGrid(scene),bundles=[],started=new Set();
    const add=(rays,skip)=>{
      let begins=Infinity;
      for(const ray of rays)if(ray[skip])begins=Math.min(begins,ray[skip].at);
      bundles.push({rays,skip,begins});
    };
    for(const f of p.faces){
      const count=clamp(Math.ceil(Math.hypot(f.b.x-f.a.x,f.b.y-f.a.y)/4.5),2,72),rays=[];
      for(let i=0;i<=count;i++){
        const a=lerpFace(f,i/count),dx=a.x-p.x,dy=a.y-p.y,d=Math.hypot(dx,dy);
        if(d<.15||d>=REACH){rays.push([]);continue;}
        const [vx,vy]=bounced(dx/d,dy/d,a.nx,a.ny);
        rays.push(traceRay(grid,a.x,a.y,vx,vy,d,.87*f.gain,1,f.obstacle));
      }
      add(rays,0);
    }

    const spans=shadowFront(p,REACH);
    for(const {start,end} of spans)for(const [q,dir] of [[start,1],[end,-1]]){
      if(!q||q.d>REACH-6)continue;
      // The first visible edge arc is still drawn analytically so it joins the
      // original crest. Its samples are traced here for subsequent contacts.
      add(fan(grid,p.x+q.x,p.y+q.y,q.angle,dir,1.40,q.d,.68,1),1);
    }

    // Where neighboring secondary rays straddle an obstacle edge, that edge
    // can radiate into the shadow too. Group contacts by position and arrival
    // so an edge is not restarted by every sample along its rounded outline.
    for(let i=0;i<bundles.length;i++){
      const rays=bundles[i].rays;
      for(let j=1;j<rays.length;j++)for(let depth=0;depth<Math.max(rays[j-1].length,rays[j].length);depth++){
        const left=rays[j-1][depth],right=rays[j][depth];
        if(!left||!right||Math.abs(left.at-right.at)>35||Math.hypot(left.x-right.x,left.y-right.y)>35)continue;
        const leftHit=left.hit?.obstacle,rightHit=right.hit?.obstacle;
        if(leftHit===rightHit)continue;
        for(const [ray,neighbor] of [[left,right],[right,left]]){
          if(!ray.hit||ray.end>=neighbor.end+7)continue;
          const strength=ray.gain*.35;
          if(strength<MIN_GAIN||ray.end>REACH-7)continue;
          const n=neighbor.end>ray.end?ray.end-neighbor.at:neighbor.end-neighbor.at;
          const gapX=neighbor.x+Math.max(0,n)*neighbor.vx-ray.hit.x;
          const gapY=neighbor.y+Math.max(0,n)*neighbor.vy-ray.hit.y;
          const dir=cross(ray.vx,ray.vy,gapX,gapY)>=0?1:-1;
          const key=[Math.round(ray.hit.x/9),Math.round(ray.hit.y/9),Math.round(ray.end/14),dir].join(':');
          if(started.has(key))continue;
          started.add(key);
          add(fan(grid,ray.hit.x,ray.hit.y,bearing(ray.vx,ray.vy),dir,1.03,ray.end,strength,ray.phase+1),0);
        }
      }
    }
    let lastEdge=0;
    for(const {a,b} of p.faces)lastEdge=Math.max(lastEdge,Math.hypot(a.x-p.x,a.y-p.y),Math.hypot(b.x-p.x,b.y-p.y));
    return {grid,bundles,limits:new Map(),fullShadow:spans,lastEdge};
  }
  function limitEdge(p,edge,x,y){
    const vx=x-edge.x,vy=y-edge.y,d=Math.hypot(vx,vy);
    if(d<=.38)return true;
    const angle=bearing(vx,vy),key=[Math.round(edge.x*2),Math.round(edge.y*2),Math.round(angle*400)].join(':');
    const cache=p.chain.limits;
    let limit=cache.get(key);
    if(limit===undefined){
      const hit=firstImpact(p.chain.grid,p.x+edge.x,p.y+edge.y,vx/d,vy/d,REACH-edge.d);
      limit=hit?hit.d:Infinity;cache.set(key,limit);
    }
    return d<=limit+.15;
  }
  function drawPropagation(p,r,rgb,opacity,sigma){
    const lanes=new Map(),tint=rgb.split(',').map(v=>Math.round(Number(v)*.9)).join(',');
    for(const {rays,skip,begins} of p.chain.bundles){
      if(r<begins)continue;
      let previous=null;
      for(const ray of rays){
        let current=null;
        for(let i=skip;i<ray.length;i++){
          const a=ray[i];if(r<a.at)break;if(r>=a.end)continue;
          const t=r-a.at;
          current={x:a.x+t*a.vx,y:a.y+t*a.vy,phase:a.phase,origin:a.origin,gain:a.gain};
          break;
        }
        if(current&&previous&&current.phase===previous.phase&&current.origin===previous.origin&&
           Math.hypot(current.x-previous.x,current.y-previous.y)<Math.max(16,r*.15)){
          const key=Math.max(1,Math.round(Math.min(current.gain,previous.gain)*16));
          if(!lanes.has(key))lanes.set(key,[]);
          lanes.get(key).push([previous,current]);
        }
        previous=current;
      }
    }
    for(const [key,lines] of lanes){
      ctx.beginPath();let last=null;
      for(const [a,b] of lines){
        if(last!==a)ctx.moveTo(a.x,a.y);
        ctx.lineTo(b.x,b.y);last=b;
      }
      stroke(tint,opacity*key/16,clamp(1.5*sigma,1,5.6));
    }
  }
  function directClip(p,faces){
    if(!faces.length)return '';
    // This polygon is absolute in space around the click, not set by the
    // animated crest angle. It clips the entire Gaussian cross-section.
    const points=[],outer=1000;
    function open(lo,hi){
      if(hi-lo<1e-8)return;
      const count=Math.ceil((hi-lo)/(Math.PI/6));
      for(let k=0;k<=count;k++){
        const a=lo+(hi-lo)*k/count;
        points.push([outer*Math.sin(a),-outer*Math.cos(a)]);
      }
    }
    let angle=0;
    for(const f of faces){
      open(angle,f.lo);
      points.push([f.a.x-p.x,f.a.y-p.y],[f.b.x-p.x,f.b.y-p.y]);
      angle=f.hi;
    }
    open(angle,TURN);
    if(points.length<3)return '';
    const fmt=n=>Math.abs(n)<.005?'50%':'calc(50% '+(n<0?'-':'+')+' '+Math.abs(n).toFixed(2)+'px)';
    return 'polygon('+points.map(([x,y])=>fmt(x)+' '+fmt(y)).join(',')+')';
  }
  // Pick the leading point reached along this ray by either edge wave.
  // On the shadow boundary the edge and original circle are tangent at r.
  function edgeRadius(p,edge,ux,uy,r){
    if(!edge||r-edge.d<.005)return null;
    const proj=edge.x*ux+edge.y*uy;
    const side=edge.x*uy-edge.y*ux,discriminant=(r-edge.d)**2-side*side;
    if(discriminant<0)return null;
    const result=proj+Math.sqrt(discriminant);
    return result>0&&limitEdge(p,edge,ux*result,uy*result)?result:null;
  }
  function connectedDiffraction(p,spans,r,rgb,opacity,sigma){
    if(!spans.length)return;
    const sectors=spans.slice();
    if(sectors.length>1 && sectors[0].lo===0 && sectors[sectors.length-1].hi===TURN){
      const head=sectors.shift(),tail=sectors.pop();
      sectors.push({lo:tail.lo,hi:head.hi+TURN,start:tail.start,end:head.end});
    }
    if(sectors.length===1&&sectors[0].hi-sectors[0].lo>=TURN-1e-5)return;
    ctx.beginPath();
    let any=false;
    for(const {lo,hi,start,end} of sectors){
      let down=false,last=0;
      const a=lo,b=hi;
      const count=clamp(Math.ceil((b-a)*r/1.05),3,440);
      for(let i=0;i<=count;i++){
        const angle=a+(b-a)*i/count,ux=Math.sin(angle),uy=-Math.cos(angle);
        const reach=Math.max(edgeRadius(p,start,ux,uy,r)??0,edgeRadius(p,end,ux,uy,r)??0);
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
  // The introductory panel is a closed region, not an aperture. Clip both
  // the broad incident crest and every later bounce on the origin's side.
  function roundedOutline(box,x=0,y=0){
    const l=box.left+x,t=box.top+y,r=box.right+x,b=box.bottom+y,c=box.radius;
    if(!c)return 'M'+l+' '+t+'H'+r+'V'+b+'H'+l+'Z';
    const arc='A'+c+' '+c+' 0 0 1 ';
    return 'M'+(l+c)+' '+t+'H'+(r-c)+arc+r+' '+(t+c)+
      'V'+(b-c)+arc+(r-c)+' '+b+'H'+(l+c)+arc+l+' '+(b-c)+
      'V'+(t+c)+arc+(l+c)+' '+t+'Z';
  }
  function welcomeMask(){
    if(barrier||!welcome)return barrier;
    const r=welcome.getBoundingClientRect(),css=getComputedStyle(welcome);
    if(!(r.width>0&&r.height>0))return null;
    const token=css.borderTopLeftRadius||'0';
    const rad=(parseFloat(token)||0)*(token.includes('%')?Math.min(r.width,r.height)/100:1);
    barrier={left:r.left,top:r.top,right:r.right,bottom:r.bottom,radius:clamp(rad,0,Math.min(r.width,r.height)/2)};
    const inner=roundedOutline(barrier);
    barrier.inside=new Path2D(inner);
    barrier.outside=new Path2D('M0 0H'+width+'V'+height+'H0Z'+inner);
    return barrier;
  }
  function isInside(p,b){
    if(p.x<b.left||p.x>b.right||p.y<b.top||p.y>b.bottom)return false;
    const r=b.radius,dx=p.x-clamp(p.x,b.left+r,b.right-r),dy=p.y-clamp(p.y,b.top+r,b.bottom-r);
    return dx*dx+dy*dy<=r*r;
  }
  function textExterior(boxes){
    const path=new Path2D();
    path.rect(0,0,width,height);
    // Union the rectangular text areas so an overlapping pair does not open
    // a hole in the even-odd paint clip.
    const ys=[...new Set(boxes.flatMap(b=>[b.top,b.bottom]))].sort((a,b)=>a-b);
    for(let i=1;i<ys.length;i++){
      const y=ys[i-1],next=ys[i];
      const spans=boxes.filter(b=>b.top<=y&&b.bottom>=next).sort((a,b)=>a.left-b.left);
      let left=0,right=-1;
      for(const b of spans){
        if(b.left<=right)right=Math.max(right,b.right);
        else{
          if(right>left)path.rect(left,y,right-left,next-y);
          left=b.left;right=b.right;
        }
      }
      if(right>left)path.rect(left,y,right-left,next-y);
    }
    return path;
  }
  function visiblePaintClips(){
    if(paintClips)return paintClips;
    const outside='M0 0H'+width+'V'+height+'H0Z';
    paintClips={
      textOutside:texts.length?textExterior(texts):null,
      cardsOutside:closedCards.length?new Path2D(outside+closedCards.map(r=>roundedOutline(r)).join('')):null,
      cards:closedCards.map(r=>({r,inside:new Path2D(roundedOutline(r))})),
    };
    return paintClips;
  }
  function clipScatteredPaint(p,region){
    const scene=visiblePaintClips();
    if(region)ctx.clip(isInside(p,region)?region.inside:region.outside,'evenodd');
    const card=scene.cards.find(c=>isInside(p,c.r));
    if(card)ctx.clip(card.inside);
    else if(scene.cardsOutside)ctx.clip(scene.cardsOutside,'evenodd');
    if(scene.textOutside){
      // A click *on* a text region still has a visible origin.
      const contains=b=>p.x>=b.left&&p.x<=b.right&&p.y>=b.top&&p.y<=b.bottom;
      if(texts.some(contains)){
        if(p.textScene!==scene){p.textScene=scene;p.textClip=textExterior(texts.filter(b=>!contains(b)));}
        ctx.clip(p.textClip,'evenodd');
      }else ctx.clip(scene.textOutside,'evenodd');
    }
  }
  function expandDirty(p,r,sigma){
    const reach=r+4*sigma+6;
    const l=Math.max(0,Math.floor(p.x-reach)),t=Math.max(0,Math.floor(p.y-reach));
    const b=Math.min(height,Math.ceil(p.y+reach)),right=Math.min(width,Math.ceil(p.x+reach));
    if(right<=l||b<=t)return;
    if(!dirty)dirty={l,t,right,b};
    else {dirty.l=Math.min(dirty.l,l);dirty.t=Math.min(dirty.t,t);dirty.right=Math.max(dirty.right,right);dirty.b=Math.max(dirty.b,b);}
  }
  function render(now){
    frame=0;
    if(!canvas.isConnected)return;
    fit();
    if(dirty)ctx.clearRect(dirty.l,dirty.t,dirty.right-dirty.l,dirty.b-dirty.t);
    dirty=null;
    const region=welcomeMask();
    pulses=pulses.filter(p=>p.el.isConnected);
    for(const p of pulses){
      const s=p.el.style,r=parseFloat(s.getPropertyValue('--wave-radius'));
      const opacity=parseFloat(s.getPropertyValue('--wave-opacity'));
      if(!Number.isFinite(r)||r<2||opacity<=0)continue;
      if(!p.faces){
        const scene=makeFaces(now),key=p.x+':'+p.y;
        let entry=rayCache.get(key);
        if(entry)rayCache.delete(key);
        else {
          p.faces=firstFaces(p,scene);
          entry={faces:p.faces,chain:propagation(p,scene),clip:directClip(p,p.faces)};
        }
        rayCache.set(key,entry);
        if(rayCache.size>CACHE_ENTRIES)rayCache.delete(rayCache.keys().next().value);
        p.faces=entry.faces;p.chain=entry.chain;p.el.style.clipPath=entry.clip;
      }
      const rgb=s.getPropertyValue('--wave-rgb'),sigma=parseFloat(s.getPropertyValue('--wave-sigma'));
      const spans=r>=p.chain.lastEdge?p.chain.fullShadow:shadowFront(p,r);
      if(opacity>.008){
        expandDirty(p,r,sigma);
        ctx.save();clipScatteredPaint(p,region);
        connectedDiffraction(p,spans,r,rgb,opacity,sigma);
        drawPropagation(p,r,rgb,opacity,sigma);
        ctx.restore();
      }
    }
    if(pulses.length)frame=requestAnimationFrame(render);
  }
  new MutationObserver(records=>{
    for(const record of records)for(const el of record.addedNodes){
      if(el.nodeType!==1||!el.isConnected||!el.classList.contains('click-ripple'))continue;
      if(!canvas.isConnected)layer.prepend(canvas);
      // Each wave lives until its own fade completes, even during a burst.
      pulses.push({el,x:parseFloat(el.style.left),y:parseFloat(el.style.top),faces:null});
    }
    if(!frame&&pulses.length)frame=requestAnimationFrame(render);
  }).observe(layer,{childList:true});
  function layoutChanged(){
    built=-Infinity;barrier=null;
    for(const p of pulses)p.faces=null;
  }
  window.addEventListener('scroll',layoutChanged,{passive:true});
  if(welcome&&typeof ResizeObserver==='function')new ResizeObserver(layoutChanged).observe(welcome);
})();
