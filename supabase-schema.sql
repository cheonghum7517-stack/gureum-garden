-- =====================================================================
-- 구름별 정원 (gureum-garden) · Supabase 스키마
-- Supabase Dashboard > SQL Editor 에 이 파일 전체를 붙여 실행하세요.
-- 실행 후 Project Settings > API 의 URL / anon key 를 index.html 의 APP_CONFIG 에 넣으면
-- 클라우드 저장 · 카카오/Google 로그인 · 10명 방 실시간이 켜집니다.
--
-- 설계 메모
--  · 앱은 오프라인에서도 동작해야 하므로 모든 쓰기는 실패해도 화면을 막지 않습니다.
--  · 예시 사연(seed-*)은 user_id 가 NULL 이라 누구도 수정할 수 없습니다(RLS).
--  · 사진은 MVP 에서 data URL(≤320KB)을 photo_url 에 저장합니다. 사용자가 늘면
--    Supabase Storage 버킷으로 옮기고 public URL을 photo_url 에 넣으면 됩니다.
--  · photo_url 은 DB CHECK 제약(memorials_photo_url_chk · posts_photo_url_chk)으로도 검증합니다.
--    NULL / ≤500,000자 / data:image base64 / https:// 만 허용 — 클라이언트를 우회한 직접 요청 차단.
--  · 목소리 편지는 개인정보 보호를 위해 서버에 저장하지 않습니다(브라우저에만).
-- =====================================================================

create extension if not exists pgcrypto;

-- ─────────────────────────────────────────────────────────────────────
-- 1. memorials — 아이의 자리(사연·편지·사진·꾸미기)
-- ─────────────────────────────────────────────────────────────────────
create table if not exists public.memorials (
  id             text primary key,
  user_id        uuid references auth.users(id) on delete set null,
  slot_id        text not null,
  zone           text not null check (zone in ('cloud', 'meadow')),
  kind           text not null check (kind in ('grave', 'shelter')),
  tier           text not null default 'stone',
  name           text not null check (char_length(name) between 1 and 10),
  breed          text check (char_length(breed) <= 14),
  guardian_nick  text check (char_length(guardian_nick) <= 20),
  dates          text check (char_length(dates) <= 18),
  birthday       text check (char_length(birthday) <= 10),
  letter         text not null default '',
  photo_url      text,
  grave_art      text,
  deco_art       jsonb,
  deco           jsonb,
  candles        integer not null default 0 check (candles >= 0),
  flowers        integer not null default 0 check (flowers >= 0),
  cakes          integer not null default 0 check (cakes >= 0),
  bones          integer not null default 0 check (bones >= 0),
  cheers         integer not null default 0 check (cheers >= 0),
  created_at     timestamptz not null default now()
);

-- 한 자리에는 하나의 사연만 + 1인당 비석(grave) 1개 · 쉼터(shelter) 1개 제한
create unique index if not exists memorials_slot_uidx on public.memorials (slot_id);
create unique index if not exists memorials_user_kind_uidx on public.memorials (user_id, kind) where user_id is not null;
create index if not exists memorials_zone_idx on public.memorials (zone, created_at);

-- id는 앱이 HTML 속성·querySelector에 그대로 쓰므로 형식을 제한한다 (따옴표·괄호·공백 금지)
alter table public.memorials drop constraint if exists memorials_id_fmt;
alter table public.memorials add constraint memorials_id_fmt check (id ~ '^[A-Za-z0-9_-]{1,64}$');

-- photo_url 은 서버(DB)에서도 검증한다 — 클라이언트를 우회한 직접 요청도 막기 위함.
--   · NULL 허용(사진 없음)
--   · ≤ 500,000자 (앱은 320,000자 이내로 줄여 저장하지만 여유를 둔다)
--   · 우리가 만든 data:image/... base64 URL 또는 Supabase Storage 같은 https URL
--   · javascript: · text/html · data:image/svg+xml 같은 값은 거부(속성 삽입/XSS 차단)
alter table public.memorials drop constraint if exists memorials_photo_url_chk;
alter table public.memorials add constraint memorials_photo_url_chk check (
  photo_url is null
  or (
    char_length(photo_url) <= 500000
    and (
      photo_url ~ '^data:image/(png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=]+$'
      or photo_url ~ '^https://'
    )
  )
);

alter table public.memorials enable row level security;

drop policy if exists "memorials_select_all" on public.memorials;
create policy "memorials_select_all"
  on public.memorials for select
  using (true);

drop policy if exists "memorials_insert_own" on public.memorials;
create policy "memorials_insert_own"
  on public.memorials for insert
  to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "memorials_update_own" on public.memorials;
create policy "memorials_update_own"
  on public.memorials for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "memorials_delete_own" on public.memorials;
create policy "memorials_delete_own"
  on public.memorials for delete
  to authenticated
  using (auth.uid() = user_id);

-- ─────────────────────────────────────────────────────────────────────
-- 2. gifts — 24시간 머무는 선물(꽃·개껌·촛불·케이크)
-- ─────────────────────────────────────────────────────────────────────
create table if not exists public.gifts (
  id          uuid primary key default gen_random_uuid(),
  memorial_id text not null references public.memorials(id) on delete cascade,
  kind        text not null check (kind in ('flower', 'bone', 'candle', 'cake')),
  sender_id   uuid references auth.users(id) on delete set null,
  expires_at  timestamptz not null default (now() + interval '24 hours'),
  created_at  timestamptz not null default now()
);

create index if not exists gifts_memorial_idx on public.gifts (memorial_id, created_at desc);
create index if not exists gifts_expires_idx on public.gifts (expires_at);

alter table public.gifts enable row level security;

drop policy if exists "gifts_select_all" on public.gifts;
create policy "gifts_select_all"
  on public.gifts for select
  using (true);

-- 선물은 아래 send_gift() 로만 넣습니다(카운터를 함께 올리기 위해).
-- 직접 insert 정책은 두지 않아 카운터 조작을 막습니다.

-- ─────────────────────────────────────────────────────────────────────
-- 3. posts — 꼬순내 자랑 게시판
-- ─────────────────────────────────────────────────────────────────────
create table if not exists public.posts (
  id           text primary key,
  user_id      uuid references auth.users(id) on delete set null,
  author_nick  text check (char_length(author_nick) <= 20),
  title        text,
  body         text not null,
  photo_url    text,
  likes        integer not null default 0 check (likes >= 0),
  pet_name     text check (char_length(pet_name) <= 10),
  species      text,
  created_at   timestamptz not null default now()
);

create index if not exists posts_created_idx on public.posts (created_at desc);

alter table public.posts drop constraint if exists posts_id_fmt;
alter table public.posts add constraint posts_id_fmt check (id ~ '^[A-Za-z0-9_-]{1,64}$');

-- 자랑 게시판 사진도 같은 규칙으로 서버에서 검증한다 (memorials_photo_url_chk 와 동일)
alter table public.posts drop constraint if exists posts_photo_url_chk;
alter table public.posts add constraint posts_photo_url_chk check (
  photo_url is null
  or (
    char_length(photo_url) <= 500000
    and (
      photo_url ~ '^data:image/(png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=]+$'
      or photo_url ~ '^https://'
    )
  )
);

alter table public.posts enable row level security;

drop policy if exists "posts_select_all" on public.posts;
create policy "posts_select_all"
  on public.posts for select
  using (true);

drop policy if exists "posts_insert_own" on public.posts;
create policy "posts_insert_own"
  on public.posts for insert
  to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "posts_update_own" on public.posts;
create policy "posts_update_own"
  on public.posts for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "posts_delete_own" on public.posts;
create policy "posts_delete_own"
  on public.posts for delete
  to authenticated
  using (auth.uid() = user_id);

-- ─────────────────────────────────────────────────────────────────────
-- 4. comments — 사연 한마디(memorial_id) + 게시판 댓글(post_id)
-- ─────────────────────────────────────────────────────────────────────
create table if not exists public.comments (
  id           uuid primary key default gen_random_uuid(),
  memorial_id  text references public.memorials(id) on delete cascade,
  post_id      text references public.posts(id) on delete cascade,
  author_id    uuid references auth.users(id) on delete set null,
  author_nick  text check (char_length(author_nick) <= 20),
  body         text not null check (char_length(body) between 1 and 50),
  created_at   timestamptz not null default now(),
  constraint comments_one_target check (
    ((memorial_id is not null)::int + (post_id is not null)::int) = 1
  )
);

create index if not exists comments_memorial_idx on public.comments (memorial_id, created_at);
create index if not exists comments_post_idx on public.comments (post_id, created_at);

alter table public.comments enable row level security;

drop policy if exists "comments_select_all" on public.comments;
create policy "comments_select_all"
  on public.comments for select
  using (true);

drop policy if exists "comments_insert_own" on public.comments;
create policy "comments_insert_own"
  on public.comments for insert
  to authenticated
  with check (auth.uid() = author_id);

drop policy if exists "comments_delete_own" on public.comments;
create policy "comments_delete_own"
  on public.comments for delete
  to authenticated
  using (auth.uid() = author_id);

-- ─────────────────────────────────────────────────────────────────────
-- 5. post_likes — 한 사람이 한 글에 한 번만 좋아요
-- ─────────────────────────────────────────────────────────────────────
create table if not exists public.post_likes (
  post_id    text not null references public.posts(id) on delete cascade,
  user_id    uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (post_id, user_id)
);

alter table public.post_likes enable row level security;
-- 정책 없음: like_post() 함수(정의자 권한)만 접근합니다.

-- ─────────────────────────────────────────────────────────────────────
-- 6. 함수 — 선물 보내기 / 좋아요 토글
-- ─────────────────────────────────────────────────────────────────────
create or replace function public.send_gift(p_memorial text, p_kind text)
returns public.gifts
language plpgsql
security definer
set search_path = public
as $$
declare
  m public.memorials;
  g public.gifts;
begin
  if auth.uid() is null then
    raise exception '로그인이 필요합니다';
  end if;
  if p_kind not in ('flower', 'bone', 'candle', 'cake') then
    raise exception 'invalid gift kind: %', p_kind;
  end if;
  select * into m from public.memorials where id = p_memorial;
  if m.id is null then
    raise exception 'memorial not found: %', p_memorial;
  end if;

  insert into public.gifts (memorial_id, kind, sender_id, expires_at)
  values (p_memorial, p_kind, auth.uid(), now() + interval '24 hours')
  returning * into g;

  update public.memorials set
    flowers = flowers + (case when p_kind = 'flower' then 1 else 0 end),
    bones   = bones   + (case when p_kind = 'bone'   then 1 else 0 end),
    cakes   = cakes   + (case when p_kind = 'cake'   then 1 else 0 end),
    candles = candles + (case when p_kind = 'candle' and m.kind = 'grave'   then 1 else 0 end),
    cheers  = cheers  + (case when p_kind = 'candle' and m.kind = 'shelter' then 1 else 0 end)
  where id = p_memorial;

  return g;
end;
$$;

revoke all on function public.send_gift(text, text) from public;
grant execute on function public.send_gift(text, text) to authenticated;

create or replace function public.like_post(p_post text, p_like boolean)
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
  v integer;
begin
  if auth.uid() is null then
    raise exception '로그인이 필요합니다';
  end if;
  if p_like then
    insert into public.post_likes (post_id, user_id)
    values (p_post, auth.uid())
    on conflict do nothing;
  else
    delete from public.post_likes
    where post_id = p_post and user_id = auth.uid();
  end if;
  update public.posts
     set likes = (select count(*) from public.post_likes where post_id = p_post)
   where id = p_post
  returning likes into v;
  return coalesce(v, 0);
end;
$$;

revoke all on function public.like_post(text, boolean) from public;
grant execute on function public.like_post(text, boolean) to authenticated;

-- ─────────────────────────────────────────────────────────────────────
-- 7. (선택) 운영자용: 사연 삭제·신고 처리
--    SQL Editor 에서 service_role 로 직접 실행하거나, 아래처럼 본인 글만 지웁니다.
--    delete from public.memorials where id = 'mine-...';
-- ─────────────────────────────────────────────────────────────────────

-- ─────────────────────────────────────────────────────────────────────
-- 8. 예시 사연 6개(비석 3 · 쉼터 3) · 자랑 글 5개 (user_id NULL = 누구도 수정 불가)
--    index.html 의 SEED_MEMORIALS / SEED_POSTS 와 같은 내용입니다.
--    비석은 모서리 3칸(g0·g5·g42), 쉼터는 가장자리 3칸(s0·s3·s8)만 채우고 나머지는 빈자리입니다.
--    예시를 쓰지 않으려면 이 블록을 실행하지 않아도 됩니다(화면이 빈 정원으로 시작).
-- ─────────────────────────────────────────────────────────────────────
insert into public.memorials (id, user_id, slot_id, zone, kind, tier, name, breed, guardian_nick, dates, birthday, letter, photo_url, grave_art, deco_art, deco, candles, flowers, cakes, bones, cheers, created_at) values
  ('seed-haneul', null, 'g0', 'cloud', 'grave', 'stone', '하늘', '크림 포메', '하늘엄마', '2024년 11월', '12-02', '하늘아, 오늘 약 봉투를 정리하다가 손이 멈췄어.
매일 저녁 약을 먹이던 손을 네가 자꾸 뿌리쳤잖아. 그때마다 엄마가 조금 미안했어.
그런데 마지막 날, 네가 스스로 엄마 손에 코를 대 줬어. 그거면 된 거야.
이제 아프지 않은 데서는 약도 필요 없지. 마음껏 뛰어.', null, null, null, null, 214, 96, 18, 52, 0, now() - interval '30 days'),
  ('seed-kongi', null, 'g5', 'cloud', 'grave', 'puppy', '콩이', '웰시코기', '콩이아빠', '2024년 10월', '09-21', '콩이야, 아빠가 지난밤 꿈에서 물었지. 다음 생엔 어디로 갈 거냐고.
너는 망설임 없이 우리 집 현관이라고 했어. 짧은 다리로 계단은 못 올라와도 된다고.
그래, 다음 생에도 아빠가 현관문 열어 줄게.
그때도 그 콩콩 뛰는 소리로 와.', null, null, null, null, 192, 88, 24, 61, 0, now() - interval '28 days'),
  ('seed-chorong', null, 'g42', 'cloud', 'grave', 'stone', '초롱이', '시츄', '초롱맘', '2023년 12월', '12-24', '초롱아, 오늘 정원 공중전화 부스에 들어가 봤어.
수화기를 들고 네 이름을 불렀는데, 대답 대신 바람 소리만 들렸어.
그래도 괜찮아. 하고 싶던 말은 다 했으니까.
사랑해, 미안해, 잘 자. 이 세 마디는 꼭 전해졌을 거야.', null, null, null, null, 143, 74, 9, 22, 0, now() - interval '27 days'),
  ('seed-bamtol', null, 's0', 'meadow', 'shelter', 'house', '밤톨', '골든리트리버', '밤톨누나', '함께한 지 8년', '04-09', '밤톨아, 오늘도 밥 잘 먹고 낮잠 두 번 잤다.
네가 제일 좋아하는 공놀이, 쉬는 날엔 꼭 해 주기로 약속했지.
나이가 들수록 걸음은 느려져도, 문 쪽을 바라보는 그 눈은 아직 그대로구나.
오래오래 이렇게 같이 있자.', null, null, null, null, 0, 58, 7, 44, 132, now() - interval '23 days'),
  ('seed-latte', null, 's3', 'meadow', 'shelter', 'cushion', '라떼', '회색냥이', '라떼집사', '함께한 지 4년', '07-19', '라떼야, 너는 아무한테도 애교를 안 부리더니 나한테만 골골송을 불러 줬잖아.
오늘은 창가 자리에 햇살만 앉아 있었어. 네가 없으니까 그 자리가 더 커 보여.
이불 속에서 기다릴게. 오늘 밤에도 그 소리 들려줄래?', null, null, null, null, 0, 31, 4, 13, 74, now() - interval '22 days'),
  ('seed-mungchi', null, 's8', 'meadow', 'shelter', 'tent', '뭉치', '비글', '뭉치아빠', '함께한 지 2년', '01-23', '뭉치야, 텐트 안에서 자는 걸 제일 좋아했지.
오늘은 간식 찾는다고 이불을 다 파헤쳐 놨어. 네가 하던 짓 그대로 해 봤어.
그러다 문득 웃음이 났어. 이 집엔 아직 네 냄새가 남아 있더라.', null, null, null, null, 0, 22, 2, 17, 61, now() - interval '21 days')
on conflict (id) do nothing;

insert into public.posts (id, user_id, author_nick, title, body, photo_url, likes, pet_name, species, created_at) values
  ('p1', null, '하늘엄마', '하늘', '하늘이랑 매일 걷던 골목 끝에 작은 카페가 생겼어.
오늘 처음으로 그 앞을 혼자 지나갔는데, 생각보다 아무 일도 안 일어나더라.
돌아오는 길에 하늘이 간식 하나 사 왔어. 아직 책상 위에 그대로 있어.', null, 63, '하늘', 'pome', '2026-12-11T20:40:00+09:00'::timestamptz),
  ('p2', null, '밤톨누나', '밤톨', '밤톨이가 오늘 처음으로 발을 제 발등에 올리고 잤어.
무거워서 발이 저렸는데 하나도 안 움직였어. 이게 행복이구나 싶었어. 🐾', null, 41, '밤톨', 'golden', '2026-12-11T11:20:00+09:00'::timestamptz),
  ('p3', null, '뭉치아빠', '뭉치', '뭉치랑 늘 돌던 산책길을 오늘은 혼자 걸었어.
다른 강아지가 인사하려고 다가오는데, 뭉치가 없으니까 인사를 건넬 사람도 없더라.
그래도 한 바퀴는 다 돌고 왔어. 내일도 걸어 볼게.', null, 55, '뭉치', 'beagle', '2026-12-12T07:05:00+09:00'::timestamptz),
  ('p4', null, '초롱맘', '초롱이', '초롱이 사진을 정리하다가 3년 전 영상이 나왔어요.
제 목소리로 "초롱아" 하고 부르는 소리에, 영상 속 초롱이가 고개를 딱 돌리더라고요.
영상인 걸 알면서도 대답할 뻔했어요. 그 영상은 지우지 않고 바탕화면에 뒀어요.', null, 38, '초롱이', 'shih', '2026-12-10T21:30:00+09:00'::timestamptz),
  ('p5', null, '콩이아빠', '콩이', '콩이랑 마지막으로 갔던 바닷가에 어제 다녀왔어요.
모래는 여전히 발목까지 들어오고, 파도 소리도 그대로였어요.
콩이 자리 옆에 앉아서 한참 듣다 왔어요. 울지는 않았어요. 그냥 같이 있는 기분이었어요.', null, 72, '콩이', 'corgi', '2026-12-09T22:15:00+09:00'::timestamptz)
on conflict (id) do nothing;

-- 다시 실행해도 예시 한마디가 쌓이지 않게 (author_id가 NULL인 예시 댓글만 정리)
delete from public.comments
 where author_id is null
   and (memorial_id like 'seed-%' or post_id in ('p1', 'p2', 'p3', 'p4', 'p5'));

insert into public.comments (memorial_id, post_id, author_nick, body, created_at) values
  ('seed-haneul', null, '지나가던 보호자', '약 먹이던 손 기억나요. 하늘이는 이제 아프지 않아요.', '2026-12-11T21:12:00+09:00'::timestamptz),
  ('seed-haneul', null, '초롱맘', '하늘아, 구름 위에서 신나게 뛰어.', '2026-12-12T09:40:00+09:00'::timestamptz),
  ('seed-kongi', null, '윗집 아저씨', '콩콩 뛰는 소리 아직도 기억나요.', '2026-12-08T22:41:00+09:00'::timestamptz),
  ('seed-kongi', null, '어떤 보호자', '다음 생에도 같은 집으로 갈 수 있게 해 주세요.', '2026-12-12T08:15:00+09:00'::timestamptz),
  ('seed-chorong', null, '어떤 보호자', '저도 오늘 부스에서 전화했어요. 목소리가 떨렸네요.', '2026-12-10T20:22:00+09:00'::timestamptz),
  ('seed-bamtol', null, '옆집 보호자', '밤톨이 오늘도 예쁘게 웃네요.', '2026-12-10T18:02:00+09:00'::timestamptz),
  (null, 'p1', '지나가던 보호자', '골목 끝 카페, 저도 혼자 지나가기가 제일 어렵더라고요.', '2026-12-12T09:14:00+09:00'::timestamptz),
  (null, 'p1', '초롱맘', '한 걸음 내딛는 게 제일 큰일이죠. 잘하셨어요.', '2026-12-12T10:02:00+09:00'::timestamptz),
  (null, 'p2', '라떼집사', '부럽습니다. 오래오래 그렇게 있으세요.', '2026-12-11T12:33:00+09:00'::timestamptz),
  (null, 'p3', '옆집 보호자', '저도 산책길에서 자꾸 발이 멈추더라고요.', '2026-12-12T08:31:00+09:00'::timestamptz),
  (null, 'p4', '솜이누나', '영상 속 목소리, 저도 못 지우고 있어요.', '2026-12-10T22:08:00+09:00'::timestamptz),
  (null, 'p5', '둥이누나', '바닷가, 저도 같이 가고 싶어요.', '2026-12-09T23:41:00+09:00'::timestamptz),
  (null, 'p5', '솜이누나', '울지 않고 돌아오신 것만으로 충분해요.', '2026-12-10T08:12:00+09:00'::timestamptz);

-- ── 테이블 권한(GRANT) ─────────────────────────────────────────────
-- RLS 정책만으로는 부족하다. 아래 권한이 없으면 anon/authenticated 는
-- "401 permission denied for table ..." 를 받고 클라우드 사연·자랑글이 통째로 안 보인다.
-- (2026-12-14 밤 모드 작업 중 실제로 401 이 나서 추가)
grant usage on schema public to anon, authenticated;
grant select on public.memorials, public.posts, public.comments, public.post_likes, public.gifts
  to anon, authenticated;
grant insert, update, delete on public.memorials, public.posts, public.comments, public.post_likes, public.gifts
  to authenticated;
