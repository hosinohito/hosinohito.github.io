// Geometry regression: run from any directory with Node.js (no dependencies).
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),vm=require('node:vm');
const dir=path.resolve(__dirname,'../fish-tree');
const read=name=>fs.readFileSync(path.join(dir,name),'utf8');
const unpack=name=>JSON.parse(zlib.gunzipSync(Buffer.from(read(name).match(/"([^"]+)"/)[1],'base64')));
const data=unpack('data.js'),topology=unpack('topology.js');
const width=s=>[...s].reduce((a,c)=>a+(c.charCodeAt(0)>255?10:5.5),0);
const source=read('viewer.js');
const code=source.slice(source.indexOf('const C='),source.indexOf('function intersects')).replace(/async function decode[\s\S]*?const \[data,topology\]=await Promise.all\([^\n]+\);/,'');
const {geometries,nodes}=vm.runInNewContext(code+';({geometries,nodes})',{data,topology,ctx:{measureText:s=>({width:width(s)})}});
const g=geometries.radial,C=14000,F=10,T=2*Math.PI;
assert.equal(g.leaves.length,data.tips.length);
assert.equal(g.segments.filter(e=>e.type===0).length,nodes.length-1);
assert.equal(geometries.circle.leaves.length,g.leaves.length);
for(const [i,p] of g.leaves.entries()){
 assert.equal(p.text,data.tips[i][0]==='和名なし'?data.tips[i][1]:data.tips[i][0]);
 assert.ok(Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.font===F);
 assert.ok(Math.abs(p.r-p.pr-1.6*F)<1e-6,'Terminal branches should be short, independent of label length');
}
const radial=g.segments.filter(e=>e.type===0),lengths=radial.map(e=>Math.hypot(e.x2-e.x1,e.y2-e.y1)).sort((a,b)=>a-b);
assert.ok(lengths[0]>0&&lengths.at(-1)<40*F,'Excessively long radial branch');
assert.ok(lengths[Math.floor(.95*(lengths.length-1))]<12*F,'Unnecessary radial spacing returned');
const wrap=x=>((x+Math.PI)%T+T)%T-Math.PI;
const labels=g.leaves.map(p=>({start:p.r+6,end:p.r+6+width(p.text),a:p.angle,half:Math.atan2(F*.6,p.r+6)}));
for(let i=0;i<labels.length;i++)for(let j=i+1;j<labels.length;j++){
 const p=labels[i],q=labels[j];if(p.end<q.start||q.end<p.start)continue;
 assert.ok(Math.abs(wrap(p.a-q.a))>=p.half+q.half,'Label lanes overlap');
}
for(const e of g.segments)if(e.type===0){
 const r1=Math.hypot(e.x1-C,e.y1-C),r2=Math.hypot(e.x2-C,e.y2-C),a=Math.atan2(e.y2-C,e.x2-C);
 for(const p of labels){if(r2<p.start||p.end<r1)continue;assert.ok(Math.abs(wrap(p.a-a))>=p.half,'Radial branch crosses a label');}
}else for(const p of labels){
 if(e.r<p.start||e.r>p.end)continue;const a=((p.a-e.a)%T+T)%T;
 assert.ok(a>=e.b-e.a+p.half&&a<=T-p.half,'Fork arc crosses a label');
}
console.log('OK:',g.leaves.length,'labels,',radial.length,'radial edges, short tips and disjoint label footprints');
