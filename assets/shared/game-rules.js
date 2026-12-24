/* 구름별 정원 · 마을 놀이 규칙(12-23)
   레벨·스킬포인트·낚시·땅파기·미끼·칭호 숫자를 한 곳에 모은 파일. 화면(index.html)이 보여 줄 때 쓰고,
   게스트(이 기기 지갑)는 여기 local() 이 서버(supabase-wallet.sql paw_wallet)와 같은 규칙으로 계산한다.
   숫자를 바꾸면 supabase-wallet.sql 의 같은 값도 같이 바꾼다. */
(function(){
  const FISH={songsari:0,pirami:0,beodeulchi:0,bungeo:0,ingeo:0,mikkuraji:0,megi:0,gajae:0,ureongi:0,daseulgi:0,
    ssogari:1,baemjangeo:1,mujigaesongeo:1,euneo:1,geobugi:1,gaeguri:1,geumbungeo:2,bidaningeo:2,cheolgapsangeo:2,gureum:3};
  const PRICE=[2,6,15,40], FXP=[2,5,10,30], SELL_MAX=20, BAIT_COST=1;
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
  const ONCE={legend:'구름을 낚은 사람',dex:'연못 박사',jackpot:'대박 손님',reunion:'다시 만난 날',warm:'따뜻한 이웃',neighbor:'새내기 이웃',lv10:'열 걸음',lv50:'쉰 걸음',lv101:'구름 꼭대기'};
  const ONCE_HOW={legend:'전설 구름 물고기 낚기',dex:'물고기 도감 20종',jackpot:'사업가 2배 처음',reunion:'추모함 완성',warm:'다른 집 10곳 추모',neighbor:'집 분양받기',lv10:'10레벨',lv50:'50레벨',lv101:'101레벨'};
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
    else if(act==='dig'){if(now-(p.dig_at||0)<10*workMul(p.pts.dig)-0.6){ok=false;why='too fast'}else{p.dig_at=now;xp(2);cnt('dig');bagAdd(w,'bait:basic',1)}}
    else if(act==='water'){if(now-(p.water_at||0)<8){ok=false;why='too fast'}else{p.water_at=now;xp(1)}}
    else if(act==='trade_bait'){const t=TRADES[arg];if(!t)return{ok:false,why:'bad key',w};if((w.bag['crop:'+arg]|0)<1){ok=false;why='empty'}else{bagAdd(w,'crop:'+arg,-1);bagAdd(w,'bait:'+t[0],t[1])}}
    else if(act==='fish'){
      const kind=String(arg).split(':')[0],b=BAITS[kind],k='bait:'+kind;if(!b)return{ok:false,why:'bad key',w};
      if((w.bag[k]|0)<1){ok=false;why='no bait'}
      else if(now-(p.fish_at||0)<9*workMul(p.pts.fish)-0.6){ok=false;why='too fast'}
      else{bagAdd(w,k,-1);p.fish_at=now;xp(1);
        if(/:miss$/.test(arg)){}
        else if(Math.random()<b.esc)why='escaped';
        else{const x=Math.random(),r=x<0.001*b.rare?3:x<0.011*b.rare?2:x<0.011*b.rare+0.12*b.unc?1:0;
          const pool=Object.keys(FISH).filter(id=>FISH[id]===r);got=pool[Math.floor(Math.random()*pool.length)];
          bagAdd(w,'fish:'+got,1);w.once['fish:'+got]=1;xp(FXP[r]);cnt('fish');
          if(r===3)p.ttl.legend=1;if(Object.keys(w.once).filter(o=>o.startsWith('fish:')).length>=20)p.ttl.dex=1}}}
    else if(act==='sell_fish'){
      const r=FISH[arg],c=w.bag['fish:'+arg]|0;n=n||1;
      if(r==null)return{ok:false,why:'no such item',w};
      if(p.sold_day!==today){p.sold_day=today;p.sold={}}p.sold=p.sold||{};const s=p.sold[arg]|0;
      if(n<1||n>c){ok=false;why='empty'}else if(s+n>SELL_MAX){ok=false;why='sell max'}
      else{const bz=p.pts.biz|0,pr=PRICE[r];let e=0,m=0;
        for(let i=0;i<n;i++){const q=Math.random();if(q<0.0025*bz){e+=pr*2;m=2}else if(q<0.0125*bz){e+=Math.ceil(pr*1.5);if(m<1)m=1}else e+=pr}
        bagAdd(w,'fish:'+arg,-n);w.kk+=e;p.sold[arg]=s+n;xp(e);cnt('sell',n);if(m===2)p.ttl.jackpot=1;got=e+':'+m}}
    else if(act==='skill'){
      if(!SKILLS.some(s=>s.id===arg))return{ok:false,why:'bad key',w};
      const lv=levelOf(p.xp),sp=Object.values(p.pts).reduce((a,b)=>a+(b|0),0);
      if(sp>=lv-1){ok=false;why='no points'}else if((p.pts[arg]|0)>=SKILL_MAX){ok=false;why='skill max'}else p.pts[arg]=(p.pts[arg]|0)+1}
    else if(act==='title'){const own=titlesOwned(p);if(!arg)p.title='';else if(own.includes(arg))p.title=arg;else{ok=false;why='no title'}}
    else if(act==='plant'){xp(1)}
    else if(act==='harvest'){xp(3);cnt('harvest')}
    else if(act==='trade_snack'){const t=SNACK_TRADES.find(x=>x[0]===arg);if(!t)return{ok:false,why:'bad key',w};if((w.bag['crop:'+t[1]]|0)<t[2]){ok=false;why='empty'}else{bagAdd(w,'crop:'+t[1],-t[2]);bagAdd(w,t[0],1);xp(1)}}
    else return{ok:false,why:'bad act',w};
    return{ok,why,got,w};
  }
  window.GureumGame={FISH,PRICE,FXP,SELL_MAX,BAIT_COST,BAITS,TRADES,SNACK_TRADES,MAX_LV,need,levelOf,xpAt,SKILLS,SKILL_MAX,walkSpeed,workMul,
    LADDER,ONCE,ONCE_HOW,tierOf,titleText,titlesOwned,nickWhy,local};
})();
