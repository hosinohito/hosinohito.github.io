"use strict";
const rightKeys=["ArrowLeft","ArrowUp","ArrowRight","ArrowDown"],leftKeys=["a","w","d","s"],hands=["left","right"],handNames={left:"左手",right:"右手",both:"両手"},directionGlyph=["←","↑","→","↓"], MIN=1, MAX=25;
function interval(level){return Math.max(235,Math.round(1300*Math.pow(.93,Math.max(0,Math.min(MAX,level)-1))));}

function median(values){const a=values.slice().sort((x,y)=>x-y);return !a.length?null:(a[(a.length-1)>>1]+a[a.length>>1])/2;}

function measures(rows){
  const calc=kind=>{const selected=rows.filter(x=>x.exception===kind), good=selected.filter(x=>x.correct);return {count:selected.length,correct:good.length,rate:selected.length?good.length/selected.length:null,median:median(good.map(x=>x.rt))};};
  const normal=calc(false),unexpected=calc(true),predictionTrials=rows.filter(x=>x.exception&&x.kind!=="tempo").length;
  return {normal,unexpected,penalty:normal.median!==null&&unexpected.median!==null?unexpected.median-normal.median:null,anticipations:rows.filter(x=>x.anticipated).length,predictionErrors:rows.filter(x=>x.exception&&x.kind!=="tempo"&&x.predictionError).length,predictionTrials,recovery:recoveryMeasures(rows),total:rows.length};
}

function recoveryMeasures(rows){
  const recovered=[];let baseline=[], pending=null;
  for(const row of rows){
    if(row.exception){const ref=median(baseline);pending=baseline.length>=4&&ref!==null?{target:ref*1.25,steps:0}:null;continue;}
    if(pending){pending.steps++;if(row.correct&&row.rt<=pending.target){recovered.push(pending.steps);pending=null;}}
    if(row.correct){baseline.push(row.rt);if(baseline.length>8)baseline.shift();}
  }
  return median(recovered);
}

const STORE_PREFIX="hoshinohito.reaction-training.v1.", SETTINGS_KEY=STORE_PREFIX+"settings", CHUNK_PREFIX=STORE_PREFIX+"chunk.", HAND_KEY=STORE_PREFIX+"hand";
function handMode(v){return v==="left"||v==="both"?v:"right";}
function settingsKey(hand){return SETTINGS_KEY+(hand==="right"?"":"."+hand);}
function cleanSettings(s){
  if(!s||!Number.isInteger(s.level)||s.level<MIN||s.level>MAX)return null;
  let mode=s.mode==="manual"?"manual":"auto", rate=Number(s.rate);
  if(!Number.isFinite(rate))rate=12;
  return {level:s.level,mode,rate:Math.round(Math.max(mode==="auto"?8:0,Math.min(mode==="auto"?24:50,rate)))};
}
function packRow(r){return [r.exception?1:0,r.correct?1:0,Math.round(r.rt),r.anticipated?1:0,r.predictionError?1:0,r.level,r.rate,r.kind==="hand"?1:r.kind==="both"?2:r.kind==="tempo"?4:r.exception?3:0,r.period??interval(r.level)];}
function unpackRow(r){return {exception:r[0]===1,correct:r[1]===1,rt:r[2],anticipated:r[3]===1,predictionError:r[4]===1,level:r[5],rate:r[6],kind:r[7]===1?"hand":r[7]===2?"both":r[7]===4?"tempo":r[0]===1?"direction":"normal",period:r[8]??interval(r[5])};}
class TrainingStore{
  constructor(storage){
    this.storage=storage;this.error=false;this.sessions=new Map();this.settings={};this.current=null;this.selectedHand="both";
    try{
      try{const savedHand=storage.getItem(HAND_KEY);if(savedHand==="left"||savedHand==="right"||savedHand==="both")this.selectedHand=savedHand;}catch(_){this.error=true;}
      for(const hand of [...hands,"both"]){try{const raw=storage.getItem(settingsKey(hand));if(raw)this.settings[hand]=cleanSettings(JSON.parse(raw));}catch(_){this.error=true;}}
      for(let i=0;i<storage.length;i++){
        const key=storage.key(i);if(!key||!key.startsWith(CHUNK_PREFIX))continue;
        try{
          const c=JSON.parse(storage.getItem(key));if(!c||typeof c.id!=="string"||!Number.isFinite(c.started)||!Number.isInteger(c.index)||c.index<0||!Array.isArray(c.rows)||c.rows.length>120||!c.rows.every(r=>Array.isArray(r)&&(r.length===7||r.length===8||r.length===9)&&r.every(Number.isFinite)))continue;
          let s=this.sessions.get(c.id);if(!s){s={id:c.id,started:c.started,hand:handMode(c.hand),chunks:new Map()};this.sessions.set(c.id,s);}
          s.chunks.set(c.index,c);
        }catch(_){this.error=true;}
      }
    }catch(_){this.error=true;}
    for(const hand of [...hands,"both"]){if(!this.settings[hand]){const latest=this.latest(hand);if(latest)this.settings[hand]=cleanSettings(latest.settings);}}
  }
  latest(hand){return this.history(hand)[0]||null;}
  history(hand){return Array.from(this.sessions.values()).filter(s=>s.hand===handMode(hand)).map(s=>{
    const chunks=Array.from(s.chunks.values()).sort((a,b)=>a.index-b.index);const rows=chunks.flatMap(c=>c.rows.map(unpackRow));return {started:s.started,hand:s.hand,rows,settings:chunks.at(-1)?.settings};
  }).filter(s=>s.rows.length).sort((a,b)=>b.started-a.started);}
  start(hand){const started=Date.now(),id=globalThis.crypto?.randomUUID?.()||started.toString(36)+"-"+Math.random().toString(36).slice(2);this.current={id,started,hand:handMode(hand),chunks:new Map()};}
  choose(hand){this.selectedHand=handMode(hand);try{this.storage.setItem(HAND_KEY,this.selectedHand);}catch(_){this.error=true;}}
  saveSettings(s,hand){hand=handMode(hand);this.settings[hand]=cleanSettings(s);try{this.storage.setItem(settingsKey(hand),JSON.stringify(this.settings[hand]));}catch(_){this.error=true;}}
  append(row,settings){
    if(!this.current)this.start(this.selectedHand);
    const s=this.current;let index=s.chunks.size-1,chunk=s.chunks.get(index);
    if(!chunk||chunk.rows.length===120){index++;chunk={id:s.id,started:s.started,hand:s.hand,index,rows:[]};s.chunks.set(index,chunk);}
    chunk.rows.push(packRow(row));chunk.settings=cleanSettings(settings);this.sessions.set(s.id,s);
    // Only the current block is rewritten; finished blocks remain intact.
    try{this.storage.setItem(CHUNK_PREFIX+s.id+"."+index,JSON.stringify(chunk));}catch(_){this.error=true;}
    this.saveSettings(settings,s.hand);
  }
}

class TrainingEngine{
  constructor(level=8,random=Math.random,mode="auto",rate=12,hand="right"){this.hand=handMode(hand);this.handSteps={left:0,right:0};this.lastDirection={left:null,right:null};this.life=50;this.density=1;this.level=Math.max(MIN,Math.min(MAX,Math.round(Number(level)||8)));this.random=random;this.mode=mode==="manual"?"manual":"auto";this.exceptionRate=this.mode==="auto"?12:this.validRate(rate);this.exceptions=0;this.step=0;this.rows=[];this.block=[];this.streak=0;this.trial=null;this.completed=0;}
  validRate(rate){return Math.max(0,Math.min(50,Math.round(Number(rate)||0)));}
  configure(mode,rate){const next=mode==="manual"?"manual":"auto";const value=next==="manual"?this.validRate(rate):this.mode==="auto"?this.exceptionRate:12;if(next!==this.mode||value!==this.exceptionRate){this.mode=next;this.exceptionRate=value;if(value===0)this.density=1;this.block=[];this.streak=0;}}
  resetPattern(){this.step=0;this.handSteps={left:0,right:0};this.lastDirection={left:null,right:null};this.density=1;}
  // Four strokes on one axis, then four on the other. Each hand reverses its own last actual direction when on the same axis (including after exceptions).
  baseDirection(hand){const horizontal=Math.floor(this.handSteps[hand]/4)%2===1,last=this.lastDirection[hand];return last!==null&&(last%2===0)===horizontal?(last+2)%4:horizontal?(hand==="left"?2:0):1;}
  next(){
    const predictedHand=this.hand==="both"?hands[this.step%2]:this.hand;
    const predictedDirection=this.baseDirection(predictedHand);
    const exception=this.step>=(this.hand==="both"?8:4)&&this.random()<this.exceptionRate/100;
    let kind="normal",targets={[predictedHand]:predictedDirection};
    if(exception){
      const lottery=this.random();
      if(lottery<.4){
        kind="tempo";
        const choices=[.65,1,1.5].filter(x=>x!==this.density);
        this.density=choices[Math.min(1,Math.floor(this.random()*2))];
      }else{
        const choice=this.hand==="both"?Math.min(2,Math.floor((lottery-.4)*5)):0;
        if(choice===0){kind="direction";targets[predictedHand]=(predictedDirection+1+Math.min(2,Math.floor(this.random()*3)))%4;}
        else if(choice===1){kind="hand";const other=predictedHand==="left"?"right":"left";targets={[other]:this.baseDirection(other)};}
        else{kind="both";targets={left:this.baseDirection("left"),right:this.baseDirection("right")};}
      }
    }
    for(const [hand,direction] of Object.entries(targets)){this.handSteps[hand]++;this.lastDirection[hand]=direction;}
    this.step++;
    return this.trial={predictedHand,predictedDirection,targets,exception,kind,period:Math.max(160,Math.round(interval(this.level)*this.density)),answers:{},anticipated:false,predictionError:false};
  }
  respond(hand,direction,rt,anticipated=false){
    const t=this.trial;if(!t||!hands.includes(hand)||Object.hasOwn(t.answers,hand))return false;
    if(this.hand!=="both"&&hand!==this.hand)return false;
    const early=anticipated||rt<65;t.anticipated||=early;
    t.answers[hand]={direction,rt:Math.max(0,rt),early};
    if(t.exception&&t.kind!=="tempo"&&hand===t.predictedHand&&direction===t.predictedDirection&&t.targets[hand]!==direction)t.predictionError=true;
    if(t.kind==="hand"&&hand===t.predictedHand)t.predictionError=true;
    return true;
  }
  finish(){
    if(!this.trial)return null;
    const t=this.trial;this.trial=null;
    const expected=Object.entries(t.targets), answered=Object.entries(t.answers);
    const correct=!t.anticipated&&expected.length===answered.length&&expected.every(([hand,d])=>t.answers[hand]?.direction===d);
    const rt=correct?Math.max(...answered.map(([,v])=>v.rt)):t.period;
    const predictionError=t.predictionError||(t.kind==="both"&&answered.length===1&&t.answers[t.predictedHand]?.direction===t.predictedDirection);
    const row={exception:t.exception,correct,rt,anticipated:t.anticipated,predictionError,kind:t.kind,level:this.level,rate:this.exceptionRate,period:t.period};
    this.rows.push(row);if(this.rows.length>120)this.rows.shift();
    this.block.push(row);this.completed++;if(row.exception)this.exceptions++;
    const stats=measures(this.block);
    const oldLevel=this.level;let lifeLost=false;
    const applyLife=delta=>{this.life=Math.min(100,this.life+delta);if(this.life<=0){this.life=50;this.level=Math.max(MIN,this.level-1);lifeLost=true;}};
    // Evaluate each accepted cut in input order, then misses at the deadline.
    // A wrong-hand attempt at the sole unanswered arrow is a bad cut, not also a miss.
    let wrongHand=0;for(const [hand,answer] of answered){if(!Object.hasOwn(t.targets,hand))wrongHand++;applyLife(!answer.early&&t.targets[hand]===answer.direction?1:-10);}
    for(const [hand] of expected)if(!Object.hasOwn(t.answers,hand)){if(expected.length===1&&wrongHand>0)wrongHand--;else applyLife(-15);}
    let shift=0,rateShift=0;
    if((this.block.length>=24&&(this.exceptionRate===0||stats.unexpected.count>=4)&&stats.normal.count>=16)||this.block.length>=96){
      const n=stats.normal.rate??0,e=stats.unexpected.rate;
      const enough=stats.unexpected.count>=4&&stats.normal.count>=16;
      const regularOnly=this.exceptionRate===0||(!enough&&this.block.length>=96);
      const challengeMedian=median(this.block.filter(r=>r.correct&&r.exception===enough).map(r=>r.rt/r.period));
      if(n<.76||(enough&&e<.55)){this.streak=0;}
      else if(!lifeLost&&(enough||regularOnly)&&n>=.92&&(!enough||e>=.8)&&(challengeMedian??Infinity)<.82){
        shift=n===1&&(!enough||e===1)&&(challengeMedian??Infinity)<.55?2:1;this.streak=0;
      }else this.streak=0;
      if(this.mode==="auto"&&enough){const before=this.exceptionRate;if(n>=.92&&e>=.8)this.exceptionRate=Math.min(24,before+2);else if(n<.76||e<.55)this.exceptionRate=Math.max(8,before-2);rateShift=this.exceptionRate-before;}
      this.block=[];
      this.level=Math.min(MAX,Math.max(MIN,this.level+shift));
    }
    if(lifeLost){this.block=[];this.streak=0;}
    shift=this.level-oldLevel;
    return {row,shift,rateShift,level:this.level,lifeLost,missed:expected.filter(([hand])=>!Object.hasOwn(t.answers,hand)).map(([hand])=>hand)};
  }
  discard(){this.trial=null;}
}

function mount(){
  const $=id=>document.getElementById(id);
  const start=$("start"),pause=$("pause"),end=$("end"),select=$("initial-level"),handSelect=$("hand-mode"), countdown=$("countdown"), cards={left:$("left-card"),right:$("right-card")},arrows={left:$("left-arrow"),right:$("right-arrow")},status=$("status"),lv=$("level"),speed=$("interval"),summary=$("summary"),note=$("note"),mode=$("exception-mode"),manual=$("exception-manual"),settingRate=$("exception-setting"),actualRate=$("exception-actual"),manualReadout=$("manual-value");
  let storage=null;try{storage=window.localStorage;}catch(_){}
  const records=new TrainingStore(storage);
  let engine=null, state="idle",timer=0,raf=0,token=0,started=0,gap=false;
  function cancel(){++token;clearTimeout(timer);cancelAnimationFrame(raf);timer=raf=0;gap=false;}
  function manualValue(){return Math.max(0,Math.min(50,Math.round(Number(manual.value)||0)));}
  function currentSettings(){return {level:engine?engine.level:Number(select.value),mode:engine?engine.mode:mode.value,rate:engine?engine.exceptionRate:mode.value==="auto"?autoRate:manualValue()};}
  let autoRate=12;
  function currentHand(){return handMode(handSelect.value);}
  function warn(hand){const card=cards[hand];if(!card||card.hidden)return;card.dataset.warning=card.dataset.warning==="a"?"b":"a";}
  function clearWarning(){for(const hand of hands)delete cards[hand].dataset.warning;}
  function renderHandMode(){clearWarning();for(const hand of hands){const visible=currentHand()==="both"||currentHand()===hand;cards[hand].hidden=!visible;$(hand+"-touch").hidden=!visible;cards[hand].dataset.active="false";arrows[hand].textContent="—";arrows[hand].removeAttribute("aria-label");}countdown.hidden=true;}
  function showTargets(t){for(const hand of hands){const card=cards[hand],arrow=arrows[hand],active=Object.hasOwn(t.targets,hand);card.dataset.active=String(active);if(active){arrow.textContent=directionGlyph[t.targets[hand]];arrow.setAttribute("aria-label",handNames[hand]+" "+directionGlyph[t.targets[hand]]);card.dataset.phase=card.dataset.phase==="0"?"1":"0";card.style.setProperty("--period",t.period+"ms");}else{arrow.removeAttribute("aria-label");}}}
  function restDisplay(){clearWarning();for(const hand of hands){cards[hand].dataset.active="false";arrows[hand].textContent="—";arrows[hand].removeAttribute("aria-label");}countdown.hidden=true;}
  function setLevel(){const n=engine?engine.level:Number(select.value);lv.textContent=String(n);speed.textContent=String(interval(n));const hp=engine?.life??50;const health=$("life-bar");health.setAttribute("aria-valuenow",String(hp));$("life-value").textContent=String(hp);$("life-fill").style.width=hp+"%";health.dataset.low=String(hp<=25);const displayedRate=engine?engine.exceptionRate:mode.value==="auto"?autoRate:manualValue();const displayedMode=engine?engine.mode:mode.value;if(displayedMode==="auto")manual.value=String(displayedRate);manualReadout.textContent=manualValue()+"%";settingRate.textContent=(displayedMode==="auto"?"自動 ":"手動 ")+displayedRate+"%";actualRate.textContent=engine&&engine.completed?(100*engine.exceptions/engine.completed).toFixed(1)+"% ("+engine.exceptions+"/"+engine.completed+")":"—";}
  function fmt(n){return n===null?"—":Math.round(n)+" ms";}
  function rate(v){return v.count?Math.round(v.rate*100)+"% ("+v.correct+"/"+v.count+")":"—";}
  function refreshSummary(){
    const previous=engine?null:records.latest(currentHand());$("summary-hand").textContent=handNames[currentHand()];const rows=engine?engine.rows:previous?.rows.slice(-120);
    if(!rows||!rows.length){summary.hidden=true;return;}
    const m=measures(rows);summary.hidden=false;
    $("normal-rate").textContent=rate(m.normal);$("unexpected-rate").textContent=rate(m.unexpected);
    $("normal-time").textContent=fmt(m.normal.median);$("unexpected-time").textContent=fmt(m.unexpected.median);
    $("difference").textContent=m.penalty===null?"—":(m.penalty>=0?"+":"")+Math.round(m.penalty)+" ms";
    $("early-count").textContent=String(m.anticipations);$("recommend").textContent=String(engine?engine.level:previous.settings.level);
    $("prediction-error").textContent=m.predictionTrials?Math.round(100*m.predictionErrors/m.predictionTrials)+"% ("+m.predictionErrors+"/"+m.predictionTrials+")":"—";
    $("recovery").textContent=m.recovery===null?"—":m.recovery+" 配置";
    $("both-breakdown").hidden=currentHand()!=="both";for(const kind of ["direction","hand","both","tempo"]){const s=measures(rows.filter(r=>r.kind===kind)).unexpected;$(kind+"-rate").textContent=rate(s);$(kind+"-time").textContent=fmt(s.median);}
  }
  function refreshHistory(){
    const history=records.history(currentHand()),tbody=$("history");$("history-hand").textContent=handNames[currentHand()];tbody.replaceChildren();
    for(const s of history.slice(0,30)){
      const m=measures(s.rows),tr=document.createElement("tr");
      for(const value of [new Date(s.started).toLocaleString("ja-JP"),s.settings?.level??"—",m.total,rate(m.normal),rate(m.unexpected),m.predictionTrials?Math.round(100*m.predictionErrors/m.predictionTrials)+"%":"—",m.recovery===null?"—":m.recovery+" 配置"]){
        const td=document.createElement("td");td.textContent=String(value);tr.append(td);
      }
      tbody.append(tr);
    }
    $("saved-status").textContent=records.error?"ブラウザへの保存に失敗した記録があります。このページ内では練習を続けられます。":history.length?history.length+" 回の練習 ／ "+history.reduce((n,s)=>n+s.rows.length,0).toLocaleString("ja-JP")+" 配置を保存済み":"まだ記録がありません。";
  }
  function controls(){start.textContent=state==="paused"?"再開":"開始";start.disabled=state==="running"||state==="countdown";pause.disabled=state!=="running"&&state!=="countdown";end.disabled=state==="idle"||state==="finished";select.disabled=state==="running"||state==="countdown"||state==="paused";handSelect.disabled=select.disabled;mode.disabled=state==="running"||state==="countdown";manual.disabled=mode.disabled||mode.value!=="manual";}
  function frame(fn){const id=token;raf=requestAnimationFrame(()=>{if(id===token)fn();});}
  function later(fn,ms){const id=token;timer=setTimeout(()=>{if(id===token)fn();},ms);}
  function present(){
    if(state!=="running")return;
    frame(()=>{
      if(state!=="running")return;
      const t=engine.next();gap=false;started=performance.now();
      showTargets(t);
      later(()=>{
        const r=engine.finish();if(!r)return;
        for(const hand of r.missed)warn(hand);
        records.append(r.row,currentSettings());if(records.error)$("saved-status").textContent="ブラウザへの保存に失敗しました。練習は続けられます。";
        gap=true;
        setLevel();if(r.shift||r.rateShift||r.lifeLost){const changes=[];if(r.lifeLost)changes.push(r.shift<0?"ライフ切れ：レベルを下げました":"ライフ切れ：ライフ50で継続");else if(r.shift)changes.push("レベルを上げました");if(r.rateShift)changes.push("例外割合 "+engine.exceptionRate+"%");note.textContent=changes.join(" ／ ");}
        present();
      },t.period);
    });
  }
  function begin(){
    if(state==="running"||state==="countdown")return;
    if(state!=="paused"){engine=new TrainingEngine(Number(select.value),Math.random,mode.value,manualValue(),currentHand());if(engine.mode==="auto")engine.exceptionRate=autoRate;records.start(currentHand());}else{engine.resetPattern();engine.configure(mode.value,manualValue());}
    cancel();state="countdown";controls();summary.hidden=true;if(!records.error)$("saved-status").textContent="練習中の記録は自動保存します。";setLevel();note.textContent="";status.textContent="準備";
    restDisplay();let count=3;countdown.hidden=false;countdown.textContent=String(count);
    const tick=()=>{count--;if(count>0){countdown.textContent=String(count);later(tick,1000);}
      else{state="running";status.textContent="練習中";controls();countdown.hidden=true;present();}};
    later(tick,1000);
  }
  function suspend(reason="一時停止"){
    if(state!=="running"&&state!=="countdown")return;
    cancel();engine.discard();state="paused";restDisplay();status.textContent=reason;controls();refreshSummary();refreshHistory();
  }
  function finish(){
    if(!engine||state==="idle"||state==="finished")return;
    cancel();engine.discard();state="finished";select.value=String(engine.level);if(engine.mode==="auto")autoRate=engine.exceptionRate;setLevel();restDisplay();status.textContent="終了";controls();refreshSummary();refreshHistory();
  }
  function input(hand,direction){
    if(state!=="running"||gap)return;
    const t=engine.trial;if(!t)return;
    const rt=performance.now()-started;
    if(engine.respond(hand,direction,rt)&&(t.targets[hand]!==direction||rt<65))warn(hand);
  }
  document.addEventListener("keydown",event=>{
    if(event.key==="Escape"){suspend();return;}
    const key=event.key.length===1?event.key.toLowerCase():event.key;let direction=rightKeys.indexOf(key),hand="right";if(direction<0){direction=leftKeys.indexOf(key);hand="left";}
    if(direction<0||state!=="running"||(currentHand()!=="both"&&hand!==currentHand()))return;
    event.preventDefault();
    if(!event.repeat)input(hand,direction);
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden)suspend("タブを離れたため一時停止");});
  window.addEventListener("blur",()=>suspend("画面を離れたため一時停止"));
  document.querySelectorAll("[data-direction]").forEach(button=>button.addEventListener("pointerdown",e=>{e.preventDefault();input(button.dataset.hand,Number(button.dataset.direction));}));
  for(let n=MIN;n<=MAX;++n){const op=document.createElement("option");op.value=String(n);op.textContent="レベル "+n+"（"+interval(n)+" ms）";select.append(op);}
  function loadHand(){const s=records.settings[currentHand()];select.value=String(s?.level??8);mode.value=s?.mode??"auto";manual.value=String(s?.rate??12);autoRate=s?.mode==="auto"?s.rate:12;renderHandMode();controls();setLevel();refreshSummary();refreshHistory();}
  handSelect.value=records.selectedHand;loadHand();handSelect.addEventListener("change",()=>{if(handSelect.disabled){handSelect.value=engine?.hand??records.selectedHand;return;}engine=null;state="idle";status.textContent="準備";note.textContent="";records.choose(currentHand());loadHand();});
  select.addEventListener("change",()=>{if(state==="finished"){engine=null;state="idle";status.textContent="準備";controls();}setLevel();records.saveSettings(currentSettings(),currentHand());});
  const changeSettings=()=>{manual.value=String(manualValue());if(state==="paused"&&engine)engine.configure(mode.value,manualValue());else if(state==="finished"){engine=null;state="idle";summary.hidden=true;status.textContent="準備";}controls();setLevel();records.saveSettings(currentSettings(),currentHand());};mode.addEventListener("change",changeSettings);manual.addEventListener("input",changeSettings);manual.addEventListener("change",changeSettings);
  start.addEventListener("click",begin);pause.addEventListener("click",()=>suspend());end.addEventListener("click",finish);controls();setLevel();refreshSummary();refreshHistory();
}
mount();
