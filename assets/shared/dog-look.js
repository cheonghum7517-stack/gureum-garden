/* 우리 아이 강아지 모습(견종 몸 + 털색) — 방(room3d)과 마을(index)이 같이 쓴다.
   털색: 인형 원본의 털(밝고 채도 있는 부분)만 사진에서 뽑은 색으로 바꾼다.
   눈·코·그림자처럼 어둡거나 채도가 없는 부분은 그대로 둔다. 브라우저에서 처리(서버·비용 없음).
   견종 몸: 그림 폴더가 있는 몸(BODIES)만 쓴다. 아직 그림이 없는 견종은 가장 가까운 몸(BREEDS[].body)에
   털색만 입힌다. 새 견종 그림이 생기면 BODIES에 폴더를 넣고 BREEDS[].body를 바꾸면 된다.
   폴더 안 파일 이름은 포메와 같다(pome_walk_f1~8, mot_*).
   multi: 두 가지 이상 색인 몸 — 털색을 입히면 황갈 부분만 바뀌어 원래 무늬가 어색해지므로,
   견종을 고를 때 '원래 색'(털색 없음)으로 돌린다. */
(function(){
  const DOG_KEY='gureum_room3d_dog_v1';
  const BODIES={
    pome:{dir:'assets/room3d/',tint:'warm'},
    pomerig:{dir:'assets/room3d/breeds/pomerig/',tint:'warm'},   // 시안: 그림 1장 움직이기(?rig=1, 미리보기에서만)                       // 크림 포메 인형(원본)
    maltese:{dir:'assets/room3d/breeds/maltese/',tint:'light'},     // 흰 말티즈 인형(귀 처진 몸)
    poodle:{dir:'assets/room3d/breeds/poodle/',tint:'warm',baseL:0.57},  // 살구색 토이푸들 인형(곱슬 털, baseL = 털 밝기 중앙값 실측)
    chihuahua:{dir:'assets/room3d/breeds/chihuahua/',tint:'warm',baseL:0.67},  // 크림 치와와 인형(큰 귀, 가슴 흰 털은 채도가 낮아 거의 그대로)
    shihtzu:{dir:'assets/room3d/breeds/shihtzu/',tint:'warm',baseL:0.735,multi:true},  // 흰+황갈 시츄 인형(황갈 얼룩만 털색이 바뀐다)
    jindo:{dir:'assets/room3d/breeds/jindo/',tint:'light'},                 // 흰 진돗개 인형(선 귀, 말린 꼬리)
    yorkie:{dir:'assets/room3d/breeds/yorkie/',tint:'warm',baseL:0.58,multi:true},      // 황갈+회청 요크셔 인형(황갈 털만 털색이 바뀐다)
    bichon:{dir:'assets/room3d/breeds/bichon/',tint:'light'},               // 흰 비숑 인형(동그란 솜뭉치 머리, 곱슬 털)
    corgi:{dir:'assets/room3d/breeds/corgi/',tint:'warm',baseL:0.63,multi:true},       // 황갈+흰 웰시코기 인형(큰 선 귀, 황갈 털만 털색이 바뀐다)
    golden:{dir:'assets/room3d/breeds/golden/',tint:'warm',baseL:0.64},     // 금빛 골든리트리버 인형(처진 귀)
    beagle:{dir:'assets/room3d/breeds/beagle/',tint:'warm',baseL:0.58,multi:true}      // 검정·황갈·흰 비글 인형(황갈 털만 털색이 바뀐다)
  };
  const BREEDS=[
    {id:'pome',label:'포메라니안',body:'pome'},{id:'maltese',label:'말티즈',body:'maltese'},
    {id:'bichon',label:'비숑',body:'bichon'},{id:'poodle',label:'푸들',body:'poodle'},
    {id:'shih',label:'시츄',body:'shihtzu'},{id:'jindo',label:'진돗개',body:'jindo'},{id:'yorkie',label:'요크셔테리어',body:'yorkie'},{id:'chihuahua',label:'치와와',body:'chihuahua'},{id:'corgi',label:'웰시코기',body:'corgi'},
    {id:'golden',label:'골든리트리버',body:'golden'},{id:'beagle',label:'비글',body:'beagle'},
    {id:'mix',label:'믹스·기타',body:'chihuahua'}   // 12-23: 믹스 전용 그림(흰 바탕+얼룩)이 오기 전까지 가장 가까운 치와와 몸(선 귀·날씬)
  ];
  /* 시안(12-23): 포메 그림 1장을 조각내 코드로 움직인 몸. 미리보기 주소에 ?rig=1 을 붙일 때만, 라이브 주소에선 꺼짐 */
  const RIG=(()=>{try{return /[?&]rig=1/.test(location.search)&&location.hostname!=='gureum-garden.pages.dev'}catch(e){return false}})();
  function bodyOf(breed){
    const b=BREEDS.find(x=>x.id===breed);
    const body=(b&&BODIES[b.body])?b.body:'pome';
    return (RIG&&body==='pome')?'pomerig':body;
  }
  const COAT_BASE=[235,210,176];                         // 포메 인형 원본 털 중앙값(실측)
  const COAT_BASE_L=(0.299*COAT_BASE[0]+0.587*COAT_BASE[1]+0.114*COAT_BASE[2])/255;
  const COAT_LIGHT_L=0.88;                                // 흰 말티즈 인형 털 밝기 중앙값(실측)
  function validCoat(c){
    return (Array.isArray(c)&&c.length===3&&c.every(v=>Number.isFinite(v)&&v>=0&&v<=255))?c.map(v=>Math.round(v)):null;
  }
  /* 이 기기에 저장된 우리 아이 모습 */
  function readLook(){
    try{
      const o=JSON.parse(localStorage.getItem(DOG_KEY)||'null');
      if(o&&typeof o==='object'){
        const b=BREEDS.some(x=>x.id===o.breed)?o.breed:'pome';
        return {breed:b,coat:validCoat(o.coat)};
      }
    }catch(e){}
    return {breed:'pome',coat:null};
  }
  /* 그림 한 장에 털색을 입힌 캔버스(털색이 없으면 그대로 옮긴 캔버스) */
  function recolorCanvas(img,coat,body){
    const w=img.naturalWidth||img.width, h=img.naturalHeight||img.height;
    const c=document.createElement('canvas'); c.width=w; c.height=h;
    const g=c.getContext('2d',{willReadFrequently:true});
    g.drawImage(img,0,0);
    if(!coat) return c;
    const d=g.getImageData(0,0,w,h), p=d.data;
    const tr=coat[0], tg=coat[1], tb=coat[2];
    const B=BODIES[body]||BODIES.pome;
    if(B.tint==='light'){
      /* 흰 몸: 채도가 거의 없는 밝은 털만 바꾼다. 눈·코(어둡다)·혀·발바닥(분홍·갈색, 채도 있다)은 그대로 */
      for(let i=0;i<p.length;i+=4){
        if(p[i+3]===0) continue;
        const r=p[i], gg=p[i+1], b=p[i+2];
        const mx=Math.max(r,gg,b), mn=Math.min(r,gg,b);
        const sat=(mx-mn)/(mx+0.001);
        const L=(0.299*r+0.587*gg+0.114*b)/255;
        let w1=(L-0.42)/0.18;   w1=w1<0?0:(w1>1?1:w1);
        let w2=(0.30-sat)/0.12; w2=w2<0?0:(w2>1?1:w2);
        const wt=w1*w2; if(wt<=0) continue;
        const k=Math.min(1.12,L/COAT_LIGHT_L);
        const nr=Math.min(255,tr*k), ng=Math.min(255,tg*k), nb=Math.min(255,tb*k);
        p[i]=r+(nr-r)*wt; p[i+1]=gg+(ng-gg)*wt; p[i+2]=b+(nb-b)*wt;
      }
      g.putImageData(d,0,0);
      return c;
    }
    for(let i=0;i<p.length;i+=4){
      if(p[i+3]===0) continue;
      const r=p[i], gg=p[i+1], b=p[i+2];
      const mx=Math.max(r,gg,b), mn=Math.min(r,gg,b);
      const sat=(mx-mn)/(mx+0.001);
      const L=(0.299*r+0.587*gg+0.114*b)/255;
      let w1=(sat-0.06)/0.12; w1=w1<0?0:(w1>1?1:w1);
      let w2=(L-0.18)/0.15;   w2=w2<0?0:(w2>1?1:w2);
      const wt=w1*w2; if(wt<=0) continue;
      const k=L/(B.baseL||COAT_BASE_L);
      const nr=Math.min(255,tr*k), ng=Math.min(255,tg*k), nb=Math.min(255,tb*k);
      p[i]=r+(nr-r)*wt; p[i+1]=gg+(ng-gg)*wt; p[i+2]=b+(nb-b)*wt;
    }
    g.putImageData(d,0,0);
    return c;
  }
  /* 12-24 걷기 = 뮤즈 영상에서 뽑은 한 바퀴 전부(walkv_f1..n, 영상 그대로 1/24초 간격). 방·마을이 같이 쓴다.
     여기 없는 몸은 예전 8컷 그림(pome_walk_f1~8). dims = 캔버스 [폭,높이,아래 여백](기본 300×272, 픽셀 배율은 예전과 같음) */
  const WALKV={
    pome:{n:20,v:'1224v1'}, jindo:{n:21,v:'1224v1'}, chihuahua:{n:20,v:'1224v1'}, shihtzu:{n:23,v:'1224v1'},
    yorkie:{n:24,v:'1224v1'}, golden:{n:24,v:'1224v1'}, beagle:{n:24,v:'1224v1'}
  };
  function walkSpec(body){ const j=WALKV[body]; return j?{n:j.n,dt:j.dt||1/24,v:j.v,dims:j.dims||[300,272,0]}:null; }
  window.GureumDog={DOG_KEY,BODIES,BREEDS,bodyOf,validCoat,readLook,recolorCanvas,COAT_BASE_L,COAT_LIGHT_L,WALKV,walkSpec};
})();
