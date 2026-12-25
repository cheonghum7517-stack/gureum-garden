/* 구름별 정원 소리 — 배경음악(브금) + 효과음, 마을(/)과 방(/room3d)이 같이 쓴다.
 * 브금: assets/village/bgm.mp3 (tools/make_bgm.py로 직접 합성)
 *   파일 = 82.285714초 고리 + 앞 2초를 덧붙임 → loopStart=0.5, loopEnd=0.5+LOOP 로 이음매 없이 반복.
 * 효과음: assets/shared/sfx.mp3 한 파일(스프라이트) + 아래 SFX 표(시작초, 길이)
 *   터치·보상·사람 소리는 tools/make_sfx.py로 합성, 강아지 목소리는 Freesound CC0 실제 녹음(tools/dog_src/SOURCES.md).
 * 브라우저 자동재생 정책 때문에 첫 터치·클릭·키 입력 때 소리를 켠다.
 * 브금·효과음은 따로 끄고 켜며 localStorage('gureum_bgm_off' / 'gureum_sfx_off')에 기억한다. 탭이 가려지면 멈춘다.
 * 페이지에서 쓰기: gsfx('dig') · gsfx('step1',0.6)
 * 붙이기: GureumSound.mount({bgmButton:'bgmBtn', sfxButton:'sfxBtn', bgm:'…/bgm.mp3?v=', sfx:'…/sfx.mp3?v=', sheets:'.sheet'})
 */
(function(){
  /* make_sfx.py가 쓴 sfx.json 그대로(소리 바꾸면 같이 바꿀 것) */
  const SFX={"tap":[0.25,0.09],"open":[0.59,0.46],"close":[1.3,0.46],"toggle":[2.0101,0.14],"nope":[2.4001,0.46],"coin":[3.1102,0.82],"buy":[4.1802,0.8801],"levelup":[5.3103,1.56],"firstfind":[7.1203,1.14],"like":[8.5104,0.45],"step1":[9.2104,0.08],"step2":[9.5404,0.08],"dig":[9.8704,0.25],"plant":[10.3705,0.22],"water":[10.8405,0.8],"harvest":[11.8906,0.62],"cast":[12.7606,0.67],"bite":[13.6806,0.23],"catch":[14.1607,1.1601],"miss":[15.5707,0.85],"worm":[16.6708,0.52],"warp":[17.4408,1.3701],"ball":[19.0609,0.63],"sit":[19.941,0.28],"lie":[20.471,0.4],"place":[21.121,0.25],"memorial":[21.6211,2.0],"letter":[23.8711,0.35],"diary":[24.4712,0.5278],"d_bark":[25.249,0.42],"d_bone":[25.919,1.6],"d_drink":[27.769,2.0],"d_eat":[30.019,1.5],"d_happy":[31.769,1.5],"d_pant":[33.519,1.5],"d_pet":[35.269,1.6962],"d_sleep":[37.2151,1.7],"d_sniff":[39.1651,1.05]};
  const LOOP=82.285714, OFF=0.5, BGM_VOL=0.22, SFX_VOL=0.55;
  const K_BGM='gureum_bgm_off', K_SFX='gureum_sfx_off';
  const rd=k=>{try{return localStorage.getItem(k)!=='1'}catch(e){return true}};
  const wr=(k,on)=>{try{on?localStorage.removeItem(k):localStorage.setItem(k,'1')}catch(e){}};
  let ctx=null, bgmGain=null, sfxGain=null, bgmBuf=null, sfxBuf=null, src=null, unlocked=false;
  let bgmOn=rd(K_BGM), sfxOn=rd(K_SFX), urls={}, btn={}, loading={};
  const last={};

  function makeCtx(){
    if(ctx)return true;
    const AC=window.AudioContext||window.webkitAudioContext; if(!AC)return false;
    try{ctx=new AC()}catch(e){ctx=null;return false}
    bgmGain=ctx.createGain();bgmGain.gain.value=0;bgmGain.connect(ctx.destination);
    sfxGain=ctx.createGain();sfxGain.gain.value=SFX_VOL;sfxGain.connect(ctx.destination);
    return true;
  }
  function load(kind){
    if(kind==='bgm'&&bgmBuf)return Promise.resolve(bgmBuf);
    if(kind==='sfx'&&sfxBuf)return Promise.resolve(sfxBuf);
    if(loading[kind])return loading[kind];
    if(!urls[kind])return Promise.resolve(null);
    loading[kind]=fetch(urls[kind]).then(r=>{if(!r.ok)throw new Error(kind+' '+r.status);return r.arrayBuffer()})
      .then(a=>new Promise((res,rej)=>ctx.decodeAudioData(a,res,rej)))      /* 옛 사파리는 콜백형만 됨 */
      .then(b=>{if(kind==='bgm')bgmBuf=b;else sfxBuf=b;return b})
      .catch(e=>{loading[kind]=null;console.warn('소리를 못 불러왔어요',kind,e);return null});
    return loading[kind];
  }
  function fade(to,sec){
    const t=ctx.currentTime;bgmGain.gain.cancelScheduledValues(t);bgmGain.gain.setValueAtTime(bgmGain.gain.value,t);bgmGain.gain.linearRampToValueAtTime(to,t+sec);
  }
  function resume(){if(ctx&&ctx.state==='suspended')ctx.resume().catch(()=>{})}
  function bgmPlay(){
    if(!bgmOn||!urls.bgm||!makeCtx())return;
    resume();
    if(src){fade(BGM_VOL,1.2);return}
    load('bgm').then(b=>{
      if(!b||!bgmOn||src||document.hidden)return;
      src=ctx.createBufferSource();src.buffer=b;src.loop=true;
      src.loopStart=OFF;src.loopEnd=Math.min(OFF+LOOP,b.duration-0.01);
      src.connect(bgmGain);src.start(0,OFF);fade(BGM_VOL,2.5);
    });
  }
  function bgmPause(){if(ctx&&src)fade(0,0.4)}

  /* 효과음 한 번 — 같은 소리는 0.06초 안에 겹쳐 울리지 않게 */
  function play(name,vol){
    if(!sfxOn||!unlocked||document.hidden)return;
    const s=SFX[name]; if(!s||!makeCtx())return;
    const now=performance.now(); if(last[name]&&now-last[name]<60)return; last[name]=now;
    resume();
    if(!sfxBuf){load('sfx');return}
    const n=ctx.createBufferSource(); n.buffer=sfxBuf;
    let out=sfxGain;
    if(vol!=null&&vol!==1){const g=ctx.createGain();g.gain.value=vol;g.connect(sfxGain);out=g}
    n.connect(out); n.start(0,Math.max(0,s[0]-0.01),s[1]+0.03);
  }

  function paint(){
    if(btn.bgm){btn.bgm.classList.toggle('off',!bgmOn);btn.bgm.setAttribute('aria-pressed',String(bgmOn));
      const t=bgmOn?'배경음악 끄기':'배경음악 켜기';btn.bgm.setAttribute('aria-label',t);btn.bgm.title=t}
    if(btn.sfx){btn.sfx.classList.toggle('off',!sfxOn);btn.sfx.setAttribute('aria-pressed',String(sfxOn));
      const t=sfxOn?'효과음 끄기':'효과음 켜기';btn.sfx.setAttribute('aria-label',t);btn.sfx.title=t}
  }
  function unlock(){
    if(unlocked)return; unlocked=true;
    if(!makeCtx())return;
    resume(); bgmPlay(); if(sfxOn)load('sfx');
  }
  /* 터치 하나하나: 버튼·칩·링크·고르기 칸을 누르면 톡 */
  const TAP_SEL='button,a[href],[role="button"],.chip,select,input[type="checkbox"],input[type="radio"],summary';
  function onDown(e){
    const first=!unlocked; unlock();
    const el=e.target&&e.target.closest?e.target.closest(TAP_SEL):null;
    if(el&&(el===btn.bgm||el===btn.sfx))return;
    if(el){ if(!first||sfxBuf)play('tap'); else load('sfx').then(()=>play('tap')); }
    else if(e.target&&e.target.tagName==='CANVAS')play('tap',0.45);
  }
  /* 창(시트·모달) 열고 닫기 — class 'on' 또는 aria-hidden 로 판단 */
  function watchSheets(sel){
    if(!sel||!window.MutationObserver)return;
    const open=el=>el.classList.contains('on')||el.getAttribute('aria-hidden')==='false';
    const st=new WeakMap();
    const els=[...document.querySelectorAll(sel)];
    els.forEach(el=>st.set(el,open(el)));
    const mo=new MutationObserver(ms=>{
      for(const m of ms){const el=m.target;if(!st.has(el))continue;const o=open(el);if(o!==st.get(el)){st.set(el,o);play(o?'open':'close',0.8)}}
    });
    els.forEach(el=>mo.observe(el,{attributes:true,attributeFilter:['class','aria-hidden']}));
  }
  function mount(o){
    urls.bgm=o.bgm||''; urls.sfx=o.sfx||'';
    btn.bgm=o.bgmButton?document.getElementById(o.bgmButton):null;
    btn.sfx=o.sfxButton?document.getElementById(o.sfxButton):null;
    if(btn.bgm)btn.bgm.addEventListener('click',e=>{e.stopPropagation();bgmOn=!bgmOn;wr(K_BGM,bgmOn);paint();unlocked=true;
      if(bgmOn)bgmPlay();else bgmPause();play('toggle',0.8)});
    if(btn.sfx)btn.sfx.addEventListener('click',e=>{e.stopPropagation();sfxOn=!sfxOn;wr(K_SFX,sfxOn);paint();unlocked=true;
      if(makeCtx()){resume();if(sfxOn)load('sfx').then(()=>play('toggle',0.8))}});
    paint();
    addEventListener('pointerdown',onDown,true);
    addEventListener('keydown',unlock,true);
    ['touchend','click'].forEach(ev=>addEventListener(ev,()=>{unlock();resume()},true));   /* iOS는 손을 뗄 때 소리를 열어 준다 */
    document.addEventListener('visibilitychange',()=>{
      if(!ctx)return;
      if(document.hidden)ctx.suspend().catch(()=>{});
      else if(unlocked){resume();if(bgmOn&&!src)bgmPlay()}
    });
    watchSheets(o.sheets);
  }
  window.gsfx=play;
  window.GureumSound={mount,play,
    _state:()=>({bgmOn,sfxOn,unlocked,ctx:ctx&&ctx.state,bgmLoaded:!!bgmBuf,sfxLoaded:!!sfxBuf,playing:!!src,vol:bgmGain&&+bgmGain.gain.value.toFixed(3)})};
})();
