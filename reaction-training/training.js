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
  constructor(level=8,random=Math.random,mode="auto",rate=12){this.level=Math.max(MIN,Math.min(MAX,Math.round(Number(level)||8)));this.random=random;this.mode=mode==="manual"?"manual":"auto";this.exceptionRate=this.mode==="auto"?12:this.validRate(rate);this.exceptions=0;this.step=0;this.rows=[];this.block=[];this.streak=0;this.trial=null;this.completed=0;}
  validRate(rate){return Math.max(0,Math.min(50,Math.round(Number(rate)||0)));}
  configure(mode,rate){const next=mode==="manual"?"manual":"auto";const value=next==="manual"?this.validRate(rate):this.mode==="auto"?this.exceptionRate:12;if(next!==this.mode||value!==this.exceptionRate){this.mode=next;this.exceptionRate=value;this.block=[];this.streak=0;}}
  next(){
    const predicted=this.step%4;
    const exception=this.step>=4&&this.random()<this.exceptionRate/100;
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
    this.block.push(row);this.completed++;if(row.exception)this.exceptions++;
    const stats=measures(this.block);
    let shift=0,rateShift=0;
    if((this.block.length>=24&&(this.exceptionRate===0||stats.unexpected.count>=4)&&stats.normal.count>=16)||this.block.length>=96){
      const n=stats.normal.rate??0,e=stats.unexpected.rate;
      const enough=stats.unexpected.count>=4&&stats.normal.count>=16;
      const regularOnly=this.exceptionRate===0||(!enough&&this.block.length>=96);
      const challengeMedian=enough?stats.unexpected.median:stats.normal.median;
      if(n<.76||(enough&&e<.55)){shift=-1;this.streak=0;}
      else if((enough||regularOnly)&&n>=.92&&(!enough||e>=.8)&&(challengeMedian??Infinity)<interval(this.level)*.82){
        shift=n===1&&(!enough||e===1)&&(challengeMedian??Infinity)<interval(this.level)*.55?2:1;this.streak=0;
      }else this.streak=0;
      if(this.mode==="auto"&&enough){const before=this.exceptionRate;if(n>=.92&&e>=.8)this.exceptionRate=Math.min(24,before+2);else if(n<.76||e<.55)this.exceptionRate=Math.max(8,before-2);rateShift=this.exceptionRate-before;}
      this.block=[];
      const old=this.level;this.level=Math.min(MAX,Math.max(MIN,this.level+shift));shift=this.level-old;
    }
    return {row,shift,rateShift,level:this.level};
  }
  discard(){this.trial=null;}
}

function mount(){
  const $=id=>document.getElementById(id);
  const start=$("start"),pause=$("pause"),end=$("end"),select=$("initial-level"),arrow=$("arrow"),status=$("status"),lv=$("level"),speed=$("interval"),summary=$("summary"),note=$("note"),mode=$("exception-mode"),manual=$("exception-manual"),settingRate=$("exception-setting"),actualRate=$("exception-actual"),manualReadout=$("manual-value");
  let engine=null, state="idle",timer=0,raf=0,token=0,started=0,gap=false,early=false;
  function cancel(){++token;clearTimeout(timer);cancelAnimationFrame(raf);timer=raf=0;gap=false;early=false;}
  function manualValue(){return Math.max(0,Math.min(50,Math.round(Number(manual.value)||0)));}
  function setLevel(){const n=engine?engine.level:Number(select.value);lv.textContent=String(n);speed.textContent=String(interval(n));const displayedRate=engine?engine.exceptionRate:mode.value==="auto"?12:manualValue();const displayedMode=engine?engine.mode:mode.value;if(displayedMode==="auto")manual.value=String(displayedRate);manualReadout.textContent=manualValue()+"%";settingRate.textContent=(displayedMode==="auto"?"自動 ":"手動 ")+displayedRate+"%";actualRate.textContent=engine&&engine.completed?(100*engine.exceptions/engine.completed).toFixed(1)+"% ("+engine.exceptions+"/"+engine.completed+")":"—";}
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
  function controls(){start.textContent=state==="paused"?"再開":"開始";start.disabled=state==="running"||state==="countdown";pause.disabled=state!=="running"&&state!=="countdown";end.disabled=state==="idle"||state==="finished";select.disabled=state==="running"||state==="countdown"||state==="paused";mode.disabled=state==="running"||state==="countdown";manual.disabled=mode.disabled||mode.value!=="manual";}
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
        setLevel();if(r.shift||r.rateShift){const changes=[];if(r.shift)changes.push(r.shift>0?"レベルを上げました":"レベルを下げました");if(r.rateShift)changes.push("例外割合 "+engine.exceptionRate+"%");note.textContent=changes.join(" ／ ");}
        later(present,blank);
      },t.period-blank);
    });
  }
  function begin(){
    if(state==="running"||state==="countdown")return;
    if(state!=="paused")engine=new TrainingEngine(Number(select.value),Math.random,mode.value,manualValue());else{engine.step=0;engine.configure(mode.value,manualValue());}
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
  const changeSettings=()=>{manual.value=String(manualValue());if(state==="paused"&&engine)engine.configure(mode.value,manualValue());else if(state==="finished"){engine=null;state="idle";summary.hidden=true;status.textContent="準備";}controls();setLevel();};mode.addEventListener("change",changeSettings);manual.addEventListener("input",changeSettings);manual.addEventListener("change",changeSettings);
  start.addEventListener("click",begin);pause.addEventListener("click",()=>suspend());end.addEventListener("click",finish);controls();setLevel();
}
mount();
