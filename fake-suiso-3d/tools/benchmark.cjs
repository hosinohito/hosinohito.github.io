const {createCanvas}=require('@napi-rs/canvas');const fs=require('fs');const {performance}=require('perf_hooks');
const s=fs.readFileSync(process.argv[2],'utf8').match(/<script>([\s\S]*?)<\/script>/)[1].split("C.addEventListener('contextmenu'")[0];
const canvas=createCanvas(650,760),el={style:{},setAttribute(){},textContent:''},doc={querySelector(){return canvas},getElementById(){return el},createElement(){return createCanvas(1,1)}};
const result=new Function('document','localStorage','performance','window',s+`
 const data={};const wrappers={sphereTexture,drawShadow,eventShell,project,collide,drawBall};
 for(const [name,fn] of Object.entries(wrappers)){
  const wrap=(...a)=>{let start=performance.now();const r=fn(...a);if(data[name]){data[name].ms+=performance.now()-start;data[name].calls++}return r};
  if(name==='sphereTexture')sphereTexture=wrap;else if(name==='drawShadow')drawShadow=wrap;else if(name==='eventShell')eventShell=wrap;else if(name==='project')project=wrap;else if(name==='collide')collide=wrap;else if(name==='drawBall')drawBall=wrap;
 }
 function setup(count,kind){reset();soundOn=false;g=0;const names=['H','D','He3','He4','C','O','Ne','Mg','Si','S'];for(let i=0;i<count;i++){const x=42+(i%6)*73,y=90+(Math.floor(i/30)%6)*89,z=42+(Math.floor(i/6)%5)*73;let b=body(names[kind==='large'?4+i%6:i%4],x,y,0,0,0,z);b.cool=10;bodies.push(b)}if(kind==='nova')nova.push({x:230,y:325,z:190,age:2.15,stars:[],shockPhase:.4,burst:true,reserve:0,shockSeen:new Set()});}
 function run(kind,count,rotation){setup(count,kind);for(let i=0;i<8;i++)draw();for(const k of Object.keys(wrappers))data[k]={ms:0,calls:0};const frames=40, times=[],steps=[];for(let i=0;i<frames;i++){if(rotation)yaw+=.02;if(kind==='nova')nova[0].age=2.15+i*.012;let start=performance.now();draw();ctx.getImageData(0,0,1,1);times.push(performance.now()-start);if(kind!=='nova'){start=performance.now();step(1/120);steps.push(performance.now()-start)}}times.sort((a,b)=>a-b);steps.sort((a,b)=>a-b);return {kind,count,rotation,drawMedian:times[20],drawP95:times[37],stepMedian:steps[20]||0,metrics:Object.fromEntries(Object.entries(data).map(([k,v])=>[k,{msPerFrame:Math.round(v.ms/frames*100)/100,callsPerFrame:v.calls/frames}]))}}
 return [run('small',30,false),run('large',90,false),run('large',90,true),run('nova',30,true)];
`)(doc,{getItem(){return null},setItem(){}},performance,{});console.log(JSON.stringify(result,null,2));
