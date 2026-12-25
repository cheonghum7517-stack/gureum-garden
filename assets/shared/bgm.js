/* 구름마을 배경음악 — 켜고 끄기 + 끊김 없는 반복
 * 곡: assets/village/bgm.mp3 (tools/make_bgm.py로 직접 합성, 외부 음원 없음)
 *   파일 = 82.285714초 고리 + 앞 2초를 뒤에 덧붙임. loopStart=0.5, loopEnd=0.5+LOOP 로 돌리면
 *   디코더가 앞에 공백을 넣든 안 넣든 이음매가 없다.
 * 브라우저 자동재생 정책 때문에 첫 터치·클릭·키 입력 때 소리를 켠다.
 * 켬/끔은 localStorage('gureum_bgm_off')에 기억. 탭이 가려지면 멈추고 돌아오면 다시.
 * 사용: GureumBgm.mount({button:'bgmBtn', src:'/assets/village/bgm.mp3?v=…'})
 */
(function(){
  const KEY='gureum_bgm_off', LOOP=82.285714, OFF=0.5, VOL=0.22;
  let ctx=null, gain=null, buf=null, src=null, loading=null, unlocked=false, btn=null, url='';
  let on=(()=>{try{return localStorage.getItem(KEY)!=='1'}catch(e){return true}})();

  function paint(){
    if(!btn)return;
    btn.classList.toggle('off',!on);
    btn.setAttribute('aria-pressed',on?'true':'false');
    btn.setAttribute('aria-label',on?'배경음악 끄기':'배경음악 켜기');
    btn.title=on?'배경음악 끄기':'배경음악 켜기';
  }
  function makeCtx(){
    if(ctx)return true;
    const AC=window.AudioContext||window.webkitAudioContext;
    if(!AC)return false;
    try{ctx=new AC()}catch(e){ctx=null;return false}
    gain=ctx.createGain();gain.gain.value=0;gain.connect(ctx.destination);
    return true;
  }
  function load(){
    if(buf)return Promise.resolve(buf);
    if(loading)return loading;
    loading=fetch(url).then(r=>{if(!r.ok)throw new Error('bgm '+r.status);return r.arrayBuffer()})
      .then(a=>new Promise((res,rej)=>ctx.decodeAudioData(a,res,rej)))   /* 옛 사파리는 콜백형만 됨 */
      .then(b=>{buf=b;return b})
      .catch(e=>{loading=null;console.warn('배경음악을 못 불러왔어요',e);return null});
    return loading;
  }
  function fade(to,sec){
    if(!gain)return;
    const t=ctx.currentTime;
    gain.gain.cancelScheduledValues(t);
    gain.gain.setValueAtTime(gain.gain.value,t);
    gain.gain.linearRampToValueAtTime(to,t+sec);
  }
  function startSource(){
    if(src||!buf||!on)return;
    src=ctx.createBufferSource();
    src.buffer=buf;src.loop=true;
    src.loopStart=OFF;src.loopEnd=Math.min(OFF+LOOP,buf.duration-0.01);
    src.connect(gain);src.start(0,OFF);
    fade(VOL,2.5);
  }
  function play(){
    if(!on||!makeCtx())return;
    if(ctx.state==='suspended')ctx.resume().catch(()=>{});      /* 사용자 동작 안에서 바로 불러야 함 */
    if(src){fade(VOL,1.2);return}
    load().then(b=>{if(b&&on&&!document.hidden)startSource()});
  }
  function pause(){
    if(!ctx)return;
    fade(0,0.4);
    setTimeout(()=>{if(!on||document.hidden)ctx.suspend().catch(()=>{})},450);
  }
  function unlock(){
    if(unlocked)return;
    unlocked=true;
    ['pointerdown','touchend','click','keydown'].forEach(ev=>removeEventListener(ev,unlock,true));
    play();
  }
  function toggle(e){
    if(e)e.stopPropagation();
    on=!on;
    try{on?localStorage.removeItem(KEY):localStorage.setItem(KEY,'1')}catch(_){}
    paint();
    if(on){unlocked=true;play()}else pause();
  }
  function mount(opt){
    url=opt.src;btn=document.getElementById(opt.button);
    if(btn){btn.addEventListener('click',toggle);paint()}
    ['pointerdown','touchend','click','keydown'].forEach(ev=>addEventListener(ev,unlock,true));
    document.addEventListener('visibilitychange',()=>{
      if(!ctx)return;
      if(document.hidden)ctx.suspend().catch(()=>{});
      else if(on&&unlocked){ctx.resume().catch(()=>{});if(!src)play()}
    });
  }
  window.GureumBgm={mount,isOn:()=>on,_state:()=>({on,unlocked,ctx:ctx&&ctx.state,loaded:!!buf,playing:!!src,vol:gain&&gain.gain.value})};
})();
