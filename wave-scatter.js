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

  let width=0,height=0,scale=1,frame=0,lastGeometry=-Infinity,segments=[],pulses=[];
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
  function collect(now){
    if(now-lastGeometry<400)return;
    lastGeometry=now;
    segments=[];
    const seen=new Set();
    function add(axis,v,a,b,gain,edges){
      if(segments.length>=420 || b-a<4)return;
      const key=[axis,v,a,b].map(n=>typeof n==='number'?Math.round(n):n).join(':');
      if(seen.has(key))return;
      seen.add(key);segments.push({axis,v,a,b,gain,edges});
    }
    for(const el of document.querySelectorAll('.site-wrap,header,nav,section,aside,article,hr,button,.window-bar,.work-entry,.reference-card')){
      const r=el.getBoundingClientRect();
      if(!visible(r))continue;
      const css=getComputedStyle(el);
      if(css.visibility!=='visible'||css.opacity==='0')continue;
      if(parseFloat(css.borderTopWidth)>0)add('h',r.top,r.left,r.right,.9,true);
      if(parseFloat(css.borderBottomWidth)>0)add('h',r.bottom,r.left,r.right,.9,true);
      if(parseFloat(css.borderLeftWidth)>0)add('v',r.left,r.top,r.bottom,.9,true);
      if(parseFloat(css.borderRightWidth)>0)add('v',r.right,r.top,r.bottom,.9,true);
    }
    const root=document.querySelector('.site-wrap')||document.body;
    const range=document.createRange();
    const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    for(let i=0,node;(node=walker.nextNode())&&i<700&&segments.length<420;i++){
      const el=node.parentElement;
      const txt=node.data.trim();
      if(!txt||!el||el.closest('script,style,svg,textarea,[hidden],[inert]'))continue;
      if(!visible(el.getBoundingClientRect())||getComputedStyle(el).visibility!=='visible')continue;
      const rangeStart=node.data.indexOf(txt);
      range.setStart(node,rangeStart);range.setEnd(node,rangeStart+txt.length);
      for(const r of range.getClientRects()){
        if(!visible(r))continue;
        const top=r.top+.19*r.height,bottom=r.bottom-.19*r.height;
        add('h',top,r.left,r.right,.60,true);
        add('h',bottom,r.left,r.right,.60,true);
        add('v',r.left,top,bottom,.52,true);
        add('v',r.right,top,bottom,.52,true);
      }
    }
  }
  function targets(x,y,now){
    collect(now);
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
  function diffract(s,p,r,rgb,alpha,thickness,ends){
    if(!s.edges)return;
    for(const [along,sign] of [[s.a,-1],[s.b,1]]){
      const x=s.axis==='h'?along:s.v, y=s.axis==='h'?s.v:along;
      const key=Math.round(x/3)+':'+Math.round(y/3);
      if(ends.has(key)||ends.size>=10)continue;
      const extra=r-Math.hypot(x-p.x,y-p.y);
      if(extra<2||extra>78)continue;
      ends.add(key);
      const into=s.axis==='h'?Math.atan2(-s.n,sign*.88):Math.atan2(sign*.88,-s.n);
      const spread=.72+extra*.004;
      ctx.beginPath();ctx.arc(x,y,extra,into-spread,into+spread);
      stroke(rgb,alpha*s.gain*.73*Math.min(1,extra/6)*(1-extra/78),thickness*.78);
    }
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
      if(!Number.isFinite(r)||r<2||r>280||opacity<.025)continue;
      p.targets??=targets(p.x,p.y,now);
      const rgb=style.getPropertyValue('--wave-rgb').split(',').map(v=>Math.round(Number(v)*.84)).join(',');
      const thickness=clamp(parseFloat(style.getPropertyValue('--wave-sigma'))*.85,.95,3);
      const ends=new Set();
      for(const s of p.targets){
        reflect(s,r,rgb,opacity*.76,thickness);
        diffract(s,p,r,rgb,opacity*.76,thickness,ends);
      }
    }
    if(pulses.length)frame=requestAnimationFrame(render);
  }
  function observe(records){
    for(const record of records)for(const el of record.addedNodes){
      if(el.nodeType!==1||!el.classList.contains('click-ripple')||pulses.length>=MAX_PULSES)continue;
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
    pulses=[];
    if(frame){cancelAnimationFrame(frame);frame=0;}
    ctx.clearRect(0,0,width,height);
  },{passive:true});
})();
