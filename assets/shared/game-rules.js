/* 구름별 정원 · 마을 놀이 규칙(12-23)
   레벨·스킬포인트·낚시·땅파기·미끼·칭호 숫자를 한 곳에 모은 파일. 화면(index.html)이 보여 줄 때 쓰고,
   게스트(이 기기 지갑)는 여기 local() 이 서버(supabase-wallet.sql paw_wallet)와 같은 규칙으로 계산한다.
   숫자를 바꾸면 supabase-wallet.sql 의 같은 값도 같이 바꾼다. */
(function(){
  const FISH={songsari:0,pirami:0,beodeulchi:0,bungeo:0,ingeo:0,mikkuraji:0,megi:0,gajae:0,ureongi:0,daseulgi:0,
    ssogari:1,baemjangeo:1,mujigaesongeo:1,euneo:1,geobugi:1,gaeguri:1,geumbungeo:2,bidaningeo:2,cheolgapsangeo:2,gureum:3};
  const PRICE=[2,6,15,40], SELL_MAX=20, BAIT_COST=1;
  /* 경험치(12-26 사용자: "오래걸리고 어렵거나 확률이 낮은걸 성공했을땐 경험치를 더 줘야 해")
     잡기 흔함 3·귀함 10·희귀 40·전설 200, 새 종류 처음 +10 · 팔기 = 한 개 값의 절반 올림 · 수확 = 기른 날 × 10 · 심기 2·물 2 · 던지기 1·땅파기 2·간식 교환 1 */
  const FXP=[3,10,40,200], FIRST_XP=10, PLANT_XP=2, WATER_XP=2, DIG_XP=2, HARVEST_XP_DAY=10;
  const CROP_DAYS={carrot:1,sweetpotato:2,pumpkin:3,blueberry:4};       // index.html CROPS 와 같게
  const sellXp=e=>Math.ceil(e/2);
  /* 땅파기 보물(12-26 사용자: "땅팔때 지렁이말고 다른것도 나오게"). 한 번 파면 하나. p = 나올 확률(합 1)
     worm = 지렁이(미끼 bait:basic) · seed = 씨앗 봉투(작물 하나 골라 seed:<작물>, 텃밭에 공짜로 심기)
     나머지는 가방 find:<id>, 팔면 price(종류마다 하루 SELL_MAX개) · xp = 찾았을 때 더 주는 경험치 · 도감은 once 의 find:<id> */
  const FINDS=[
    {id:'worm',  n:'지렁이',        p:0.68},
    {id:'button',n:'펠트 단추',     p:0.15,  price:3},
    {id:'acorn', n:'도토리',        p:0.10,  price:1},
    {id:'seed',  n:'씨앗 봉투',     p:0.05},
    {id:'shell', n:'반짝 조개껍질', p:0.015, price:15, xp:15},
    {id:'letter',n:'유리병 편지',   p:0.004, price:40, xp:40},
    {id:'cloud', n:'구름 조각',     p:0.001, price:100,xp:150}];
  const FIND_BY={}; FINDS.forEach(f=>FIND_BY[f.id]=f);
  const DEX_FINDS=FINDS.filter(f=>f.id!=='worm').map(f=>f.id);         // 땅속 도감 6종
  const ACORN_TRADE=['cheese',5];                                      // 도토리 5개 → 치즈볼 1개
  /* 아이 효과(12-26 사용자: 아이는 일하지 않고 옆에서 같이 논다, "약간 악세서리 효과마냥").
     친밀도(방에서 간식을 먹으면 참) 10단계. 1~3단계에서 재롱(앉아·손·하이파이브)을 배우는 문턱과 같다.
     같이 파기 = 땅 팔 때 아이가 보물을 하나 더 찾을 확률 · 먼저 짖기 = 입질 때 짖어 줘서 놓칠 확률이 준다(%p) · 킁킁 찾기 = 물 줄 때 씨앗 봉투 확률.
     친밀도 저장: 방 gureum_room3d_bond_v1.aff(이 기기) + 지갑 prof.bond(계정은 서버가 셈). 둘 중 큰 값을 쓴다 */
  const BOND_SNACK={sweetpotato:6,jerky:10,cheese:8,strawberry:5,watermelon:5,cake:25};   // room3d.html 과 같게
  const BOND_LV=[15,40,80,140,220,320,450,600,800,1000];
  const bondLevel=a=>{let l=0;while(l<BOND_LV.length&&(a|0)>=BOND_LV[l])l++;return l};
  const PUP_FX=[[0,0,0],[2,0,0],[2,1,0],[3,1,3],[4,2,3],[5,2,5],[6,3,5],[7,3,7],[8,4,7],[9,4,9],[10,5,10]];   // 단계마다 [같이 파기 %, 먼저 짖기 %p, 킁킁 찾기 %]
  const PUP_SKILLS=[{i:0,n:'같이 파기',d:'땅 팔 때 아이도 옆에서 파다가 보물을 하나 더 찾아요',f:v=>'보물 하나 더 '+v+'%'},
    {i:1,n:'먼저 짖기',d:'입질이 오면 아이가 먼저 짖어 줘요',f:v=>'놓칠 확률 -'+v+'%'},
    {i:2,n:'킁킁 찾기',d:'물 줄 때 아이가 밭을 킁킁하다 씨앗 봉투를 찾아요',f:v=>'씨앗 봉투 '+v+'%'}];
  const pupFx=a=>PUP_FX[bondLevel(a)];
  const pupUnlock=i=>PUP_FX.findIndex(r=>r[i]>0);                      // 그 효과가 처음 생기는 단계
  function rollFind(noWorm){                                           // 땅속 표에서 하나 뽑기(아이는 지렁이 말고)
    const list=noWorm?FINDS.filter(f=>f.id!=='worm'):FINDS, tot=list.reduce((a,f)=>a+f.p,0);
    let x=Math.random()*tot;for(const f of list){if(x<f.p)return f;x-=f.p}return list[list.length-1]}
  const BAITS={
    basic:      {n:'지렁이',      esc:0.30,unc:1,rare:1,how:'발도장 1개 · 연못가 땅파기로 공짜', fx:'효과 없음'},
    carrot:     {n:'당근 미끼',   esc:0.15,unc:1,rare:1,how:'당근 1개 → 2개',   fx:'놓칠 확률 15%'},
    sweetpotato:{n:'고구마 떡밥', esc:0.30,unc:2,rare:1,how:'고구마 1개 → 2개', fx:'귀한 물고기 2배'},
    good:       {n:'단호박 경단', esc:0.30,unc:1,rare:3,how:'단호박 1개 → 1개', fx:'희귀·전설 3배'},
    blueberry:  {n:'블루베리 경단',esc:0.20,unc:1,rare:5,how:'블루베리 1개 → 1개',fx:'희귀·전설 5배 · 놓칠 확률 20%'}};
  // 효과 표시는 숫자에서 바로 만든다(12-23 사용자: "놓칠 확률 20%↓" 식으로). 지렁이(놓칠 확률 30%)가 기준.
  Object.values(BAITS).forEach(b=>{const f=[];
    if(b.esc<BAITS.basic.esc)f.push('놓칠 확률 '+Math.round((BAITS.basic.esc-b.esc)*100)+'%↓');
    if(b.unc>1)f.push('귀한 물고기 확률 '+b.unc+'배↑');
    if(b.rare>1)f.push('희귀·전설 확률 '+b.rare+'배↑');
    b.fx=f.length?f.join(' · '):'효과 없음'});
  const TRADES={carrot:['carrot',2],sweetpotato:['sweetpotato',2],pumpkin:['good',1],blueberry:['blueberry',1]};
  // 수확물 → 간식 바꾸기(12-24, 마을 상점): [간식 id, 필요한 수확물, 개수]. 밭 한 번 수확(2개) = 간식 하나 꼴. 케이크는 바꾸기 없음
  const SNACK_TRADES=[['watermelon','carrot',2],['sweetpotato','sweetpotato',2],['cheese','pumpkin',2],['strawberry','blueberry',1],['jerky','blueberry',2]];
  const MAX_LV=101;
  const need=l=>Math.round(10*Math.pow(l,1.4));                       // l → l+1 에 필요한 경험치
  function levelOf(xp){let l=1,acc=0;while(l<MAX_LV){acc+=need(l);if(xp<acc)break;l++}return l}
  function xpAt(l){let acc=0;for(let i=1;i<l;i++)acc+=need(i);return acc}  // l레벨이 되는 누적 경험치
  const SKILLS=[
    {id:'walk',n:'걷는 속도',fx:p=>p?'+'+(p*2)+'%':'기본 속도'},
    {id:'fish',n:'낚시',fx:p=>p?'-'+(p*2.5)+'% 시간':'기본 시간'},
    {id:'dig', n:'땅파기',fx:p=>p?'-'+(p*2.5)+'% 시간':'기본 10초'},
    {id:'farm',n:'농사',fx:p=>p?'-'+(p*2.5)+'% 시간':'기본 10초'},
    {id:'biz', n:'사업가',fx:p=>p?'1.5배 '+p+'% · 2배 '+(p*0.25)+'%':'가챠 없음'}];
  const SKILL_MAX=20;
  const walkSpeed=p=>2.2*(1+0.02*(p|0));                              // 초당 m. 강아지는 이 0.8배
  const workMul=p=>1-0.025*(p|0);                                     // 낚시·땅파기·농사 시간 배수
  /* 칭호: 활동 사다리(100번마다 1단, 1,000번부터 1,000번마다, 19단까지) + 한 번만 받는 칭호 */
  const LADDER={
    fish:   {n:'낚시',u:'마리',names:[[100,'낚린이'],[300,'어두진미'],[500,'비린내'],[1000,'시간 빌게이츠'],[3000,'연못귀신'],[5000,'연쇄살어마'],[10000,'강태공']]},
    dig:    {n:'땅파기',u:'번',names:[[100,'흙믈리에'],[300,'지렁인력사무소'],[500,'삽병장님'],[1000,'포크레인간'],[3000,'싱크홀릭'],[5000,'시추선'],[10000,'지렁사자']]},
    harvest:{n:'수확',u:'번',names:[[100,'손에 흙만 묻힌 사람'],[300,'흙냄새'],[500,'당근자판기'],[1000,'고구마스터'],[3000,'갓생갓농'],[5000,'농협'],[10000,'농협본점']]},
    sell:   {n:'장사',u:'마리',names:[[100,'티끌부자'],[300,'돈냄새'],[500,'돈나무'],[1000,'돈귀신'],[3000,'사장님'],[5000,'회장님'],[10000,'워렌버핏']]},
    like:   {n:'꼬순내',u:'개',names:[[100,'꼬수운사람'],[300,'인플루엔자'],[500,'난리자베스'],[1000,'꼬순내 그자체'],[3000,'"강아지"'],[5000,'"개"'],[10000,'"강형웁"']]}};
  const ONCE={legend:'구름을 낚은 사람',cloud:'구름 캔 사람',dex:'연못 박사',jackpot:'대박 손님',reunion:'다시 만난 날',warm:'따뜻한 이웃',neighbor:'새내기 이웃',lv10:'열 걸음',lv50:'쉰 걸음',lv101:'구름 꼭대기'};
  const ONCE_HOW={legend:'전설 구름 물고기 낚기',cloud:'땅속에서 구름 조각 찾기',dex:'물고기 도감 20종',jackpot:'사업가 2배 처음',reunion:'추모함 완성',warm:'다른 집 10곳 추모',neighbor:'집 분양받기',lv10:'10레벨',lv50:'50레벨',lv101:'101레벨'};
  /* 12-26 점검(사용자 "전부다하자"): 5레벨마다 선물, 10레벨마다 크게. 서버 paw_wallet 'lvgift'와 같은 표(supabase-wallet.sql)
     · 5: 꼬마 다육이(이미 있으면 발도장 100) · 10: 뜨개 방석(이미 있으면 발도장 130)
     · 15·25·35…: 간식 꾸러미(육포 2·치즈볼 2) · 20·30·40…: 강아지 생일 케이크 1 + 발도장 50 */
  const ROOM_XP={daily:2,care:1,diary:3};   // 12-26: 방 돌보기 경험치 조금(하루 첫 방문·돌보기(발도장 받을 때만, 하루 5번)·일기) — 서버 daily/care/diary와 같게
  function lvGift(L){
    if(!(L>=5&&L%5===0&&L<=MAX_LV))return null;
    if(L===5)return{deco:'succulent',alt:100,text:'꼬마 다육이'};
    if(L===10)return{deco:'knitcushion',alt:130,text:'뜨개 방석'};
    if(L%10===5)return{bag:{jerky:2,cheese:2},text:'간식 꾸러미(닭가슴살 육포 2·치즈볼 2)'};
    return{bag:{cake:1},kk:50,text:'강아지 생일 케이크와 발도장 50개'};
  }
  const tierOf=n=>n<100?0:n<=1000?Math.floor(n/100):Math.min(19,10+Math.floor((n-1000)/1000));
  function titleText(id,n){
    if(!id)return'';
    if(ONCE[id])return ONCE[id];
    const L=LADDER[id];if(!L||n<100)return'';
    let nm=L.names[0][1];L.names.forEach(([c,t])=>{if(n>=c)nm=t});
    return nm+' '+tierOf(n)+'단';
  }
  function titlesOwned(prof){
    const p=prof||{},c=p.cnt||{},t=p.ttl||{},lv=levelOf(p.xp|0),out=[];
    Object.keys(LADDER).forEach(k=>{if((c[k]|0)>=100)out.push(k)});
    Object.keys(ONCE).forEach(k=>{if(t[k]||(k==='lv10'&&lv>=10)||(k==='lv50'&&lv>=50)||(k==='lv101'&&lv>=101))out.push(k)});
    return out;
  }
  const BAD=['시발','씨발','ㅅㅂ','병신','ㅂㅅ','좆','존나','개새','새끼','fuck','shit','bitch','운영자','관리자','admin'];
  function nickWhy(s){s=(s||'').trim();if(!/^[가-힣a-zA-Z0-9]{2,10}$/.test(s))return'nick form';if(BAD.some(b=>s.toLowerCase().includes(b)))return'nick word';return''}
  /* 게스트용: 서버 paw_wallet 과 같은 규칙. w 는 이 기기 지갑 객체(바꿔서 돌려줌) */
  function bagAdd(w,k,n){const v=(w.bag[k]|0)+n;if(v>0)w.bag[k]=v;else delete w.bag[k]}
  function local(w,act,arg,n,today){
    w.bag=w.bag||{};w.once=(w.once&&typeof w.once==='object')?w.once:{};
    const p=w.prof=(w.prof&&typeof w.prof==='object')?w.prof:{};p.pts=p.pts||{};p.cnt=p.cnt||{};p.ttl=p.ttl||{};p.xp=p.xp|0;
    const now=Date.now()/1000, xp=a=>{p.xp+=a}, cnt=(k,a)=>{p.cnt[k]=(p.cnt[k]|0)+(a||1)};
    let ok=true,why='',got=null;
    if(act==='buy_bait'){if(w.kk<BAIT_COST){ok=false;why='not enough'}else{w.kk-=BAIT_COST;bagAdd(w,'bait:basic',1)}}
    else if(act==='dig'){if(now-(p.dig_at||0)<10*workMul(p.pts.dig)-0.6){ok=false;why='too fast'}else{p.dig_at=now;xp(DIG_XP);cnt('dig');
      const give=f=>{if(f.id==='worm'){bagAdd(w,'bait:basic',1);return'worm'}
        const first=!w.once['find:'+f.id];w.once['find:'+f.id]=1;let g;
        if(f.id==='seed'){const cs=Object.keys(CROP_DAYS),c=cs[Math.floor(Math.random()*cs.length)];bagAdd(w,'seed:'+c,1);g='seed:'+c}
        else{bagAdd(w,'find:'+f.id,1);g=f.id}
        xp(f.xp||0);if(f.id==='cloud')p.ttl.cloud=1;return first?g+':new':g};
      got=give(rollFind(false));
      if(Math.random()*100<pupFx(p.bond)[0])got+='|'+give(rollFind(true))}}     // 아이 효과: 같이 파기(답 뒤에 '|아이가 찾은 것')
    else if(act==='water'){if(now-(p.water_at||0)<8){ok=false;why='too fast'}else{p.water_at=now;xp(WATER_XP);
      if(Math.random()*100<pupFx(p.bond)[2]){const cs=Object.keys(CROP_DAYS),c=cs[Math.floor(Math.random()*cs.length)];bagAdd(w,'seed:'+c,1);w.once['find:seed']=1;got='seed:'+c}}}   // 아이 효과: 킁킁 찾기
    else if(act==='trade_bait'){const t=TRADES[arg];if(!t)return{ok:false,why:'bad key',w};if((w.bag['crop:'+arg]|0)<1){ok=false;why='empty'}else{bagAdd(w,'crop:'+arg,-1);bagAdd(w,'bait:'+t[0],t[1])}}
    else if(act==='fish'){
      const kind=String(arg).split(':')[0],b=BAITS[kind],k='bait:'+kind;if(!b)return{ok:false,why:'bad key',w};
      if((w.bag[k]|0)<1){ok=false;why='no bait'}
      else if(now-(p.fish_at||0)<9*workMul(p.pts.fish)-0.6){ok=false;why='too fast'}
      else{bagAdd(w,k,-1);p.fish_at=now;xp(1);
        if(/:miss$/.test(arg)){}
        else if(Math.random()<b.esc-pupFx(p.bond)[1]/100)why='escaped';   // 아이 효과: 먼저 짖기
        else{const x=Math.random(),r=x<0.001*b.rare?3:x<0.011*b.rare?2:x<0.011*b.rare+0.12*b.unc?1:0;
          const pool=Object.keys(FISH).filter(id=>FISH[id]===r);got=pool[Math.floor(Math.random()*pool.length)];
          bagAdd(w,'fish:'+got,1);if(!w.once['fish:'+got])xp(FIRST_XP);w.once['fish:'+got]=1;xp(FXP[r]);cnt('fish');
          if(r===3)p.ttl.legend=1;if(Object.keys(w.once).filter(o=>o.startsWith('fish:')).length>=20)p.ttl.dex=1}}}
    else if(act==='sell_fish'||act==='sell_find'){                    // 물고기 팔기 · 땅속에서 찾은 것 팔기(같은 규칙)
      const isF=act==='sell_fish',pr=isF?PRICE[FISH[arg]]:(FIND_BY[arg]||{}).price,bk=(isF?'fish:':'find:')+arg,sk=isF?arg:'find:'+arg,c=w.bag[bk]|0;n=n||1;
      if(pr==null)return{ok:false,why:'no such item',w};
      if(p.sold_day!==today){p.sold_day=today;p.sold={}}p.sold=p.sold||{};const s=p.sold[sk]|0;
      if(n<1||n>c){ok=false;why='empty'}else if(s+n>SELL_MAX){ok=false;why='sell max'}
      else{const bz=p.pts.biz|0;let e=0,m=0,gx=0;
        for(let i=0;i<n;i++){const q=Math.random();let v=pr;if(q<0.0025*bz){v=pr*2;m=2}else if(q<0.0125*bz){v=Math.ceil(pr*1.5);if(m<1)m=1}e+=v;gx+=sellXp(v)}
        bagAdd(w,bk,-n);w.kk+=e;p.sold[sk]=s+n;xp(gx);cnt('sell',n);if(m===2)p.ttl.jackpot=1;got=e+':'+m}}
    else if(act==='skill'){
      if(!SKILLS.some(s=>s.id===arg))return{ok:false,why:'bad key',w};
      const lv=levelOf(p.xp),sp=Object.values(p.pts).reduce((a,b)=>a+(b|0),0);
      if(sp>=lv-1){ok=false;why='no points'}else if((p.pts[arg]|0)>=SKILL_MAX){ok=false;why='skill max'}else p.pts[arg]=(p.pts[arg]|0)+1}
    else if(act==='title'){const own=titlesOwned(p);if(!arg)p.title='';else if(own.includes(arg))p.title=arg;else{ok=false;why='no title'}}
    else if(act==='lvgift'){const L=parseInt(arg,10),g=lvGift(L);if(!g)return{ok:false,why:'bad key',w};
      if(levelOf(p.xp)<L){ok=false;why='low level'}else if(w.once['lvgift:'+L]){ok=false;why='already'}
      else{w.once['lvgift:'+L]=1;
        if(g.deco){if((w.bag['deco:'+g.deco]|0)>0){w.kk+=g.alt;got='kk:'+g.alt}else{bagAdd(w,'deco:'+g.deco,1);got='deco:'+g.deco}}
        else{Object.keys(g.bag).forEach(k=>bagAdd(w,k,g.bag[k]));if(g.kk)w.kk+=g.kk;got='bag'}}}
    else if(act==='plant'){xp(PLANT_XP)}
    else if(act==='plant_seed'){if(!CROP_DAYS[arg])return{ok:false,why:'bad key',w};if((w.bag['seed:'+arg]|0)<1){ok=false;why='empty'}else{bagAdd(w,'seed:'+arg,-1);xp(PLANT_XP)}}
    else if(act==='harvest'){xp(HARVEST_XP_DAY*(CROP_DAYS[arg]||1));cnt('harvest')}
    else if(act==='trade_acorn'){if((w.bag['find:acorn']|0)<ACORN_TRADE[1]){ok=false;why='empty'}else{bagAdd(w,'find:acorn',-ACORN_TRADE[1]);bagAdd(w,ACORN_TRADE[0],1);xp(1)}}
    else if(act==='trade_snack'){const t=SNACK_TRADES.find(x=>x[0]===arg);if(!t)return{ok:false,why:'bad key',w};if((w.bag['crop:'+t[1]]|0)<t[2]){ok=false;why='empty'}else{bagAdd(w,'crop:'+t[1],-t[2]);bagAdd(w,t[0],1);xp(1)}}
    else return{ok:false,why:'bad act',w};
    return{ok,why,got,w};
  }
  window.GureumGame={BOND_SNACK,BOND_LV,bondLevel,PUP_FX,PUP_SKILLS,pupFx,pupUnlock,FISH,PRICE,FXP,FIRST_XP,PLANT_XP,WATER_XP,DIG_XP,HARVEST_XP_DAY,CROP_DAYS,sellXp,FINDS,FIND_BY,DEX_FINDS,ACORN_TRADE,SELL_MAX,BAIT_COST,BAITS,TRADES,SNACK_TRADES,MAX_LV,need,levelOf,xpAt,SKILLS,SKILL_MAX,walkSpeed,workMul,
    LADDER,ONCE,ONCE_HOW,lvGift,ROOM_XP,tierOf,titleText,titlesOwned,nickWhy,local};
})();
