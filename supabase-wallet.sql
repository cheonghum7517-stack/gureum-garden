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
--   memfree    <단 0~2>         -   추모함 단마다 첫 소품 공짜(한 번)
--   buy_deco   <장식 id>        -   방 장식 사기(하나씩만): 발도장 빼고 가방에 deco:<id>=1. 방에 놓고 빼는 건 이 기기에서만
--   buy_snack  <간식 id>        -   간식 사기: 발도장 빼고 가방에 1
--   buy_seed   <작물 id>        -   씨앗 사기(바로 심음): 발도장만 뺌
--   buy_mem    <소품 id>        -   추모함 소품 사기(바로 놓음): 발도장 15
--   use        <가방 칸>        -   가방에서 하나 쓰기(간식 주기·소품 놓기)
--   give       <가방 칸>        n   값 없이 가방에 넣기(수확 n≤2, 소품 되돌리기·간식 취소 n=1) · 하루 20개까지
--   import     <게스트 지갑 JSON> -  게스트 발도장 옮기기(계정마다 한 번, 발도장 300·칸마다 20까지)
--   buy_bait   -                -   지렁이 미끼(기본) 사기: 발도장 2, 가방에 bait:basic +1                     (12-23 낚시)
--   trade_bait pumpkin|blueberry -  떡밥 경단(좋은 미끼)으로 바꾸기: crop:<작물> 1개 → bait:good +1
--   fish       basic|good[:miss] -  던지기 한 번: 미끼 1개 쓰고 하루 5번까지. :miss 가 아니면 서버가 물고기를 정해
--                                  가방에 fish:<id> +1, 처음 잡은 종은 once에 fish:<id>(도감). 답에 got=<id>
--   sell_fish  <물고기 id>      n   물고기 팔기: 흔함 3 · 귀함 6 · 희귀 15 · 전설 40 발도장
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
  c_imp_item constant int := 20;
  c_adopt    constant int := 40;     -- 첫 분양 선물(12-21 경제표)
  decos  constant jsonb := '{"bed":30,"rug":45,"ball":10,"bone":15,"lamp":50,"plant":40,"standlamp":55,"frame":40,"cloudcushion":50,"heartcushion":45,"toybasket":50,"starlights":55,"vase":40}';   -- 방 장식(room3d FURNI와 같게)
  snacks constant jsonb := '{"sweetpotato":5,"jerky":8,"cheese":6,"strawberry":4,"watermelon":4,"cake":30}';
  seeds  constant jsonb := '{"carrot":2,"sweetpotato":3,"pumpkin":4,"blueberry":5}';
  -- 낚시(12-23, index.html FISH_LIST·FISH_PRICE와 같게). 값 = 등급(0 흔함·1 귀함·2 희귀·3 전설)
  fishes constant jsonb := '{"songsari":0,"pirami":0,"beodeulchi":0,"bungeo":0,"ingeo":0,"mikkuraji":0,"megi":0,"gajae":0,"ureongi":0,"daseulgi":0,"ssogari":1,"baemjangeo":1,"mujigaesongeo":1,"euneo":1,"geobugi":1,"gaeguri":1,"geumbungeo":2,"bidaningeo":2,"cheolgapsangeo":2,"gureum":3}';
  fprice constant jsonb := '[3,6,15,40]';
  c_bait     constant int := 2;
  c_fish_max constant int := 5;
  rk    int;
  roll  float8;
  mult  int;
  pool  text[];
  got   text;
begin
  if uid is null then raise exception 'login required' using errcode = '28000'; end if;
  insert into public.paw_wallets(user_id) values (uid) on conflict (user_id) do nothing;
  select * into w from public.paw_wallets where user_id = uid for update;

  -- 가방 칸 이름: 간식 id · mem:<소품> · crop:<작물> (영문 소문자·숫자·_ 만)
  key := coalesce(arg, '');
  if act in ('use','give') and not (key ~ '^(mem:|crop:)?[a-z0-9_]{1,24}$') then
    return jsonb_build_object('ok', false, 'why', 'bad key');
  end if;

  if act = 'get' then
    null;

  elsif act = 'daily' then
    if w.day = today then ok := false; why := 'done today';
    else w.day := today; w.care := 0; w.kk := w.kk + c_daily; end if;

  elsif act = 'care' then
    if w.day <> today then w.day := today; w.care := 0; w.kk := w.kk + c_daily; end if;   -- 하루 첫 방문이 먼저
    if w.care >= c_care_max then ok := false; why := 'care max';
    else w.care := w.care + c_care; w.kk := w.kk + c_care; end if;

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
    else w.once := w.once || jsonb_build_object(key, 1); w.kk := w.kk + price; end if;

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
      if act = 'buy_snack' then
        w.bag := w.bag || jsonb_build_object(key, coalesce((w.bag ->> key)::int, 0) + 1);
      end if;
    end if;

  elsif act = 'buy_deco' then                                          -- 방 장식 사기: 하나씩만, 가방에 deco:<id>=1(가진 기록)
    price := (decos ->> key)::int;
    if price is null then return jsonb_build_object('ok', false, 'why', 'no such item'); end if;
    if coalesce((w.bag ->> ('deco:' || key))::int, 0) >= 1 then ok := false; why := 'already';
    elsif w.kk < price then ok := false; why := 'not enough';
    else w.kk := w.kk - price; w.bag := w.bag || jsonb_build_object('deco:' || key, 1); end if;

  elsif act = 'use' then
    cnt := coalesce((w.bag ->> key)::int, 0);
    if cnt < 1 then ok := false; why := 'empty';
    elsif cnt = 1 then w.bag := w.bag - key;
    else w.bag := w.bag || jsonb_build_object(key, cnt - 1); end if;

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

  elsif act = 'trade_bait' then
    if key not in ('pumpkin','blueberry') then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    cnt := coalesce((w.bag ->> ('crop:' || key))::int, 0);
    if cnt < 1 then ok := false; why := 'empty';
    else
      if cnt = 1 then w.bag := w.bag - ('crop:' || key); else w.bag := w.bag || jsonb_build_object('crop:' || key, cnt - 1); end if;
      w.bag := w.bag || jsonb_build_object('bait:good', coalesce((w.bag ->> 'bait:good')::int, 0) + 1);
    end if;

  elsif act = 'fish' then
    if key !~ '^(basic|good)(:miss)?$' then return jsonb_build_object('ok', false, 'why', 'bad key'); end if;
    k := 'bait:' || split_part(key, ':', 1);
    if coalesce(w.once ->> 'fish_day', '') <> today then w.once := w.once || jsonb_build_object('fish_day', today, 'fish_n', 0); end if;
    cnt := coalesce((w.bag ->> k)::int, 0);
    if coalesce((w.once ->> 'fish_n')::int, 0) >= c_fish_max then ok := false; why := 'fish max';
    elsif cnt < 1 then ok := false; why := 'no bait';
    else
      if cnt = 1 then w.bag := w.bag - k; else w.bag := w.bag || jsonb_build_object(k, cnt - 1); end if;
      w.once := w.once || jsonb_build_object('fish_n', coalesce((w.once ->> 'fish_n')::int, 0) + 1);
      if key not like '%:miss' then                                      -- 좋은 미끼는 희귀·전설 확률 3배
        mult := case when key like 'good%' then 3 else 1 end; roll := random();
        rk := case when roll < 0.002 * mult then 3
                   when roll < 0.030 * mult then 2
                   when roll < 0.030 * mult + 0.17 then 1 else 0 end;
        select array_agg(e.fk) into pool from jsonb_each_text(fishes) as e(fk, fv) where e.fv::int = rk;
        got := pool[1 + floor(random() * array_length(pool, 1))::int];
        w.bag := w.bag || jsonb_build_object('fish:' || got, coalesce((w.bag ->> ('fish:' || got))::int, 0) + 1);
        if not (w.once ? ('fish:' || got)) then w.once := w.once || jsonb_build_object('fish:' || got, 1); end if;
      end if;
    end if;

  elsif act = 'sell_fish' then
    rk := (fishes ->> key)::int;
    if rk is null then return jsonb_build_object('ok', false, 'why', 'no such item'); end if;
    cnt := coalesce((w.bag ->> ('fish:' || key))::int, 0);
    if n is null or n < 1 or n > cnt then ok := false; why := 'empty';
    else
      if cnt = n then w.bag := w.bag - ('fish:' || key); else w.bag := w.bag || jsonb_build_object('fish:' || key, cnt - n); end if;
      w.kk := w.kk + (fprice ->> rk)::int * n;
    end if;

  else
    return jsonb_build_object('ok', false, 'why', 'bad act');
  end if;

  update public.paw_wallets
     set kk = w.kk, bag = w.bag, once = w.once, day = w.day, care = w.care,
         free_day = w.free_day, free_n = w.free_n, imported_at = w.imported_at, updated_at = now()
   where user_id = uid;

  return jsonb_build_object('ok', ok, 'why', why, 'got', got, 'w', jsonb_build_object(
    'kk', w.kk, 'bag', w.bag, 'once', w.once, 'day', w.day, 'care', w.care, 'imported', w.imported_at is not null));
end;
$$;

revoke all on function public.paw_wallet(text, text, int) from public, anon;
grant execute on function public.paw_wallet(text, text, int) to authenticated;

-- 실행 후 확인(행 0개, 정책 1개가 나오면 정상)
-- select count(*) from public.paw_wallets;
-- select policyname from pg_policies where tablename = 'paw_wallets';
