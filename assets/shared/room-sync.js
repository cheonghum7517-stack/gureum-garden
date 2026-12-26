/* 내 아이 방·아이·캐릭터를 계정(Supabase public.rooms)과 맞추는 곳 — 마을(index)과 방(room3d)이 같이 쓴다 (2026-12-26)
   12-26 사용자: "같은 계정이면 어느 기기로 접속하던 하나만 뜨게" → 로그인하면 아이(견종·털색·이름·사진)·추모함·일기·헌화·방명록·
   캐릭터(여/남)를 계정 것으로 쓴다.
   · 이 기기와 계정이 다르고 어느 쪽이 맞는지 모를 때(이 기기에서 처음 로그인했는데 게스트 때 만든 방이 있음 등)는 덮어쓰지 않고
     한 번 묻는다. 고르지 않은 쪽도 지우지 않고 이 기기 보관함(BACKUPS)에 쌓아 둔다(보관함은 지우지 않음).
   · 보관함에 못 쓰면(저장 공간 부족) 아무것도 덮어쓰지 않는다.
   · 계정에 방이 없으면 이 기기 것을 올린다. 다른 계정이 쓰던 기기면 그 계정 것은 보관함에 넣고 지금 계정 것을 받는다.
   읽고 쓰는 표는 rooms(본인 행만, RLS) 하나. 메인 비석(memorials)은 건드리지 않는다. */
(function(){
  'use strict';
  var KEYS={shelf:'gureum_room3d_shelf_v1',diary:'gureum_room3d_diary_v1',flowers:'gureum_room3d_flowers_v1',
    dog:'gureum_room3d_dog_v1',guest:'gureum_room3d_guestbook_v1'};
  var CHAR_KEY='gureum_village_char';
  var META_KEY='gureum_room3d_cloud_v1';                    // {uid, at:서버 updated_at, dirty}
  var OLD_BACKUP='gureum_room3d_local_backup_v1';           // 예전 한 칸 보관(덮이던 것) — 보관함으로 옮기고 그대로 둔다
  var BACKUPS='gureum_room_backups_v2';                     // [{at,from:'device'|'account'|'old',uid,room}] 쌓기만
  var MAX=1900000;                                          // 표 제약(2MB)보다 조금 작게

  function js(k){ try{ var r=localStorage.getItem(k); return r?JSON.parse(r):null; }catch(e){ return null; } }
  function meta(){ return js(META_KEY)||{}; }
  function setMeta(o){ try{ localStorage.setItem(META_KEY,JSON.stringify(o)); }catch(e){} }
  function markDirty(){ var m=meta(); m.dirty=1; setMeta(m); }
  function local(){
    var ch=null; try{ ch=localStorage.getItem(CHAR_KEY); }catch(e){}
    return {data:{v:1,shelf:js(KEYS.shelf),flowers:js(KEYS.flowers),dog:js(KEYS.dog),guest:js(KEYS.guest),char:(ch==='m'||ch==='f')?ch:null},
            diary:js(KEYS.diary)||{}};
  }
  function hasLocal(){ try{ return !!(localStorage.getItem(KEYS.shelf)||localStorage.getItem(KEYS.dog)); }catch(e){ return false; } }
  function fromRow(row){
    var d=(row&&row.data&&typeof row.data==='object')?row.data:{};
    return {data:{v:1,shelf:d.shelf||null,flowers:d.flowers||null,dog:d.dog||null,guest:d.guest||null,char:d.char||null},diary:(row&&row.diary)||{}};
  }
  /* 같은 방인지(언제 저장했는지·캐릭터는 안 봄) */
  function key(room){
    var d=room.data||{}, dog=d.dog?Object.assign({},d.dog):null; if(dog) delete dog.at;
    var di=room.diary&&Object.keys(room.diary).length?room.diary:null;
    return JSON.stringify([d.shelf||null,d.flowers||null,dog,d.guest||null,di]);
  }
  function emptyRoom(room){ var d=room.data||{}; return !d.shelf&&!d.dog; }
  function backup(room,from,uid){                           // 보관함에 쌓기. 못 쓰면 false
    var list=js(BACKUPS); if(!Array.isArray(list)) list=[];
    var old=js(OLD_BACKUP);
    if(old&&!list.some(function(x){ return x.from==='old'; })) list.push({at:old.at||0,from:'old',uid:null,room:old});
    if(room&&!emptyRoom(room)&&!list.some(function(x){ return key(x.room)===key(room); })) list.push({at:Date.now(),from:from,uid:uid||null,room:room});
    try{ localStorage.setItem(BACKUPS,JSON.stringify(list)); return true; }catch(e){ return false; }
  }
  /* 계정 방을 이 기기에 쓴다(지금 이 기기 것은 먼저 보관함에). 바뀐 게 있으면 true */
  function apply(row,uid){
    var want=fromRow(row), cur=local();
    if(hasLocal()&&key(cur)!==key(want)&&!backup(cur,'device',meta().uid||null)){ console.warn('[방 계정] 보관함에 못 써서 계정 방을 받지 않음'); return null; }
    var ch=writeLocal(want); if(ch===null) return null;
    setMeta({uid:uid,at:row.updated_at,dirty:0});
    return ch;
  }
  function writeLocal(want){                                // 방 하나를 이 기기 저장소에 씀. 바뀐 게 있으면 true, 실패 null
    var changed=false;
    try{
      var vals={shelf:want.data.shelf,flowers:want.data.flowers,dog:want.data.dog,guest:want.data.guest,diary:want.diary};
      for(var k in KEYS){
        var v=vals[k], next=(v==null||(k==='diary'&&!Object.keys(v).length))?null:JSON.stringify(v), c=localStorage.getItem(KEYS[k]);
        if(next===null){ if(c!==null){ localStorage.removeItem(KEYS[k]); changed=true; } }
        else if(c!==next){ localStorage.setItem(KEYS[k],next); changed=true; }
      }
      if(want.data.char==='m'||want.data.char==='f'){ if(localStorage.getItem(CHAR_KEY)!==want.data.char){ localStorage.setItem(CHAR_KEY,want.data.char); changed=true; } }
    }catch(e){ console.warn('[방 계정] 쓰기 실패',e); return null; }
    return changed;
  }
  /* 다를 때 나눠서 맞추기: 아이(dog)와 방 살림(추모함·일기·헌화·방명록)을 따로 본다.
     한쪽에만 있으면 그쪽을, 둘 다 있고 다르면 그것만 묻는다(아이를 기기 것으로 골라도 계정 추모함·일기가 사라지지 않게) */
  function part(room){ var d=room.data||{}; return {shelf:d.shelf||null,flowers:d.flowers||null,guest:d.guest||null,diary:room.diary||{}}; }
  function partEmpty(x){
    var tiers=x.shelf&&Array.isArray(x.shelf.tiers)?x.shelf.tiers:[];
    var shelfUsed=tiers.some(function(t){ return t&&(t.photo||String(t.name||'').trim()||(Array.isArray(t.items)&&t.items.some(Boolean))||t.filled); });
    return !shelfUsed&&!(x.flowers&&Object.keys(x.flowers).length)&&!(Array.isArray(x.guest)&&x.guest.length)&&!Object.keys(x.diary||{}).length;
  }
  function dogKey(d){ if(!d) return ''; var o=Object.assign({},d); delete o.at; return JSON.stringify(o); }
  async function merge(acc,dev,askFn){
    var out={data:{v:1},diary:{}};
    var ad=acc.data.dog, dd=dev.data.dog;
    if(ad&&dd&&dogKey(ad)!==dogKey(dd)) out.data.dog=(await askFn('dog',summary(acc),summary(dev)))==='device'?dd:ad;
    else out.data.dog=ad||dd||null;
    var ap=part(acc), dp=part(dev), use;
    if(!partEmpty(ap)&&!partEmpty(dp)&&JSON.stringify(ap)!==JSON.stringify(dp)) use=(await askFn('room',summary(acc),summary(dev)))==='device'?dp:ap;
    else use=partEmpty(ap)?dp:ap;
    out.data.shelf=use.shelf; out.data.flowers=use.flowers; out.data.guest=use.guest; out.diary=use.diary||{};
    out.data.char=acc.data.char||dev.data.char||null;
    return out;
  }
  async function push(client,uid,extra){
    var room=local();
    if(JSON.stringify(room).length>MAX) return {tooBig:true};
    var row=Object.assign({user_id:uid,data:room.data,diary:room.diary,updated_at:new Date().toISOString()},extra||{});
    var r=await client.from('rooms').upsert(row,{onConflict:'user_id'}).select('updated_at').single();
    if(r.error) throw r.error;
    setMeta({uid:uid,at:r.data.updated_at,dirty:0});
    return {at:r.data.updated_at};
  }
  /* 무엇을 할지: 'push' 이 기기 것을 올림 · 'pull' 계정 것을 받음 · 'none' 같음 · 'ask' 사람에게 물음 · 'empty' 둘 다 없음 */
  function decide(uid,row){
    var m=meta(), cur=local(), lh=hasLocal();
    if(!row) return lh?'push':'empty';
    var acc=fromRow(row);
    if(!lh) return emptyRoom(acc)?'none':'pull';
    if(key(cur)===key(acc)) return 'none';
    if(emptyRoom(acc)) return 'push';
    if(m.uid===uid){
      if(m.dirty) return 'push';                            // 이 기기에서 고친 게 더 새것
      if(m.at!==row.updated_at) return 'pull';              // 다른 기기에서 고침, 여기선 안 고침
      return 'ask';                                         // 같은 때 받은 건데 다름(예전 마을 '데려오기'가 올리지 않던 것)
    }
    if(m.uid) return 'pull';                                // 다른 계정이 쓰던 기기 → 그 계정 것은 보관함으로
    return 'ask';                                           // 게스트 때 만든 방 vs 계정 방
  }
  function breedName(b){ try{ var x=(window.GureumDog.BREEDS||[]).find(function(y){ return y.id===b; }); return x?x.label:''; }catch(e){ return ''; } }
  function summary(room){
    var d=room.data||{}, dog=d.dog||{}, sh=d.shelf&&Array.isArray(d.shelf.tiers)?d.shelf.tiers:[];
    var n=sh.filter(function(t){ return t&&(t.photo||String(t.name||'').trim()); }).length;
    var di=room.diary?Object.keys(room.diary).length:0;
    var names=sh.map(function(t){ return t&&String(t.name||'').trim(); }).filter(Boolean).slice(0,3).join(' · ');
    var ph=dog.photo||null; if(!ph) for(var i=0;i<sh.length;i++){ if(sh[i]&&sh[i].photo){ ph=sh[i].photo; break; } }
    return {name:String(dog.name||'').trim(),breed:breedName(dog.breed),photo:ph,shelf:n,diary:di,shelfNames:names,has:!!(d.dog||d.shelf)};
  }
  /* 묻는 창(마을·방 어디서든 같은 모양). 고를 때까지 안 닫힘 */
  function ask(kind,acc,dev){
    return new Promise(function(res){
      var w=document.createElement('div'); w.id='roomSyncAsk';
      w.style.cssText='position:fixed;inset:0;z-index:99999;display:flex;align-items:flex-end;justify-content:center;background:rgba(40,30,20,.35);font-family:inherit';
      var box=document.createElement('div');
      box.style.cssText='width:min(380px,calc(100% - 20px));margin-bottom:calc(16px + env(safe-area-inset-bottom));background:#fffaf2;border:1px solid #e4c99c;border-radius:18px;padding:16px 14px 14px;color:#5a4330;box-shadow:0 10px 30px rgba(60,40,20,.25)';
      function el(t,css,txt){ var e=document.createElement(t); if(css) e.style.cssText=css; if(txt!=null) e.textContent=txt; return e; }
      var isDog=kind==='dog';
      box.appendChild(el('h2','margin:0 0 6px;font-size:16px',isDog?'어느 아이로 할까요?':'어느 추모함·일기를 쓸까요?'));
      box.appendChild(el('p','margin:0 0 10px;font-size:12.5px;line-height:1.5;color:#7a6250',(isDog?'이 기기에 있던 아이와 계정에 저장된 아이가 달라요. 하나를 고르면 어느 기기에서든 그 아이로 보여요.'
        :'이 기기의 추모함·일기와 계정에 저장된 것이 달라요. 하나를 고르면 어느 기기에서든 그걸로 보여요.')+' 고르지 않은 쪽도 지우지 않고 이 기기에 따로 보관해 둬요.'));
      function card(title,s,pick){
        var b=el('button','display:flex;align-items:center;gap:10px;width:100%;text-align:left;margin:0 0 8px;padding:10px;border-radius:14px;border:1px solid #e4c99c;background:#fff;color:inherit;font:inherit;cursor:pointer');
        var im=el('div','flex:none;width:46px;height:46px;border-radius:12px;background:#f3e6cf center/cover no-repeat');
        if(s.photo&&/^data:image\/|^https:\/\//.test(s.photo)) im.style.backgroundImage='url("'+String(s.photo).replace(/"/g,'')+'")';
        var t=el('div','flex:1;min-width:0');
        t.appendChild(el('b','display:block;font-size:13.5px',title));
        if(isDog) t.appendChild(el('span','display:block;font-size:12px;color:#7a6250;margin-top:2px',(s.name||'이름 없음')+(s.breed?' · '+s.breed:'')));
        else{ t.appendChild(el('span','display:block;font-size:12px;color:#7a6250;margin-top:2px','추모함 '+s.shelf+'칸 · 일기 '+s.diary+'개'));
          if(s.shelfNames) t.appendChild(el('span','display:block;font-size:11.5px;color:#9a8270;margin-top:1px',s.shelfNames)); }
        if(im.style.backgroundImage) b.appendChild(im);        // 사진이 없으면 빈 네모를 안 그림
        b.appendChild(t);
        b.onclick=function(){ w.remove(); res(pick); };
        return b;
      }
      box.appendChild(card(isDog?'계정에 저장된 아이':'계정에 저장된 것',acc,'account'));
      box.appendChild(card(isDog?'이 기기의 아이':'이 기기에 있던 것',dev,'device'));
      w.appendChild(box); document.body.appendChild(w);
    });
  }
  /* 로그인했을 때 한 번: 계정 방을 읽고 맞춘다. 돌려주는 값 {act, changed(이 기기 저장소가 바뀌었나), row} */
  async function sync(client,uid,opts){
    opts=opts||{};
    var q=await client.from('rooms').select('data,diary,updated_at,memorial_id').eq('user_id',uid).maybeSingle();
    if(q.error) return {act:'error',error:q.error};
    var row=q.data, act=decide(uid,row);
    if(act==='ask'){
      var acc=fromRow(row), dev=local();
      var merged=await merge(acc,dev,opts.ask||ask);
      if(!backup(dev,'device',meta().uid||null)||!backup(acc,'account',uid)) return {act:'error',row:row};   // 두 쪽 다 먼저 보관
      var wch=writeLocal(merged); if(wch===null) return {act:'error',row:row};
      if(key(merged)===key(acc)){ setMeta({uid:uid,at:row.updated_at,dirty:0}); return {act:'pull',changed:!!wch,row:row}; }
      if(opts.beforePush) await opts.beforePush(row);
      var pr=await push(client,uid,opts.extra&&opts.extra(row));
      return {act:'merge',changed:!!wch,row:Object.assign({},row,{updated_at:pr.at||row.updated_at}),tooBig:!!pr.tooBig};
    }
    if(act==='pull'){ var ch=apply(row,uid); return {act:ch===null?'error':'pull',changed:!!ch,row:row}; }
    if(act==='none'){ if(row) setMeta({uid:uid,at:row.updated_at,dirty:0}); return {act:'none',changed:false,row:row}; }
    if(act==='push'){ if(row&&key(fromRow(row))!==key(local())&&!backup(fromRow(row),'account',uid)) return {act:'error',row:row};   // 덮이는 계정 것도 보관
      if(opts.beforePush) await opts.beforePush(row); var p=await push(client,uid,opts.extra&&opts.extra(row)); return {act:'push',changed:false,row:row,tooBig:!!p.tooBig}; }
    return {act:act,changed:false,row:row};
  }
  window.RoomSync={KEYS:KEYS,CHAR_KEY:CHAR_KEY,META_KEY:META_KEY,BACKUPS:BACKUPS,meta:meta,setMeta:setMeta,markDirty:markDirty,local:local,hasLocal:hasLocal,
    fromRow:fromRow,apply:apply,push:push,decide:decide,summary:summary,ask:ask,sync:sync,backups:function(){ return js(BACKUPS)||[]; }};
})();
