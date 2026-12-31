"use strict";
const keys=["ArrowLeft","ArrowUp","ArrowRight","ArrowDown"], directionGlyph=["←","↑","→","↓"], MIN=1, MAX=25;
function interval(level){return Math.max(235,Math.round(1300*Math.pow(.93,Math.max(0,Math.min(MAX,level)-1))));}

function median(values){const a=values.slice().sort((x,y)=>x-y);return !a.length?null:(a[(a.length-1)>>1]+a[a.length>>1])/2;}

function measures(rows){
  const calc=kind=>{const selected=rows.filter(x=>x.exception===kind), good=selected.filter(x=>x.correct);return {count:selected.length,correct:good.length,rate:selected.length?good.length/selected.length:null,median:median(good.map(x=>x.rt))};};
  const normal=calc(false),unexpected=calc(true);
  return {normal,unexpected,penalty:normal.median!==null&&unexpected.median!==null?unexpected.median-normal.median:null,anticipations:rows.filter(x=>x.anticipated).length,total:rows.length};
}

class TrainingEngine{
  constructor(level=8,random=Math.random){this.level=Math.max(MIN,Math.min(MAX,Math.round(Number(level)||8)));this.random=random;this.step=0;this.rows=[];this.block=[];this.streak=0;this.trial=null;this.completed=0;}
  next(){
    const predicted=this.step%4;
    const exception=this.step>=4&&this.random()<.12;
    const direction=exception?(predicted+1+Math.min(2,Math.floor(this.random()*3)))%4:predicted;
    this.step++;
    return this.trial={predicted,direction,exception,period:interval(this.level),answer:null};
  }
  respond(direction,rt,anticipated=false){
    if(!this.trial||this.trial.answer)return false;
    const early=anticipated||rt<65;
    this.trial.answer={correct:!early&&direction===this.trial.direction,rt:Math.max(0,rt),anticipated:early};
    return true;
  }
  finish(){
    if(!this.trial)return null;
    const t=this.trial;this.trial=null;
    const answer=t.answer||{correct:false,rt:t.period,anticipated:false};
    const row={exception:t.exception,...answer};
    this.rows.push(row);if(this.rows.length>120)this.rows.shift();
    this.block.push(row);this.completed++;
    const stats=measures(this.block);
    let shift=0;
    if((this.block.length>=24&&stats.unexpected.count>=4&&stats.normal.count>=16)||this.block.length>=96){
      const n=stats.normal.rate??0,e=stats.unexpected.rate;
      const enough=stats.unexpected.count>=4&&stats.normal.count>=16;
      if(n<.76||(enough&&e<.55)){shift=-1;this.streak=0;}
      else if(enough&&n>=.92&&e>=.8&&(stats.unexpected.median??Infinity)<interval(this.level)*.82){
        shift=n===1&&e===1&&(stats.unexpected.median??Infinity)<interval(this.level)*.55?2:1;this.streak=0;
      }else this.streak=0;
      this.block=[];
      const old=this.level;this.level=Math.min(MAX,Math.max(MIN,this.level+shift));shift=this.level-old;
    }
    return {row,shift,level:this.level};
  }
  discard(){this.trial=null;}
}

function mount(){
  const $=id=>document.getElementById(id);
  const start=$("start"),pause=$("pause"),end=$("end"),select=$("initial-level"),arrow=$("arrow"),status=$("status"),lv=$("level"),speed=$("interval"),summary=$("summary"),note=$("note");
  let engine=null, state="idle",timer=0,raf=0,token=0,started=0,gap=false,early=false;
  function cancel(){++token;clearTimeout(timer);cancelAnimationFrame(raf);timer=raf=0;gap=false;early=false;}
  function setLevel(){const n=engine?engine.level:Number(select.value);lv.textContent=String(n);speed.textContent=String(interval(n));}
  function fmt(n){return n===null?"—":Math.round(n)+" ms";}
  function rate(v){return v.count?Math.round(v.rate*100)+"% ("+v.correct+"/"+v.count+")":"—";}
  function refreshSummary(){
    if(!engine){summary.hidden=true;return;}
    const m=measures(engine.rows);summary.hidden=false;
    $("normal-rate").textContent=rate(m.normal);$("unexpected-rate").textContent=rate(m.unexpected);
    $("normal-time").textContent=fmt(m.normal.median);$("unexpected-time").textContent=fmt(m.unexpected.median);
    $("difference").textContent=m.penalty===null?"—":(m.penalty>=0?"+":"")+Math.round(m.penalty)+" ms";
    $("early-count").textContent=String(m.anticipations);$("recommend").textContent=String(engine.level);
  }
  function controls(){start.textContent=state==="paused"?"再開":"開始";start.disabled=state==="running"||state==="countdown";pause.disabled=state!=="running"&&state!=="countdown";end.disabled=state==="idle"||state==="finished";select.disabled=state==="running"||state==="countdown"||state==="paused";}
  function frame(fn){const id=token;raf=requestAnimationFrame(()=>{if(id===token)fn();});}
  function later(fn,ms){const id=token;timer=setTimeout(()=>{if(id===token)fn();},ms);}
  function present(){
    if(state!=="running")return;
    frame(()=>{
      if(state!=="running")return;
      const t=engine.next();gap=false;started=performance.now();
      arrow.textContent=directionGlyph[t.direction];arrow.setAttribute("aria-label",directionGlyph[t.direction]);
      const wasEarly=early;early=false;if(wasEarly)engine.respond(-1,0,true);
      const blank=Math.min(45,Math.round(t.period*.13));
      later(()=>{
        const r=engine.finish();if(!r)return;
        arrow.textContent="";arrow.removeAttribute("aria-label");gap=true;
        if(r.shift){setLevel();note.textContent=r.shift>0?"レベルを上げました":"レベルを下げました";}
        later(present,blank);
      },t.period-blank);
    });
  }
  function begin(){
    if(state==="running"||state==="countdown")return;
    if(state!=="paused")engine=new TrainingEngine(Number(select.value));else engine.step=0;
    cancel();state="countdown";controls();summary.hidden=true;setLevel();note.textContent="";status.textContent="準備";
    let count=3;arrow.textContent=String(count);
    const tick=()=>{count--;if(count>0){arrow.textContent=String(count);later(tick,1000);}
      else{state="running";status.textContent="練習中";controls();arrow.textContent="";present();}};
    later(tick,1000);
  }
  function suspend(reason="一時停止"){
    if(state!=="running"&&state!=="countdown")return;
    cancel();engine.discard();state="paused";arrow.textContent="—";arrow.removeAttribute("aria-label");status.textContent=reason;controls();refreshSummary();
  }
  function finish(){
    if(!engine||state==="idle"||state==="finished")return;
    cancel();engine.discard();state="finished";select.value=String(engine.level);setLevel();arrow.textContent="—";arrow.removeAttribute("aria-label");status.textContent="終了";controls();refreshSummary();
  }
  function input(direction){
    if(state!=="running")return;
    if(gap){early=true;return;}
    if(engine.trial)engine.respond(direction,performance.now()-started);
  }
  document.addEventListener("keydown",event=>{
    if(event.key==="Escape"){suspend();return;}
    const direction=keys.indexOf(event.key);
    if(direction<0||state!=="running")return;
    event.preventDefault();
    if(!event.repeat)input(direction);
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden)suspend("タブを離れたため一時停止");});
  window.addEventListener("blur",()=>suspend("画面を離れたため一時停止"));
  document.querySelectorAll("[data-direction]").forEach(button=>button.addEventListener("pointerdown",e=>{e.preventDefault();input(Number(button.dataset.direction));}));
  for(let n=MIN;n<=MAX;++n){const op=document.createElement("option");op.value=String(n);op.textContent="レベル "+n+"（"+interval(n)+" ms）";select.append(op);}
  select.value="8";select.addEventListener("change",()=>{if(state==="finished"){engine=null;state="idle";summary.hidden=true;status.textContent="準備";controls();}setLevel();});
  start.addEventListener("click",begin);pause.addEventListener("click",()=>suspend());end.addEventListener("click",finish);controls();setLevel();
}
mount();
