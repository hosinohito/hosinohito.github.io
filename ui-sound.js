/* Small synthesized interface sounds, isolated from content/network/UI logic.
 * No sound starts until a user gesture unlocks AudioContext. The click uses a bundled handbell recording.
 */
(() => {
  'use strict';
  const button=document.getElementById('sound-button');
  const slider=document.getElementById('sound-volume');
  const get=key=>{try{return localStorage.getItem(key);}catch{return null;}};
  const set=(key,value)=>{try{localStorage.setItem(key,String(value));}catch{}};
  let enabled=get('hoshinohito-sound-enabled')!=='off';
  let volume=Math.max(0,Math.min(100,Number(get('hoshinohito-sound-volume')??'30')||0));
  let context=null;
  let lastHover=0;
  let noteIndex=0;
  let unlocked=false;
  const notes=[659.25,739.99,783.99,880.00,987.77];
  const interactive='a, button, .work-entry, .featured-entry, .tweet-entry';

  function updateControls(){
    if(slider)slider.value=String(volume);
    if(button){
      button.setAttribute('aria-pressed',String(enabled));
      button.textContent=enabled?'♫ 音':'♩ 消音';
      button.title=enabled?'効果音をオフにする':'効果音をオンにする';
    }
  }
  updateControls();

  function unlock(){
    if(!enabled||unlocked)return;
    try{
      const Ctor=window.AudioContext||window.webkitAudioContext;
      if(!Ctor)return;
      context=context||new Ctor();
      if(context.state==='suspended')void context.resume().catch(()=>{});
      unlocked=true;
    }catch{context=null;}
  }

  function tone(frequency, delay, duration, strength=1){
    if(!enabled||!unlocked||!context||volume<=0)return;
    if(context.state!=='running')return;
    try{
      const now=context.currentTime+delay;
      const env=context.createGain();
      const max=Math.min(.06,.036*volume/100*strength);
      env.gain.setValueAtTime(.0001,now);
      env.gain.exponentialRampToValueAtTime(Math.max(.0002,max),now+.009);
      env.gain.exponentialRampToValueAtTime(.0001,now+duration);
      env.connect(context.destination);
      const base=context.createOscillator();
      base.type='sine';base.frequency.setValueAtTime(frequency,now);
      const overtone=context.createOscillator();
      overtone.type='triangle';overtone.frequency.setValueAtTime(frequency*2,now);
      const overtoneGain=context.createGain();overtoneGain.gain.value=.12;
      base.connect(env);overtone.connect(overtoneGain);overtoneGain.connect(env);
      base.start(now);overtone.start(now);
      base.stop(now+duration+.02);overtone.stop(now+duration+.02);
      base.addEventListener('ended',()=>{base.disconnect();overtone.disconnect();overtoneGain.disconnect();env.disconnect();},{once:true});
    }catch{ /* Audio is optional, including unsupported browser policies */ }
  }
  function hoverSound(){
    tone(notes[noteIndex++%notes.length],0,.085,.40);
  }
  // RP1312, "2016.07.22 Bell Single 01.wav" (CC0 1.0):
  // https://freesound.org/people/RP1312/sounds/350616/
  // Trimmed to one 700 ms chime, with a short fade at either end.
  const clickSampleUrl=new URL('assets/handbell-click.mp3',document.currentScript?.src||document.baseURI);
  let clickSampleRequest=null, clickDecode=null, clickBuffer=null, clickVoices=0;
  function preloadClick(){
    if(!clickSampleRequest){
      clickSampleRequest=fetch(clickSampleUrl).then(response=>response.ok?response.arrayBuffer():null).catch(()=>null);
    }
    return clickSampleRequest;
  }
  if(enabled)void preloadClick();
  // 25 chromatic pitches, from one octave below the recording to one above.
  const clickPitchCount=25;
  let previousClickPitch=-1;
  function nextClickRate(){
    const first=previousClickPitch<0;
    let pitch=Math.floor(Math.random()*(first?clickPitchCount:clickPitchCount-1));
    if(!first && pitch>=previousClickPitch)pitch++;
    previousClickPitch=pitch;
    return 2**((pitch-12)/12);
  }
  function playClickSample(){
    if(!enabled||volume<=0||context?.state!=='running'||!clickBuffer||clickVoices>=6)return;
    try{
      const source=context.createBufferSource();
      const level=context.createGain();
      source.buffer=clickBuffer;
      source.playbackRate.value=nextClickRate();
      level.gain.value=.044*volume/100;
      source.connect(level);
      level.connect(context.destination);
      source.addEventListener('ended',()=>{
        source.disconnect();level.disconnect();
        clickVoices--;
      },{once:true});
      source.start();
      clickVoices++;
    }catch{ /* Audio is optional */ }
  }
  function clickSound(){
    if(!enabled||!unlocked||!context||volume<=0)return;
    if(clickBuffer){playClickSample();return;}
    const started=performance.now();
    if(!clickDecode){
      clickDecode=preloadClick()
        .then(bytes=>bytes?context.decodeAudioData(bytes):null)
        .then(buffer=>{clickBuffer=buffer;return buffer;})
        .catch(()=>null);
    }
    void clickDecode.then(buffer=>{
      if(!enabled||volume<=0||performance.now()-started>250)return;
      if(buffer)playClickSample();
      else tone(2078*nextClickRate(),0,.22,.42);
    });
  }

  // React to real user gestures only. Hover sounds do not play on first load.
  document.addEventListener('pointerdown',event=>{
    unlock();
    if(event.button===0 && !event.target.closest('#sound-volume') && !event.target.closest('#sound-button'))clickSound();
  },{passive:true});
  document.addEventListener('keydown',event=>{
    if(!event.repeat && (event.key==='Enter'||event.key===' ') && event.target.closest('a,button')){
      unlock();clickSound();
    }
  });
  document.addEventListener('pointerover',event=>{
    if(event.pointerType==='touch'||!window.matchMedia?.('(hover: hover)').matches)return;
    const target=event.target.closest(interactive);
    if(!target||target.contains(event.relatedTarget))return;
    const now=performance.now();
    if(now-lastHover<135)return;
    lastHover=now;
    hoverSound();
  },{passive:true});

  button?.addEventListener('click',()=>{
    enabled=!enabled;
    set('hoshinohito-sound-enabled',enabled?'on':'off');
    if(enabled)unlock();
    updateControls();
    if(enabled)tone(659.25,0,.13,.55);
  });
  slider?.addEventListener('input',()=>{
    volume=Math.max(0,Math.min(100,Number(slider.value)||0));
    set('hoshinohito-sound-volume',volume);
    if(volume>0)unlock();
  });
})();
