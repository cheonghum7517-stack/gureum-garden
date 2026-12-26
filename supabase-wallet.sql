-- 구름별 정원 · 발도장(활동 화폐) 계정 저장
-- 추가만 한다: 기존 테이블(memorials/posts/comments/gifts/post_likes/rooms/village_houses)과 그 데이터는 건드리지 않는다.
-- 실행: Supabase 대시보드 > SQL Editor에 이 파일 전체를 붙여 한 번 실행(여러 번 실행해도 같다).
-- 되돌리기: drop function if exists public.paw_wallet(text,text,int); drop table if exists public.paw_wallets;
--
-- 규칙(12-21):
--   · 본인 행만 읽는다(RLS). 표에 직접 쓰기(insert/update/delete)는 아무에게도 안 열고, 아래 paw_wallet() 함수로만 바뀐다.
--   · 발도장이 늘고 주는 양은 서버가 정한다. 화면이 보내는 건 '무엇을 했는지'(act)뿐이고 숫자는 보내지 않는다.
--   · 게스트(이 기기) 발도장은 계정마다 처음 한 번만 옮긴다(act='import'). 손으로 고친 값을 막으려고 상한을 둔다.
--   · 가격·보상을 바꾸면 room3d.html(SNACKS·KK_*·MEM_ITEM_PRICE)·index.html(CROPS)과 여기를 같이 고친다.
--   · 유료 화폐(솜사탕)는 여기서 다루지 않는다.

create table if not exists public.paw_wallets (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  kk          integer not null default 0 check (kk >= 0),          -- 발도장
  bag         jsonb   not null default '{}'::jsonb,                -- 가방: {"jerky":1,"mem:candle":2,"crop:carrot":2}
  once        jsonb   not null default '{}'::jsonb,                -- 한 번만 받는 보상·공짜: {"memorial":1,"tribute:3":1,"memfree:0":1}
  day         text    not null default '',                         -- 하루 첫 방문을 받은 한국 날짜(YYYY-MM-DD)
  care        integer not null default 0,                          -- 그날 돌보기로 받은 발도장(하루 10까지)
  free_day    text    not null default '',                         -- 그날 값 없이 가방에 넣은 수(수확·소품 되돌리기·간식 취소)
  free_n      integer not null default 0,
  imported_at timestamptz,                                         -- 게스트 발도장을 옮긴 때(한 번만)
  updated_at  timestamptz not null default now(),
  created_at  timestamptz not null default now(),
  constraint paw_wallets_bag_chk  check (jsonb_typeof(bag) = 'object'  and pg_column_size(bag)  <= 20000),
  constraint paw_wallets_once_chk check (jsonb_typeof(once) = 'object' and pg_column_size(once) <= 20000)
);

-- 12-23: 레벨·스킬포인트·횟수·칭호·별명·낚시 기록. {"xp":0,"pts":{"walk":0,...},"cnt":{"fish":0,...},"ttl":{"legend":1},"title":"","nick":"",...}
alter table public.paw_wallets add column if not exists prof jsonb not null default '{}'::jsonb;
do $$ begin
  alter table public.paw_wallets add constraint paw_wallets_prof_chk check (jsonb_typeof(prof) = 'object' and pg_column_size(prof) <= 8000);
exception when duplicate_object then null; end $$;

-- 레벨: 다음 레벨까지 round(10 × 레벨^1.4), 최대 101 (index.html GAME.level 과 같게)
create or replace function public.paw_level(xp bigint) returns int language plpgsql immutable as $$
declare l int := 1; need bigint := 0;
begin
  while l < 101 loop
    need := need + round(10 * power(l, 1.4));
    exit when xp < need;
    l := l + 1;
  end loop;
  return l;
end; $$;

-- 방 장식 가격표(12-23): 장식을 새로 넣을 땐 여기에 한 줄 insert 하고 room3d.html FURNI 에 같은 id·가격을 넣는다
create table if not exists public.paw_items (id text primary key, kind text not null, price int not null check (price >= 0));
alter table public.paw_items enable row level security;
revoke all on public.paw_items from anon, authenticated;
grant select on public.paw_items to anon, authenticated;
drop policy if exists "paw_items_read" on public.paw_items;
create policy "paw_items_read" on public.paw_items for select to anon, authenticated using (true);
insert into public.paw_items(id, kind, price) values
  ('bed','deco',30),('ball','deco',10),('rug','deco',450),('bone','deco',150),('lamp','deco',500),('plant','deco',400),
  ('standlamp','deco',550),('frame','deco',400),('cloudcushion','deco',500),('heartcushion','deco',450),
  ('toybasket','deco',500),('starlights','deco',550),('vase','deco',400),
  ('succulent','deco',100),('knitcushion','deco',130)                 -- 12-26 첫 장식(첫날~이틀 안에 하나)
on conflict (id) do update set price = excluded.price, kind = excluded.kind;

alter table public.paw_wallets enable row level security;
drop policy if exists "paw_wallets_select_own" on public.paw_wallets;
create policy "paw_wallets_select_own" on public.paw_wallets for select to authenticated using (auth.uid() = user_id);

revoke all on public.paw_wallets from anon, authenticated;
grant select on public.paw_wallets to authenticated;

-- 화면이 부르는 함수 하나. 돌려주는 값: {"ok":true|false,"why":"…","w":{kk,bag,once,day,care,imported}}
--   act        arg              n   하는 일
--   get        -                -   지갑 읽기(없으면 0으로 만든다)
--   daily      -                -   하루 첫 방문 +10 (한국 날짜 기준 하루 한 번, 돌보기 수 초기화)
--   care       -                -   돌보기 +2 (하루 10까지)
--   once       memorial         -   추모함 완성 +50 (처음 한 번)
--   once       tribute:<1~16>   -   다른 집 추모하기 +5 (집마다 처음 한 번, 내 집은 안 됨)
--   once       adopt            -   첫 분양 선물 +40 (계정마다 한 번, 집이 있어야)
--   lvgift     <5의 배수 레벨>  -   레벨 선물(레벨마다 한 번): 5 꼬마 다육이 · 10 뜨개 방석(있으면 발도장 100·130) · 15·25… 육포2·치즈볼2 · 20·30… 케이크1+50
--   diary      -                -   일기 쓰기 +5 (한국 날짜 기준 하루 한 번, 받은 날은 prof.diary_day)   (12-25)
--   memfree    <단 0~2>         -   추모함 단마다 첫 소품 공짜(한 번)
--   buy_deco   <장식 id>        -   방 장식 사기(하나씩만): 발도장 빼고 가방에 deco:<id>=1. 방에 놓고 빼는 건 이 기기에서만
--   buy_snack  <간식 id>        -   간식 사기: 발도장 빼고 가방에 1
--   buy_seed   <작물 id>        -   씨앗 사기(바로 심음): 발도장만 뺌
--   buy_mem    <소품 id>        -   추모함 소품 사기(바로 놓음): 발도장 15
--   use        <가방 칸>        -   가방에서 하나 쓰기(간식 주기·소품 놓기)
--   give       <가방 칸>        n   값 없이 가방에 넣기(수확 n≤2, 소품 되돌리기·간식 취소 n=1) · 하루 20개까지
--   import     <게스트 지갑 JSON> -  게스트 발도장 옮기기(계정마다 한 번, 발도장 300·칸마다 20까지)
--   buy_bait   -                -   지렁이 사기: 발도장 1, 가방에 bait:basic +1                                (12-23 낚시 개편)
--   dig        -                -   연못가 땅파기: 10초×(1-땅파기 포인트×2.5%)마다 한 번. 하나가 나온다(12-26): 지렁이 68% · 펠트 단추 15% ·
--                                  도토리 10% · 씨앗 봉투 5%(seed:<작물>) · 반짝 조개껍질 1.5% · 유리병 편지 0.4% · 구름 조각 0.1%.
--                                  답 got=worm|<id>|seed:<작물>, 처음 찾은 것이면 뒤에 ':new'
--   plant_seed <작물>           -   씨앗 봉투로 공짜 심기(가방 seed:<작물> -1), 경험치 2
--   sell_find  <id>             n   땅속에서 찾은 것 팔기: 단추 3 · 도토리 1 · 조개 15 · 편지 40 · 구름 100, 종류마다 하루 20개
--   trade_acorn -               -   도토리 5개 → 치즈볼 1개
--   bond_sync  <친밀도 수>       -   이 기기 친밀도를 계정으로 한 번(서버 값보다 클 때만, 1000까지). 간식 use 하면 친밀도 +, 취소 give 하면 -  (12-26 아이 효과)
--   water      -                -   물 주기: 경험치 2, 아이 효과 '킁킁 찾기'로 씨앗 봉투면 got=seed:<작물>
--   trade_bait <작물>           -   미끼 바꾸기: 당근 1→당근 미끼 2, 고구마 1→고구마 떡밥 2, 단호박 1→단호박 경단(good) 1, 블루베리 1→블루베리 경단 1
--   fish       <미끼>[:miss]    -   던지기 한 번(하루 제한 없음): 미끼 1개 씀. :miss(못 당김)가 아니면 놓칠 확률을 굴리고,
--                                  안 놓치면 서버가 물고기를 정해 가방에 fish:<id> +1. 답에 got=<id> 또는 why='escaped'
--   sell_fish  <물고기 id>      n   팔기: 흔함 2 · 귀함 6 · 희귀 15 · 전설 40, 종류마다 하루 20마리까지. 사업가 포인트만큼 1.5배·2배 가챠
--   water      -                -   물 주기 경험치(8초에 한 번)
--   skill      walk|fish|dig|farm|biz - 스킬포인트 1 찍기(레벨-1 개까지, 스킬마다 20까지)
--   nick       <별명>           -   별명 정하기: 한글·영문·숫자 2~10자, 금칙어 안 됨, 하루 한 번
--   title      <칭호 id>        -   달 칭호 고르기(얻은 것만). 빈 값이면 떼기
--   trade_snack <간식 id>       -   마을 상점 수확물→간식 바꾸기(12-24): 당근 2→수박 조각 · 고구마 2→고구마 말랭이 · 단호박 2→치즈볼 ·
--                                  블루베리 1→딸기 · 블루베리 2→닭가슴살 육포 (game-rules.js SNACK_TRADES와 같게). 경험치 1
create or replace function public.paw_wallet(act text, arg text default null, n int default 1)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  uid   uuid := auth.uid();
  w     public.paw_wallets%rowtype;
  today text := to_char(now() at time zone 'Asia/Seoul', 'YYYY-MM-DD');
  ok    boolean := true;
  why   text := '';
  price int;
  key   text;
  cnt   int;
  g     jsonb;
  k     text;
  v     jsonb;
  house int;
  mine  boolean;
  -- 가격·보상(화면 코드와 같게)
  c_daily    constant int := 10;
  c_care     constant int := 2;
  c_care_max constant int := 10;
  c_memorial constant int := 50;
  c_tribute  constant int := 5;
  c_mem_item constant int := 15;
  c_free_max constant int := 20;
  c_imp_kk   constant int := 300;
  c_imp_xp   constant bigint := 2551;                                -- 12-26: 게스트 경험치는 15레벨(2,551)까지만 옮김(기기 저장값은 고칠 수 있어서)
  c_imp_item constant int := 20;
  c_adopt    constant int := 40;     -- 첫 분양 선물(12-21 경제표)
  c_diary    constant int := 5;      -- 일기 보상(12-25: 하루 한 번, 간식 하나 값)
  decos  constant jsonb := '{"bed":30,"rug":450,"ball":10,"bone":150,"lamp":500,"plant":400,"standlamp":550,"frame":400,"cloudcushion":500,"heartcushion":450,"toybasket":500,"starlights":550,"vase":400}';   -- paw_items 표가 없을 때만 쓰는 예비값(12-23 10배)
  snacks constant jsonb := '{"sweetpotato":5,"jerky":8,"cheese":6,"strawberry":4,"watermelon":4,"cake":30}';
  seeds  constant jsonb := '{"carrot":2,"sweetpotato":3,"pumpkin":4,"blueberry":5}';
  -- 낚시(12-23, index.html FISH_LIST·FISH_PRICE와 같게). 값 = 등급(0 흔함·1 귀함·2 희귀·3 전설)
  fishes constant jsonb := '{"songsari":0,"pirami":0,"beodeulchi":0,"bungeo":0,"ingeo":0,"mikkuraji":0,"megi":0,"gajae":0,"ureongi":0,"daseulgi":0,"ssogari":1,"baemjangeo":1,"mujigaesongeo":1,"euneo":1,"geobugi":1,"gaeguri":1,"geumbungeo":2,"bidaningeo":2,"cheolgapsangeo":2,"gureum":3}';
  fprice constant jsonb := '[3,6,15,40]';
  fprice2 constant jsonb := '[2,6,15,40]';                            -- 12-23 개편 판매가
  c_bait     constant int := 1;
  c_sell_max constant int := 20;                                      -- 종류마다 하루 판매 상한
  baits  constant jsonb := '{"basic":{"esc":0.30,"unc":1,"rare":1},"carrot":{"esc":0.15,"unc":1,"rare":1},"sweetpotato":{"esc":0.30,"unc":2,"rare":1},"good":{"esc":0.30,"unc":1,"rare":3},"blueberry":{"esc":0.20,"unc":1,"rare":5}}';
  trades constant jsonb := '{"carrot":["carrot",2],"sweetpotato":["sweetpotato",2],"pumpkin":["good",1],"blueberry":["blueberry",1]}';
  strades constant jsonb := '{"watermelon":["carrot",2],"sweetpotato":["sweetpotato",2],"cheese":["pumpkin",2],"strawberry":["blueberry",1],"jerky":["blueberry",2]}';   -- 12-24 수확물→간식
  -- 경험치(12-26 사용자: "오래걸리고 어렵거나 확률이 낮은걸 성공했을땐 경험치를 더 줘야 해", game-rules.js 와 같게)
  --   잡기 3·10·40·200, 새 종류 처음 +10 · 팔기 = 한 개 값의 절반 올림 · 수확 = 기른 날 × 10 · 심기 2·물 2
  fxp    constant jsonb := '[3,10,40,200]';
  c_first_xp constant int := 10;
  crop_days constant jsonb := '{"carrot":1,"sweetpotato":2,"pumpkin":3,"blueberry":4}';
  -- 땅파기 보물(12-26). [id, 확률, 판매가, 찾을 때 더 주는 경험치] · worm=지렁이 미끼 · seed=씨앗 봉투(작물 하나)
  finds  constant jsonb := '[["worm",0.68,0,0],["button",0.15,3,0],["acorn",0.10,1,0],["seed",0.05,0,0],["shell",0.015,15,15],["letter",0.004,40,40],["cloud",0.001,100,150]]';
  fprices constant jsonb := '{"button":3,"acorn":1,"shell":15,"letter":40,"cloud":100}';
  c_acorn constant int := 5;                                          -- 도토리 5개 → 치즈볼 1개
  gx    int;
  -- 아이 효과(12-26, game-rules.js 와 같게): 친밀도 prof.bond 10단계 → [같이 파기 %, 먼저 짖기 %p, 킁킁 찾기 %]
  bond_snack constant jsonb := '{"sweetpotato":6,"jerky":10,"cheese":8,"strawberry":5,"watermelon":5,"cake":25}';
  bond_lv   constant int[] := array[15,40,80,140,220,320,450,600,800,1000];
  pup_fx    constant jsonb := '[[0,0,0],[2,0,0],[2,1,0],[3,1,3],[4,2,3],[5,2,5],[6,3,5],[7,3,7],[8,4,7],[9,4,9],[10,5,10]]';
  c_bond_imp constant int := 1000;                                    -- 이 기기 친밀도를 계정으로 한 번 옮길 때 상한
  blv   int := 0;
  fx    jsonb;
  dg    text;
  bad_words constant text[] := array['시발','씨발','ㅅㅂ','병신','ㅂㅅ','좆','존나','개새','새끼','fuck','shit','bitch','운영자','관리자','admin'];
  pf    jsonb;
  pts   jsonb;
  cn    jsonb;
  lv    int;
  sp    int;
  nowt  float8 := extract(epoch from clock_timestamp());
  gap   float8;
  bt    jsonb;
  earned int;
  pr    int;
  r2    float8;
  j     int;
  i     int;
  rk    int;
  roll  float8;
  mult  int;
  pool  text[];
  got   text;
begin
  if uid is null then raise exception 'login required' using errcode = '28000'; end if;
  insert into public.paw_wallets(user_id) values (uid) on conflict (user_id) do nothing;
  select * into w from public.paw_wallets where user_id = uid for update;
  pf  := coalesce(w.prof, '{}'::jsonb);
  pf  := pf || jsonb_build_object('ttl', coalesce(pf -> 'ttl', '{}'::jsonb));
  pts := coalesce(pf -> 'pts', '{}'::jsonb);
  cn  := coalesce(pf -> 'cnt', '{}'::jsonb);
  select count(*) into blv from unnest(bond_lv) t(x) where coalesce((pf ->> 'bond')::int, 0) >= t.x;   -- 친밀도 단계
  fx  := pup_fx -> blv;

  -- 가방 칸 이름: 간식 id · mem:<소품> · crop:<작물> (영문 소문자·숫자·_ 만)
  key := coalesce(arg, '');
  if act in ('use','give') and not (key ~ '^(mem:|crop:)?[a-z0-9_]{1,24}$') then
    return jsonb_build_object('ok', false, 'why', 'bad key');
  end if;

  if act = 'get' then
    null;

  elsif act = 'daily' then                                           -- 12-26: 방 돌보기 경험치(하루 첫 방문 2 · 돌보기 1(발도장 받을 때만) · 일기 3) — game-rules ROOM_XP와 같게
    if w.day = today then ok := false; why := 'done today';
    else w.day := today; w.care := 0; w.kk := w.kk + c_daily; pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 2)); end if;

  elsif act = 'care' then
    if w.day <> today then w.day := today; w.care := 0; w.kk := w.kk + c_daily; pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 2)); end if;   -- 하루 첫 방문이 먼저
    if w.care >= c_care_max then ok := false; why := 'care max';
    else w.care := w.care + c_care; w.kk := w.kk + c_care; pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 1)); end if;

  elsif act = 'once' then
    if key = 'memorial' then price := c_memorial;
    elsif key = 'adopt' then                                           -- 첫 분양 선물: 집이 있어야(계정마다 한 번)
      price := c_adopt;
      if to_regclass('public.village_houses') is not null then
        execute 'select exists(select 1 from public.village_houses where user_id = $1)' into mine using uid;
        if not mine then return jsonb_build_object('ok', false, 'why', 'no house'); end if;
      end if;
    elsif key ~ '^tribute:([1-9]|1[0-6])$' then
      price := c_tribute; house := substr(key, 9)::int;
      if to_regclass('public.village_houses') is not null then          -- 내 집은 추모 보상 없음
        execute 'select exists(select 1 from public.village_houses where house_no = $1 and user_id = $2)' into mine using house, uid;
        if mine then return jsonb_build_object('ok', false, 'why', 'own house'); end if;
      end if;
    else return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    if w.once ? key then ok := false; why := 'already';
    else
      w.once := w.once || jsonb_build_object(key, 1); w.kk := w.kk + price;
      if key = 'memorial' then pf := jsonb_set(pf, '{ttl,reunion}', '1', true); end if;     -- 칭호: 다시 만난 날
      if key = 'adopt' then pf := jsonb_set(pf, '{ttl,neighbor}', '1', true); end if;       -- 칭호: 새내기 이웃
      if key like 'tribute:%' then
        cn := jsonb_set(cn, '{tribute}', to_jsonb(coalesce((cn ->> 'tribute')::int, 0) + 1));
        if (cn ->> 'tribute')::int >= 10 then pf := jsonb_set(pf, '{ttl,warm}', '1', true); end if;   -- 칭호: 따뜻한 이웃
      end if;
    end if;

  elsif act = 'lvgift' then                                          -- 12-26: 레벨 선물(5레벨마다, 레벨마다 한 번). 표는 game-rules.js lvGift와 같게
    begin house := key::int; exception when others then house := 0; end;   -- house: 선물 레벨(변수 재사용)
    if house < 5 or house % 5 <> 0 or house > 101 then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    if public.paw_level(coalesce((pf ->> 'xp')::bigint, 0)) < house then ok := false; why := 'low level';
    elsif w.once ? ('lvgift:' || house) then ok := false; why := 'already';
    else
      w.once := w.once || jsonb_build_object('lvgift:' || house, 1);
      if house = 5 or house = 10 then
        k := case when house = 5 then 'deco:succulent' else 'deco:knitcushion' end;
        if coalesce((w.bag ->> k)::int, 0) > 0 then w.kk := w.kk + case when house = 5 then 100 else 130 end;
        else w.bag := w.bag || jsonb_build_object(k, 1); end if;
      elsif house % 10 = 5 then
        w.bag := w.bag || jsonb_build_object('jerky', coalesce((w.bag ->> 'jerky')::int, 0) + 2, 'cheese', coalesce((w.bag ->> 'cheese')::int, 0) + 2);
      else
        w.bag := w.bag || jsonb_build_object('cake', coalesce((w.bag ->> 'cake')::int, 0) + 1); w.kk := w.kk + 50;
      end if;
    end if;

  elsif act = 'diary' then                                           -- 일기 쓰기: 하루 한 번
    if coalesce(pf ->> 'diary_day', '') = today then ok := false; why := 'done today';
    else pf := pf || jsonb_build_object('diary_day', today); w.kk := w.kk + c_diary; pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 3)); end if;

  elsif act = 'memfree' then
    if key !~ '^[0-2]$' then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    if w.once ? ('memfree:' || key) then ok := false; why := 'already';
    else w.once := w.once || jsonb_build_object('memfree:' || key, 1); end if;

  elsif act in ('buy_snack','buy_seed','buy_mem') then
    if act = 'buy_snack' then price := (snacks ->> key)::int;
    elsif act = 'buy_seed' then price := (seeds ->> key)::int;
    elsif key ~ '^[a-z0-9_]{1,24}$' then price := c_mem_item; end if;
    if price is null then return jsonb_build_object('ok', false, 'why', 'no such item'); end if;
    if w.kk < price then ok := false; why := 'not enough';
    else
      w.kk := w.kk - price;
      if act = 'buy_seed' then pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 2)); end if;   -- 심기 경험치 2
      if act = 'buy_snack' then
        w.bag := w.bag || jsonb_build_object(key, coalesce((w.bag ->> key)::int, 0) + 1);
      end if;
    end if;

  elsif act = 'buy_deco' then                                          -- 방 장식 사기: 하나씩만, 가방에 deco:<id>=1(가진 기록)
    select pi.price into price from public.paw_items pi where pi.id = key and pi.kind = 'deco';
    if price is null then price := (decos ->> key)::int; end if;
    if price is null then return jsonb_build_object('ok', false, 'why', 'no such item'); end if;
    if coalesce((w.bag ->> ('deco:' || key))::int, 0) >= 1 then ok := false; why := 'already';
    elsif w.kk < price then ok := false; why := 'not enough';
    else w.kk := w.kk - price; w.bag := w.bag || jsonb_build_object('deco:' || key, 1); end if;

  elsif act = 'use' then
    cnt := coalesce((w.bag ->> key)::int, 0);
    if cnt < 1 then ok := false; why := 'empty';
    elsif cnt = 1 then w.bag := w.bag - key;
    else w.bag := w.bag || jsonb_build_object(key, cnt - 1); end if;
    if ok and bond_snack ? key then                                    -- 간식 주기: 친밀도(취소하면 give 에서 도로 뺌)
      pf := pf || jsonb_build_object('bond', coalesce((pf ->> 'bond')::int, 0) + (bond_snack ->> key)::int);
    end if;

  elsif act = 'bond_sync' then                                         -- 이 기기 친밀도를 계정으로 한 번: 서버 값보다 클 때만 올림(낮추지 않음), 1000까지
    if w.once ? 'bondimp' then ok := false; why := 'already';
    elsif key !~ '^[0-9]{1,7}$' then return jsonb_build_object('ok', false, 'why', 'bad key');
    else
      w.once := w.once || '{"bondimp":1}'::jsonb;
      pf := pf || jsonb_build_object('bond', greatest(coalesce((pf ->> 'bond')::int, 0), least(key::int, c_bond_imp)));
    end if;

  elsif act = 'give' then
    if n is null or n < 1 or n > (case when key like 'crop:%' then 2 else 1 end)
       or not (key like 'mem:%' or key like 'crop:%' or snacks ? key) then
      return jsonb_build_object('ok', false, 'why', 'bad give');
    end if;
    if w.free_day <> today then w.free_day := today; w.free_n := 0; end if;
    if w.free_n + n > c_free_max then ok := false; why := 'free max';
    else
      w.free_n := w.free_n + n;
      w.bag := w.bag || jsonb_build_object(key, coalesce((w.bag ->> key)::int, 0) + n);
      if bond_snack ? key then                                           -- 간식 취소: 준 친밀도 도로 빼기
        pf := pf || jsonb_build_object('bond', greatest(0, coalesce((pf ->> 'bond')::int, 0) - n * (bond_snack ->> key)::int));
      end if;
      if key like 'crop:%' then                                          -- 수확: 경험치 = 기른 날 × 10, 수확 횟수 +1
        pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 10 * coalesce((crop_days ->> substr(key, 6))::int, 1)));
        cn := jsonb_set(cn, '{harvest}', to_jsonb(coalesce((cn ->> 'harvest')::int, 0) + 1));
      end if;
    end if;

  elsif act = 'import' then
    if w.imported_at is not null then ok := false; why := 'already imported';
    else
      w.imported_at := now();
      begin g := arg::jsonb; exception when others then g := null; end;
      if g is not null and jsonb_typeof(g) = 'object' then
        if jsonb_typeof(g -> 'kk') = 'number' then
          w.kk := w.kk + least(greatest(floor((g ->> 'kk')::numeric)::int, 0), c_imp_kk);
        end if;
        if jsonb_typeof(g -> 'bag') = 'object' then
          for k, v in select * from jsonb_each(g -> 'bag') loop
            if k ~ '^(mem:|crop:|deco:|seed:)?[a-z0-9_]{1,24}$' and jsonb_typeof(v) = 'number' and (v #>> '{}')::numeric >= 1 then
              w.bag := w.bag || jsonb_build_object(k, least(coalesce((w.bag ->> k)::int, 0) + floor((v #>> '{}')::numeric)::int, c_imp_item));
            end if;
          end loop;
        end if;
        if g ->> 'day' = today then                                         -- 오늘 첫 방문을 이 기기에서 이미 받았으면 또 주지 않음
          w.day := today;
          if jsonb_typeof(g -> 'care') = 'number' then w.care := greatest(w.care, least(floor((g ->> 'care')::numeric)::int, c_care_max)); end if;
        end if;
        if g #>> '{prof,diary_day}' = today then pf := pf || jsonb_build_object('diary_day', today); end if;   -- 오늘 일기 보상을 이미 받았으면 또 주지 않음
        -- 12-26: 게스트 때 레벨(경험치)·활동 횟수·칭호도 옮김(임시 집으로 놀다가 로그인해도 안 잃게). 계정 쪽이 더 크면 그대로.
        -- 스킬포인트 배분(pts)은 안 옮김 — 레벨만큼 다시 쓸 수 있음. 친밀도(bond)는 bond_sync가 따로 옮김
        if jsonb_typeof(g #> '{prof,xp}') = 'number' then
          if least(greatest(floor((g #>> '{prof,xp}')::numeric), 0), c_imp_xp)::bigint > coalesce((pf ->> 'xp')::bigint, 0) then
            pf := jsonb_set(pf, '{xp}', to_jsonb(least(greatest(floor((g #>> '{prof,xp}')::numeric), 0), c_imp_xp)::bigint));
          end if;
        end if;
        if jsonb_typeof(g #> '{prof,cnt}') = 'object' then
          for k, v in select * from jsonb_each(g #> '{prof,cnt}') loop
            if k ~ '^[a-z_]{1,16}$' and jsonb_typeof(v) = 'number' then
              cn := jsonb_set(cn, array[k], to_jsonb(greatest(coalesce((cn ->> k)::int, 0), least(greatest(floor((v #>> '{}')::numeric)::int, 0), 100000))));
            end if;
          end loop;
        end if;
        if jsonb_typeof(g #> '{prof,ttl}') = 'object' then
          if jsonb_typeof(pf -> 'ttl') is distinct from 'object' then pf := pf || jsonb_build_object('ttl', '{}'::jsonb); end if;
          for k in select jsonb_object_keys(g #> '{prof,ttl}') loop
            if k ~ '^[a-z_0-9]{1,24}$' then pf := jsonb_set(pf, array['ttl', k], '1', true); end if;
          end loop;
        end if;
        if jsonb_typeof(g -> 'once') = 'object' then                       -- 이미 받은 보상은 다시 못 받게 이름만 합침
          for k in select jsonb_object_keys(g -> 'once') loop
            if k ~ '^(memorial|adopt|tribute:([1-9]|1[0-6])|memfree:[0-2])$' then w.once := w.once || jsonb_build_object(k, 1); end if;
          end loop;
        end if;
      end if;
    end if;

  elsif act = 'buy_bait' then
    if w.kk < c_bait then ok := false; why := 'not enough';
    else w.kk := w.kk - c_bait; w.bag := w.bag || jsonb_build_object('bait:basic', coalesce((w.bag ->> 'bait:basic')::int, 0) + 1); end if;

  elsif act = 'dig' then                                               -- 땅파기: 시간으로만, 한 번에 하나(지렁이·단추·도토리·씨앗 봉투·조개·편지·구름)
    gap := 10 * (1 - 0.025 * coalesce((pts ->> 'dig')::int, 0)) - 0.6;
    if nowt - coalesce((pf ->> 'dig_at')::float8, 0) < gap then ok := false; why := 'too fast';
    else
      pf := pf || jsonb_build_object('dig_at', nowt, 'xp', coalesce((pf ->> 'xp')::bigint, 0) + 2);
      cn := jsonb_set(cn, '{dig}', to_jsonb(coalesce((cn ->> 'dig')::int, 0) + 1));
      dg := '';
      for i in 1..2 loop                                               -- 1번째: 내가 찾은 것 · 2번째: 아이 효과 '같이 파기'(지렁이 빼고)
        if i = 2 then
          exit when random() * 100 >= (fx ->> 0)::float8;
          dg := got;
          roll := 0.32 * random() + 0.68;                                -- 지렁이(0.68) 다음부터만 뽑기
        else roll := random(); end if;
      got := 'worm'; gx := 0;
      for j in 0..jsonb_array_length(finds) - 1 loop
        if roll < (finds -> j ->> 1)::float8 then got := finds -> j ->> 0; gx := (finds -> j ->> 3)::int; exit; end if;
        roll := roll - (finds -> j ->> 1)::float8;
      end loop;
      if got = 'worm' then
        w.bag := w.bag || jsonb_build_object('bait:basic', coalesce((w.bag ->> 'bait:basic')::int, 0) + 1);
      else
        mine := not (w.once ? ('find:' || got));
        w.once := w.once || jsonb_build_object('find:' || got, 1);
        if got = 'seed' then
          k := (array['carrot','sweetpotato','pumpkin','blueberry'])[1 + floor(random() * 4)::int];
          w.bag := w.bag || jsonb_build_object('seed:' || k, coalesce((w.bag ->> ('seed:' || k))::int, 0) + 1);
          got := 'seed:' || k;
        else
          w.bag := w.bag || jsonb_build_object('find:' || got, coalesce((w.bag ->> ('find:' || got))::int, 0) + 1);
        end if;
        if gx > 0 then pf := jsonb_set(pf, '{xp}', to_jsonb((pf ->> 'xp')::bigint + gx)); end if;
        if got = 'cloud' then pf := jsonb_set(pf, '{ttl,cloud}', '1', true); end if;                -- 칭호: 구름 캔 사람
        if mine then got := got || ':new'; end if;                                                    -- 답: 처음 찾은 것
      end if;
      end loop;
      if dg <> '' then got := dg || '|' || got; end if;                -- 답: '내 것|아이가 찾은 것'
    end if;

  elsif act = 'plant_seed' then                                        -- 땅에서 나온 씨앗 봉투로 공짜 심기
    if not (crop_days ? key) then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    cnt := coalesce((w.bag ->> ('seed:' || key))::int, 0);
    if cnt < 1 then ok := false; why := 'empty';
    else
      if cnt = 1 then w.bag := w.bag - ('seed:' || key); else w.bag := w.bag || jsonb_build_object('seed:' || key, cnt - 1); end if;
      pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 2));
    end if;

  elsif act = 'trade_acorn' then                                       -- 마을 상점: 도토리 5개 → 치즈볼
    cnt := coalesce((w.bag ->> 'find:acorn')::int, 0);
    if cnt < c_acorn then ok := false; why := 'empty';
    else
      if cnt = c_acorn then w.bag := w.bag - 'find:acorn'; else w.bag := w.bag || jsonb_build_object('find:acorn', cnt - c_acorn); end if;
      w.bag := w.bag || jsonb_build_object('cheese', coalesce((w.bag ->> 'cheese')::int, 0) + 1);
      pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 1));
    end if;

  elsif act = 'sell_find' then                                         -- 땅속에서 찾은 것 팔기(물고기와 같은 규칙, 하루 상한은 종류마다 'find:<id>')
    pr := (fprices ->> key)::int;
    if pr is null then return jsonb_build_object('ok', false, 'why', 'no such item'); end if;
    k := 'find:' || key;
    cnt := coalesce((w.bag ->> k)::int, 0);
    if coalesce(pf ->> 'sold_day', '') <> today then pf := pf || jsonb_build_object('sold_day', today, 'sold', '{}'::jsonb); end if;
    i := coalesce((pf -> 'sold' ->> k)::int, 0);
    if n is null or n < 1 or n > cnt then ok := false; why := 'empty';
    elsif i + n > c_sell_max then ok := false; why := 'sell max';
    else
      if cnt = n then w.bag := w.bag - k; else w.bag := w.bag || jsonb_build_object(k, cnt - n); end if;
      sp := coalesce((pts ->> 'biz')::int, 0); earned := 0; mult := 0; gx := 0;
      for j in 1..n loop
        r2 := random();
        if r2 < 0.0025 * sp then rk := pr * 2; mult := 2;
        elsif r2 < 0.0125 * sp then rk := ceil(pr * 1.5)::int; if mult < 1 then mult := 1; end if;
        else rk := pr; end if;
        earned := earned + rk; gx := gx + ceil(rk / 2.0)::int;
      end loop;
      w.kk := w.kk + earned;
      pf := jsonb_set(pf, '{sold}', (pf -> 'sold') || jsonb_build_object(k, i + n));
      pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + gx));
      cn := jsonb_set(cn, '{sell}', to_jsonb(coalesce((cn ->> 'sell')::int, 0) + n));
      if mult = 2 then pf := jsonb_set(pf, '{ttl,jackpot}', '1', true); end if;
      got := earned::text || ':' || mult::text;
    end if;

  elsif act = 'water' then
    if nowt - coalesce((pf ->> 'water_at')::float8, 0) < 8 then ok := false; why := 'too fast';
    else
      pf := pf || jsonb_build_object('water_at', nowt, 'xp', coalesce((pf ->> 'xp')::bigint, 0) + 2);
      if random() * 100 < (fx ->> 2)::float8 then                       -- 아이 효과: 킁킁 찾기(씨앗 봉투)
        k := (array['carrot','sweetpotato','pumpkin','blueberry'])[1 + floor(random() * 4)::int];
        w.bag := w.bag || jsonb_build_object('seed:' || k, coalesce((w.bag ->> ('seed:' || k))::int, 0) + 1);
        w.once := w.once || '{"find:seed":1}'::jsonb;
        got := 'seed:' || k;
      end if;
    end if;

  elsif act = 'trade_snack' then                                       -- 마을 상점: 수확물 → 간식(가방)
    if not (strades ? key) then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    k := 'crop:' || (strades -> key ->> 0); j := (strades -> key ->> 1)::int;
    cnt := coalesce((w.bag ->> k)::int, 0);
    if cnt < j then ok := false; why := 'empty';
    else
      if cnt = j then w.bag := w.bag - k; else w.bag := w.bag || jsonb_build_object(k, cnt - j); end if;
      w.bag := w.bag || jsonb_build_object(key, coalesce((w.bag ->> key)::int, 0) + 1);
      pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + 1));
    end if;

  elsif act = 'trade_bait' then
    if not (trades ? key) then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    cnt := coalesce((w.bag ->> ('crop:' || key))::int, 0);
    if cnt < 1 then ok := false; why := 'empty';
    else
      if cnt = 1 then w.bag := w.bag - ('crop:' || key); else w.bag := w.bag || jsonb_build_object('crop:' || key, cnt - 1); end if;
      k := 'bait:' || (trades -> key ->> 0);
      w.bag := w.bag || jsonb_build_object(k, coalesce((w.bag ->> k)::int, 0) + (trades -> key ->> 1)::int);
    end if;

  elsif act = 'fish' then
    k := split_part(key, ':', 1);
    if not (baits ? k) or key !~ '^[a-z]+(:miss)?$' then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    bt := baits -> k; k := 'bait:' || k;
    cnt := coalesce((w.bag ->> k)::int, 0);
    gap := 9 * (1 - 0.025 * coalesce((pts ->> 'fish')::int, 0)) - 0.6;   -- 던지고 입질까지 최소 시간(화면은 10~16초)
    if cnt < 1 then ok := false; why := 'no bait';
    elsif nowt - coalesce((pf ->> 'fish_at')::float8, 0) < gap then ok := false; why := 'too fast';
    else
      if cnt = 1 then w.bag := w.bag - k; else w.bag := w.bag || jsonb_build_object(k, cnt - 1); end if;
      pf := pf || jsonb_build_object('fish_at', nowt, 'xp', coalesce((pf ->> 'xp')::bigint, 0) + 1);
      if key like '%:miss' then null;
      elsif random() < (bt ->> 'esc')::float8 - (fx ->> 1)::float8 / 100 then why := 'escaped';     -- 당겼는데 놓침(아이 효과 '먼저 짖기'만큼 덜)
      else
        roll := random();
        rk := case when roll < 0.001 * (bt ->> 'rare')::float8 then 3
                   when roll < 0.011 * (bt ->> 'rare')::float8 then 2
                   when roll < 0.011 * (bt ->> 'rare')::float8 + 0.12 * (bt ->> 'unc')::float8 then 1 else 0 end;
        select array_agg(e.fk) into pool from jsonb_each_text(fishes) as e(fk, fv) where e.fv::int = rk;
        got := pool[1 + floor(random() * array_length(pool, 1))::int];
        w.bag := w.bag || jsonb_build_object('fish:' || got, coalesce((w.bag ->> ('fish:' || got))::int, 0) + 1);
        if not (w.once ? ('fish:' || got)) then                                                       -- 새 종류 처음: 경험치 +10
          w.once := w.once || jsonb_build_object('fish:' || got, 1);
          pf := jsonb_set(pf, '{xp}', to_jsonb((pf ->> 'xp')::bigint + c_first_xp));
        end if;
        pf := jsonb_set(pf, '{xp}', to_jsonb((pf ->> 'xp')::bigint + (fxp ->> rk)::int));
        cn := jsonb_set(cn, '{fish}', to_jsonb(coalesce((cn ->> 'fish')::int, 0) + 1));
        if rk = 3 then pf := jsonb_set(pf, '{ttl,legend}', '1', true); end if;                       -- 칭호: 구름을 낚은 사람
        select count(*) into i from jsonb_object_keys(w.once) as o(ok2) where o.ok2 like 'fish:%';
        if i >= 20 then pf := jsonb_set(pf, '{ttl,dex}', '1', true); end if;                          -- 칭호: 연못 박사
      end if;
    end if;

  elsif act = 'sell_fish' then
    rk := (fishes ->> key)::int;
    if rk is null then return jsonb_build_object('ok', false, 'why', 'no such item'); end if;
    cnt := coalesce((w.bag ->> ('fish:' || key))::int, 0);
    if coalesce(pf ->> 'sold_day', '') <> today then pf := pf || jsonb_build_object('sold_day', today, 'sold', '{}'::jsonb); end if;
    i := coalesce((pf -> 'sold' ->> key)::int, 0);
    if n is null or n < 1 or n > cnt then ok := false; why := 'empty';
    elsif i + n > c_sell_max then ok := false; why := 'sell max';
    else
      if cnt = n then w.bag := w.bag - ('fish:' || key); else w.bag := w.bag || jsonb_build_object('fish:' || key, cnt - n); end if;
      sp := coalesce((pts ->> 'biz')::int, 0); pr := (fprice2 ->> rk)::int; earned := 0; mult := 0; gx := 0;
      for j in 1..n loop                                                -- 사업가 가챠: 2배 0.25%×포인트, 1.5배 1%×포인트
        r2 := random();
        if r2 < 0.0025 * sp then rk := pr * 2; mult := 2;
        elsif r2 < 0.0125 * sp then rk := ceil(pr * 1.5)::int; if mult < 1 then mult := 1; end if;
        else rk := pr; end if;
        earned := earned + rk; gx := gx + ceil(rk / 2.0)::int;           -- 팔기 경험치 = 한 개 값의 절반 올림
      end loop;
      w.kk := w.kk + earned;
      pf := jsonb_set(pf, '{sold}', (pf -> 'sold') || jsonb_build_object(key, i + n));
      pf := jsonb_set(pf, '{xp}', to_jsonb(coalesce((pf ->> 'xp')::bigint, 0) + gx));
      cn := jsonb_set(cn, '{sell}', to_jsonb(coalesce((cn ->> 'sell')::int, 0) + n));
      if mult = 2 then pf := jsonb_set(pf, '{ttl,jackpot}', '1', true); end if;                      -- 칭호: 대박 손님
      got := earned::text || ':' || mult::text;                                                       -- 답: 받은 발도장:가챠(0·1=1.5배·2=2배)
    end if;

  elsif act = 'skill' then
    if key not in ('walk','fish','dig','farm','biz') then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    lv := public.paw_level(coalesce((pf ->> 'xp')::bigint, 0));
    select coalesce(sum(value::int), 0) into sp from jsonb_each_text(pts);
    if sp >= lv - 1 then ok := false; why := 'no points';
    elsif coalesce((pts ->> key)::int, 0) >= 20 then ok := false; why := 'skill max';
    else pts := jsonb_set(pts, array[key], to_jsonb(coalesce((pts ->> key)::int, 0) + 1)); end if;

  elsif act = 'nick' then
    key := btrim(coalesce(arg, ''));
    if key !~ '^[가-힣a-zA-Z0-9]{2,10}$' then ok := false; why := 'nick form';
    elsif exists (select 1 from unnest(bad_words) b where lower(key) like '%' || b || '%') then ok := false; why := 'nick word';
    elsif coalesce(pf ->> 'nick_day', '') = today then ok := false; why := 'nick today';
    else pf := pf || jsonb_build_object('nick', key, 'nick_day', today); end if;

  elsif act = 'title' then
    lv := public.paw_level(coalesce((pf ->> 'xp')::bigint, 0));
    if key = '' then pf := pf || jsonb_build_object('title', '');
    elsif (key in ('fish','dig','harvest','sell','like') and coalesce((cn ->> key)::int, 0) >= 100)
       or (key in ('legend','cloud','dex','jackpot','reunion','warm','neighbor') and (pf -> 'ttl') ? key)
       or (key = 'lv10' and lv >= 10) or (key = 'lv50' and lv >= 50) or (key = 'lv101' and lv >= 101) then
      pf := pf || jsonb_build_object('title', key);
    else ok := false; why := 'no title'; end if;

  else
    return jsonb_build_object('ok', false, 'why', 'bad act');
  end if;

  pf := pf || jsonb_build_object('pts', pts, 'cnt', cn);
  update public.paw_wallets
     set kk = w.kk, bag = w.bag, once = w.once, day = w.day, care = w.care, prof = pf,
         free_day = w.free_day, free_n = w.free_n, imported_at = w.imported_at, updated_at = now()
   where user_id = uid;

  return jsonb_build_object('ok', ok, 'why', why, 'got', got, 'w', jsonb_build_object(
    'kk', w.kk, 'bag', w.bag, 'once', w.once, 'day', w.day, 'care', w.care, 'imported', w.imported_at is not null,
    'prof', pf - 'fish_at' - 'dig_at' - 'water_at'));
end;
$$;

revoke all on function public.paw_wallet(text, text, int) from public, anon;
grant execute on function public.paw_wallet(text, text, int) to authenticated;

-- 실행 후 확인(행 0개, 정책 1개가 나오면 정상)
-- select count(*) from public.paw_wallets;
-- select policyname from pg_policies where tablename = 'paw_wallets';

-- 마을 이름표(12-23): 집 번호마다 별명·칭호·그 칭호의 횟수. 누구나 읽음(게스트 포함). 별명이 있으면 집 이름이 "별명 님의 집"
create or replace function public.village_names()
returns table(house_no int, nick text, title text, n int)
language plpgsql stable security definer set search_path = public as $$
begin
  if to_regclass('public.village_houses') is null then return; end if;
  return query execute $q$
    select h.house_no::int, nullif(w.prof ->> 'nick', ''), nullif(w.prof ->> 'title', ''),
           coalesce((w.prof -> 'cnt' ->> (w.prof ->> 'title'))::int, 0)
      from public.village_houses h join public.paw_wallets w on w.user_id = h.user_id $q$;
end; $$;
revoke all on function public.village_names() from public;
grant execute on function public.village_names() to anon, authenticated;
