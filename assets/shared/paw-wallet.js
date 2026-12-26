/* 발도장 지갑 — 방(room3d)과 마을(index)이 같이 쓰는 한 곳 (2026-12-21)
   · 게스트: 예전처럼 이 기기(localStorage 'gureum_room3d_wallet_v1')에만 저장한다.
   · 로그인 + 서버 표(supabase-wallet.sql)가 있으면: 화면은 지금처럼 바로 바꿔 보여 주고(빠르게),
     같은 일을 서버 함수 paw_wallet(act)로 보낸다. 숫자는 서버가 정하고, 서버 답이 오면 그 값으로 맞춘다.
   · 처음 로그인한 기기의 게스트 발도장·가방·레벨(경험치)·횟수·칭호는 계정으로 한 번 옮긴다(서버가 상한을 둔다). 옮기기 전 게스트 지갑은 따로 보관.
   · 서버 표가 아직 없거나(SQL 실행 전) 연결이 안 되면 이 기기 저장 그대로 동작한다. */
(function(){
  'use strict';
  var KEY='gureum_room3d_wallet_v1', META='gureum_wallet_meta_v1', GUEST='gureum_wallet_guest_backup_v1';
  var QUIET={'done today':1,'already':1,'care max':1,'free max':1,'already imported':1};   // 서버가 '이미 받음'이라 한 것 — 조용히 맞추기만
  var mode='pending', client=null, uid=null, queue=[], busy=false, booted=null, syncFns=[], rejectFns=[];

  function jget(k){ try{ return JSON.parse(localStorage.getItem(k)||'null'); }catch(e){ return null; } }
  function jset(k,v){ try{ v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v)); return true; }catch(e){ return false; } }
  function kstDay(){ return new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Seoul'}); }
  function normDay(d){ var m=/^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(d||''); return m?m[1]+'-'+('0'+m[2]).slice(-2)+'-'+('0'+m[3]).slice(-2):''; }
  function norm(w){
    w=(w&&typeof w==='object')?w:{};
    return {kk:(typeof w.kk==='number'&&w.kk>=0)?Math.floor(w.kk):0,
      bag:(w.bag&&typeof w.bag==='object')?w.bag:{}, once:(w.once&&typeof w.once==='object')?w.once:{},
      day:normDay(w.day), care:(typeof w.care==='number')?w.care:0,
      prof:(w.prof&&typeof w.prof==='object')?w.prof:{}};          // 12-23 레벨·포인트·횟수·칭호·별명(서버 paw_wallets.prof)
  }
  function read(){ return norm(jget(KEY)); }
  function isEmpty(w){ return !w.kk && !Object.keys(w.bag).some(function(k){ return w.bag[k]>0; }) && !(w.prof&&w.prof.xp>0); }   // 12-26: 게스트 경험치도 옮길 거리
  function hasToken(){ try{ return Object.keys(localStorage).some(function(k){ return /^sb-.*-auth-token$/.test(k); }); }catch(e){ return false; } }

  function apply(w){                                   // 서버 값을 이 기기 지갑에 쓰고 화면에 알림
    w=norm(w);
    /* 방 장식(deco:<id>)은 방에 놓고 빼는 게 이 기기에서만 일어나서(가구 배치도 이 기기 저장) 이 기기 값이 있으면 그걸 쓴다.
       서버엔 '산 기록'만 있다(buy_deco) — 다른 기기에서는 서버 기록대로 가방에 들어 있다 */
    var old=read().bag; Object.keys(old).forEach(function(k){ if(/^deco:/.test(k)) w.bag[k]=old[k]; });
    jset(KEY,w); jset(META,{uid:uid});
    syncFns.forEach(function(f){ try{ f(w); }catch(e){} });
  }
  function rpc(act,arg,n){
    var p={act:act}; if(arg!=null) p.arg=String(arg); if(n!=null&&n!==1) p.n=n;
    return client.rpc('paw_wallet',p).then(function(r){ if(r.error) throw r.error; return r.data; });
  }
  function pump(){
    if(busy||mode!=='account') return;
    if(!queue.length) return;
    busy=true;
    var op=queue.shift(), last=null;
    rpc(op[0],op[1],op[2]).then(function(d){
      last=d&&d.w;
      if(op[3]){ if(d&&d.w) apply(d.w); op[3](d); return; }   // call(): 답을 기다리는 일(낚시처럼 서버가 결과를 정함)
      if(d&&!d.ok&&!QUIET[d.why]) rejectFns.forEach(function(f){ try{ f(op[0],d.why); }catch(e){} });
    },function(e){
      console.warn('[발도장] 서버 저장 실패',e&&e.message||e);
      if(op[3]) op[3](null);
      return rpc('get').then(function(d){ last=d&&d.w; },function(){});
    }).then(function(){
      busy=false;
      if(queue.length) return pump();
      if(last) apply(last);                            // 줄이 다 비었을 때만 맞춘다(뒤에 보낸 일이 화면에서 잠깐 사라지지 않게)
    });
  }
  function toGuest(){                                  // 로그아웃 상태: 계정 사본이 남아 있으면 게스트 지갑으로 되돌림
    var meta=jget(META);
    if(meta&&meta.uid&&!hasToken()){ jset(KEY,jget(GUEST)||norm(null)); jset(META,null); syncFns.forEach(function(f){ try{ f(read()); }catch(e){} }); }
    mode='local'; queue=[];
  }

  async function bootInner(c){
    if(!c){ toGuest(); return; }
    var s=null; try{ s=(await c.auth.getSession()).data.session; }catch(e){}
    if(!s||!s.user){ toGuest(); return; }
    client=c; uid=s.user.id;
    var d;
    try{ d=await rpc('get'); }catch(e){ mode='local'; queue=[]; console.info('[발도장] 서버 지갑 없음 — 이 기기 저장으로 동작',e&&e.message||e); return; }
    var w=d.w, meta=jget(META)||{};
    if(!w.imported&&!meta.uid){                         // 이 기기 지갑은 게스트 것 → 한 번 옮김(그 전에 보낸 일들도 그 안에 들어 있음)
      var g=read(), cut=queue.length;
      if(!isEmpty(g)){
        jset(GUEST,g);
        try{ var r=await rpc('import',JSON.stringify(g)); w=r.w; queue=queue.slice(cut); }catch(e){}
      }
    }                                                    // meta.uid가 다른 계정이면 그 계정 사본이라 옮기지 않음
    mode='account';
    try{                                                 // 12-26 아이 효과: 이 기기 친밀도(방)가 계정보다 크면 계정으로 한 번 옮김(서버가 1000까지, 낮추지 않음)
      var bl=jget('gureum_room3d_bond_v1'), la=bl&&typeof bl.aff==='number'?Math.floor(bl.aff):0;
      if(la>(((w.prof||{}).bond)|0)&&!((w.once||{}).bondimp)) queue.push(['bond_sync',String(la),1]);
    }catch(e){}
    if(queue.length){ apply(w); pump(); } else apply(w);
  }

  window.PawWallet={
    KEY:KEY,
    get mode(){ return mode; },
    read:read, kstDay:kstDay, normDay:normDay,
    /* boot(supabase client | null): 로그인 세션이 있으면 서버 지갑으로, 없으면 이 기기 지갑으로. 한 번만 */
    boot:function(c){ if(!booted) booted=bootInner(c||null).catch(function(e){ mode='local'; queue=[]; console.warn('[발도장]',e); }); return booted; },
    /* 화면에서 지갑을 바꾼 뒤 같은 일을 서버에 알림. 게스트면 아무것도 안 함 */
    send:function(act,arg,n){
      if(mode==='local') return;
      queue.push([act,arg==null?null:arg,n==null?1:n]);
      if(mode==='account') pump();
    },
    /* 서버 답이 필요한 일(낚시: 서버가 물고기를 정함). 줄 맨 뒤에 넣고 답 {ok,why,w,got}을 돌려준다. 게스트·연결 없음이면 null */
    call:function(act,arg,n){
      if(mode!=='account') return Promise.resolve(null);
      return new Promise(function(res){ queue.push([act,arg==null?null:arg,n==null?1:n,res]); pump(); });
    },
    /* 보낸 일이 서버에 다 닿을 때까지(최대 ms) 기다림 — 바로 새로고침하는 곳(분양)에서 쓴다 */
    idle:function(ms){ var t0=Date.now(); return new Promise(function(res){ (function chk(){ if(mode!=='account'||(!busy&&!queue.length)||Date.now()-t0>(ms||3000)) res(); else setTimeout(chk,80); })(); }); },
    onSync:function(f){ syncFns.push(f); },
    onReject:function(f){ rejectFns.push(f); },
    state:function(){ return {mode:mode,uid:uid,queue:queue.length,busy:busy}; }
  };
})();
