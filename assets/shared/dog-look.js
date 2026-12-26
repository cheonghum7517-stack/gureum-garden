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
    pome:{dir:'assets/room3d/',tint:'warm',natDims:true,greet:20,v:'1225vmha',ballUV:{play:{u:0.277,v:0.836},carry:{u:0.137,v:0.422}},mouthUV:{eat:{u:0.23,v:0.94},drink:{u:0.23,v:0.93}}},   // 12-25 피클 영상 모션 전부
    pomerig:{dir:'assets/room3d/breeds/pomerig/',tint:'warm'},   // 시안: 그림 1장 움직이기(?rig=1, 미리보기에서만)                       // 크림 포메 인형(원본)
    /* 12-24 말티즈 = 새 그림(긴 생머리) + 모든 모션을 피클 영상에서 뽑음. natDims: 모션 캔버스가 그림마다 달라 그림 크기를 그대로 쓴다.
       v: 그림 캐시 갱신. mouthUV: 밥·물 먹을 때 입(코 끝) 위치(캔버스 비율) — 그릇 옆 테두리에 맞춘다 */
    maltese:{dir:'assets/room3d/breeds/maltese/',tint:'light',natDims:true,greet:20,v:'1224vmr2ha',ballUV:{play:{u:0.163,v:0.769},carry:{u:0.146,v:0.57}},mouthUV:{eat:{u:0.139,v:0.761},drink:{u:0.139,v:0.761}}},
    poodle:{dir:'assets/room3d/breeds/poodle/',tint:'warm',baseL:0.57,natDims:true,v:'1225vprha',ballUV:{play:{u:0.261,v:0.767},carry:{u:0.289,v:0.354}},mouthUV:{eat:{u:0.19,v:0.95},drink:{u:0.16,v:0.94}}},   // 12-25 피클 영상 모션 전부  // 살구색 토이푸들 인형(곱슬 털, baseL = 털 밝기 중앙값 실측)
    chihuahua:{dir:'assets/room3d/breeds/chihuahua/',tint:'warm',baseL:0.67,natDims:true,greet:20,v:'1225vc2rha',ballUV:{play:{u:0.336,v:0.811},carry:{u:0.193,v:0.52}},mouthUV:{eat:{u:0.22,v:0.93},drink:{u:0.22,v:0.86}}},   // 12-25 피클 영상 모션 전부  // 크림 치와와 인형(큰 귀, 가슴 흰 털은 채도가 낮아 거의 그대로)
    shihtzu:{dir:'assets/room3d/breeds/shihtzu/',tint:'warm',baseL:0.55,multi:true,sat:[0.26,0.40],natDims:true,v:'1225vsrha',ballUV:{play:{u:0.315,v:0.807},carry:{u:0.252,v:0.58}},mouthUV:{eat:{u:0.2,v:0.92},drink:{u:0.2,v:0.91}}},   // 12-25 피클 영상 모션 전부  // 흰+황갈 시츄 인형(황갈 얼룩만 털색이 바뀐다)
    jindo:{dir:'assets/room3d/breeds/jindo/',tint:'light',natDims:true,greet:20,v:'1225vjrha',ballUV:{play:{u:0.302,v:0.827},carry:{u:0.203,v:0.53}},mouthUV:{eat:{u:0.26,v:0.92},drink:{u:0.2,v:0.88}}},   // 12-25 피클 영상 모션 전부                 // 흰 진돗개 인형(선 귀, 말린 꼬리)
    yorkie:{dir:'assets/room3d/breeds/yorkie/',tint:'warm',baseL:0.58,multi:true,sat:[0.25,0.40],natDims:true,greet:20,v:'1225vyha',ballUV:{play:{u:0.335,v:0.846},carry:{u:0.166,v:0.667}},mouthUV:{eat:{u:0.21,v:0.93},drink:{u:0.21,v:0.92}}},   // 12-25 피클 영상 모션 전부      // 황갈+회청 요크셔 인형(황갈 털만 털색이 바뀐다)
    bichon:{dir:'assets/room3d/breeds/bichon/',tint:'light',natDims:true,greet:20,v:'1225vbrha',ballUV:{play:{u:0.291,v:0.817},carry:{u:0.366,v:0.485}},mouthUV:{eat:{u:0.21,v:0.9},drink:{u:0.15,v:0.83}}},   // 12-25 피클 영상 모션 전부               // 흰 비숑 인형(동그란 솜뭉치 머리, 곱슬 털)
    /* 12-24 코기 = 새 그림(사용자가 고른 펠트 코기) + 모든 모션 피클 영상. natDims·v·mouthUV는 말티즈와 같은 뜻 */
    corgi:{dir:'assets/room3d/breeds/corgi/',tint:'warm',baseL:0.64,multi:true,sat:[0.28,0.42],natDims:true,greet:20,v:'1224vcrha',ballUV:{play:{u:0.255,v:0.809},carry:{u:0.286,v:0.625}},mouthUV:{eat:{u:0.247,v:0.911},drink:{u:0.234,v:0.841}}},       // 황갈+흰 웰시코기 인형(큰 선 귀, 황갈 털만 털색이 바뀐다)
    golden:{dir:'assets/room3d/breeds/golden/',tint:'warm',baseL:0.64,natDims:true,greet:20,v:'1225vgrha',ballUV:{play:{u:0.285,v:0.83},carry:{u:0.274,v:0.561}},mouthUV:{eat:{u:0.19,v:0.9},drink:{u:0.19,v:0.86}}},   // 12-25 피클 영상 모션 전부     // 금빛 골든리트리버 인형(처진 귀)
    beagle:{dir:'assets/room3d/breeds/beagle/',tint:'warm',baseL:0.48,multi:true,sat:[0.28,0.42],natDims:true,greet:20,v:'1225vbgrha',ballUV:{play:{u:0.251,v:0.828},carry:{u:0.163,v:0.501}},mouthUV:{eat:{u:0.15,v:0.92},drink:{u:0.11,v:0.8}}},      // 검정·황갈·흰 비글 인형(황갈 털만 털색이 바뀐다)
    mix:{dir:'assets/room3d/breeds/mix/',tint:'warm',baseL:0.6,multi:true,sat:[0.3,0.45],natDims:true,greet:20,v:'1225vx2rha',ballUV:{play:{u:0.365,v:0.857},carry:{u:0.215,v:0.526}},mouthUV:{eat:{u:0.2,v:0.9},drink:{u:0.21,v:0.84}}},   // 12-25 흰+황갈 믹스 인형(선 귀, 말린 꼬리) — 황갈 얼룩만 털색이 바뀐다, 피클 영상 모션 전부
    pug:{dir:'assets/room3d/breeds/pug/',tint:'warm',baseL:0.68,natDims:true,greet:20,v:'1225vq4rha',ballUV:{play:{u:0.373,v:0.793},carry:{u:0.264,v:0.48}},mouthUV:{eat:{u:0.2,v:0.94},drink:{u:0.22,v:0.86}}}   // 12-25 폰 퍼그 인형(검은 얼굴) — 검은 부분은 그대로, 피클 영상 모션 전부
  };
  const BREEDS=[
    {id:'pome',label:'포메라니안',body:'pome'},{id:'maltese',label:'말티즈',body:'maltese'},
    {id:'bichon',label:'비숑',body:'bichon'},{id:'poodle',label:'푸들',body:'poodle'},
    {id:'shih',label:'시츄',body:'shihtzu'},{id:'jindo',label:'진돗개',body:'jindo'},{id:'yorkie',label:'요크셔테리어',body:'yorkie'},{id:'chihuahua',label:'치와와',body:'chihuahua'},{id:'corgi',label:'웰시코기',body:'corgi'},
    {id:'golden',label:'골든리트리버',body:'golden'},{id:'beagle',label:'비글',body:'beagle'},
    {id:'pug',label:'퍼그',body:'pug'},
    {id:'mix',label:'믹스·기타',body:'mix'}   // 12-25: 믹스 전용 몸(흰 바탕+황갈 얼룩, 피클 영상)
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
  /* 12-24 견종별 털색 칸 — 실제로 흔한 털색만(견종 표준·흔한 색 조사). 자유 색 고르기는 없다.
     orig = 털색을 안 입힌 인형 그대로의 이름과 대표색(사진 색을 가장 가까운 칸으로 맞출 때 쓴다).
     여러 색 견종(시츄·요크셔·코기·비글)은 황갈 부분만 바뀐다. */
  const W_=[250,246,238], BK_=[60,55,54];
  const COATS={
    pome:{orig:['크림',[235,210,176]],list:[['오렌지',[228,154,76]],['레드',[200,112,54]],['화이트',W_],['블랙',BK_]]},
    maltese:{orig:['화이트',[244,242,236]],list:[['아이보리',[246,236,212]]]},
    bichon:{orig:['화이트',[244,242,236]],list:[['크림',[244,230,200]]]},
    poodle:{orig:['애프리콧',[193,135,77]],list:[['크림',[238,216,174]],['레드',[178,94,52]],['브라운',[120,76,52]],['화이트',W_],['실버',[178,178,178]],['블랙',BK_]]},
    shih:{orig:['골드',[205,160,112]],list:[['레드골드',[192,112,56]],['브라운',[122,80,56]],['블랙',BK_]]},
    jindo:{orig:['백구',[244,242,236]],list:[['연황구',[232,200,146]],['황구',[214,160,96]],['재구',[176,171,166]]]},
    yorkie:{orig:['탠',[200,136,75]],list:[['골드탠',[216,164,96]],['진한 탠',[178,110,58]]]},
    chihuahua:{orig:['폰',[205,160,110]],list:[['크림',[240,220,182]],['레드',[192,112,62]],['초콜릿',[118,76,52]],['화이트',W_],['블랙',BK_]]},
    corgi:{orig:['레드',[214,154,88]],list:[['폰',[234,198,142]],['진한 레드',[176,96,48]]]},
    golden:{orig:['골든',[214,154,66]],list:[['크림',[240,222,180]],['라이트 골든',[230,192,124]],['다크 골든',[192,124,60]]]},
    beagle:{orig:['탠',[180,116,62]],list:[['폰',[214,166,112]],['레드',[182,102,54]]]},
    pug:{orig:['폰',[214,176,130]],list:[['애프리콧',[214,150,90]],['실버폰',[196,186,170]],['블랙',BK_]]},
    mix:{orig:['황갈',[196,144,89]],list:[['크림',[236,208,160]],['레드',[186,104,58]],['브라운',[130,86,56]],['그레이',[150,150,150]],['블랙',BK_]]}
  };
  function coatsOf(breed){ return COATS[breed]||COATS.mix; }
  /* 사진에서 뽑은 색 → 그 견종 칸 중 가장 가까운 색(원래 색이 가장 가까우면 null = 털색 안 입힘) */
  function snapCoat(breed,c){
    c=validCoat(c); if(!c) return null;
    const P=coatsOf(breed), d=(a)=>{const r=(a[0]+c[0])/2, dr=a[0]-c[0], dg=a[1]-c[1], db=a[2]-c[2];
      return (2+r/256)*dr*dr+4*dg*dg+(2+(255-r)/256)*db*db;};
    let best=null, bd=d(P.orig[1]);
    for(const e of P.list){ const v=d(e[1]); if(v<bd){bd=v;best=e[1].slice();} }
    return best;
  }
  function coatName(breed,c){
    const P=coatsOf(breed); if(!c) return P.orig[0];
    const e=P.list.find(x=>x[1].join()===validCoat(c).join()); return e?e[0]:null;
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
        if(p[i+3]===0||p[i+3]===254) continue;   // 254 = 사람 손(쓰담 컷) — 털색 안 입힘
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
    /* 여러 색 몸(multi)은 흰 털(채도 0.1~0.25)까지 물들지 않게 채도 문턱을 올린다(B.sat = [시작, 끝]) */
    const s0=B.sat?B.sat[0]:0.06, sw=B.sat?(B.sat[1]-B.sat[0]):0.12;
    for(let i=0;i<p.length;i+=4){
      if(p[i+3]===0||p[i+3]===254) continue;   // 254 = 사람 손(쓰담 컷) — 털색 안 입힘
      const r=p[i], gg=p[i+1], b=p[i+2];
      const mx=Math.max(r,gg,b), mn=Math.min(r,gg,b);
      const sat=(mx-mn)/(mx+0.001);
      const L=(0.299*r+0.587*gg+0.114*b)/255;
      let w1=(sat-s0)/sw; w1=w1<0?0:(w1>1?1:w1);
      if(!B.multi&&p[i+3]<250) w1=1;   // 12-25: 윤곽선 반투명 픽셀은 채도가 빠져 흰 테두리로 남았다(검정 털에서 하얀 외곽선) → 한 색 몸은 윤곽도 입힌다
      /* 12-25: 그늘진 털(L 0.18~0.33)이 원래 색으로 남아 검정·실버로 바꾸면 붉은 얼룩이 보였다 → 어두운 털까지 입힌다(밝기 비례라 눈·코는 그대로 어둡다) */
      let w2=(L-0.06)/0.12;   w2=w2<0?0:(w2>1?1:w2);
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
    pome:{n:20,v:'1224v1a'}, jindo:{n:21,v:'1224v1a'}, chihuahua:{n:20,v:'1224v1a'}, shihtzu:{n:23,v:'1224v1a'},
    yorkie:{n:24,v:'1224v1a'}, golden:{n:24,v:'1224v1a'}, beagle:{n:24,v:'1224v1a'}, mix:{n:17,v:'1225vx2a'}, pug:{n:19,v:'1225vq4a'},
    maltese:{n:21,v:'1224vma',dims:[300,290,0]}, corgi:{n:24,v:'1224vca'}, bichon:{n:22,v:'1225vba'}, poodle:{n:19,v:'1225vpa',dims:[300,300,0]}
  };
  function walkSpec(body){ const j=WALKV[body]; return j?{n:j.n,dt:j.dt||1/24,v:j.v,dims:j.dims||[300,272,0]}:null; }
  window.GureumDog={DOG_KEY,BODIES,BREEDS,bodyOf,validCoat,readLook,recolorCanvas,COAT_BASE_L,COAT_LIGHT_L,WALKV,walkSpec,COATS,coatsOf,snapCoat,coatName};
})();
