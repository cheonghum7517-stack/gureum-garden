-- 구름별 정원 · 방 놀러 가기 (2026-12-21 사용자 결정 #5: 링크로 방 놀러 가기 · 하트·토닥 · 랭킹 없음)
-- 추가만 한다: 기존 테이블(memorials/posts/comments/gifts/post_likes/rooms/village_houses)과 그 데이터는 건드리지 않는다.
-- 먼저 supabase-rooms.sql, supabase-village.sql 이 실행돼 있어야 한다(rooms·village_houses 를 읽는다).
-- 실행: Supabase 대시보드 > SQL Editor에 이 파일 전체를 붙여 한 번 실행(여러 번 실행해도 같다).
-- 되돌리기:
--   drop function if exists public.house_room(smallint), public.house_cheers(smallint), public.house_cheer(smallint,text),
--        public.house_guestbook_list(smallint);
--   drop table if exists public.room_cheers, public.house_guestbook;
--
-- 규칙(사용자 12-20): 손님은 방 구경과 추모 방명록만. 꾸미기·밥 주기·소유권은 집주인만.
--   · 남의 방은 house_room() 으로 '읽기만' 한다 — rooms 표는 여전히 본인 행만 읽고 쓴다(RLS 그대로)
--   · 일기장(rooms.diary)과 집주인 기기 방명록(data.guest)은 손님에게 내보내지 않는다
--   · 하트·토닥은 집마다 하루 한 번씩(본인 집 제외), 쓰기는 house_cheer() 함수로만
--   · 추모 방명록은 로그인한 사람만 쓰고, 지우기는 쓴 사람이나 그 집 주인만

-- 1) 하트·토닥
create table if not exists public.room_cheers (
  house_no   smallint not null check (house_no between 1 and 16),
  user_id    uuid not null references auth.users(id) on delete cascade,
  kind       text not null check (kind in ('heart','pat')),
  day        date not null default ((now() at time zone 'Asia/Seoul')::date),
  created_at timestamptz not null default now(),
  primary key (house_no, user_id, kind, day)
);
alter table public.room_cheers enable row level security;
drop policy if exists "room_cheers_select_own" on public.room_cheers;
create policy "room_cheers_select_own" on public.room_cheers for select to authenticated using (auth.uid() = user_id);
revoke all on public.room_cheers from anon, authenticated;
grant select on public.room_cheers to authenticated;      -- 쓰기는 아래 함수로만

-- 2) 추모 방명록
create table if not exists public.house_guestbook (
  id         bigint generated always as identity primary key,
  house_no   smallint not null check (house_no between 1 and 16),
  user_id    uuid not null references auth.users(id) on delete cascade,
  name       text not null check (char_length(name) between 1 and 12),
  body       text not null check (char_length(body) between 1 and 200),
  day        date not null default ((now() at time zone 'Asia/Seoul')::date),
  created_at timestamptz not null default now()
);
create index if not exists house_guestbook_house_idx on public.house_guestbook (house_no, created_at desc);
create unique index if not exists house_guestbook_daily on public.house_guestbook (house_no, user_id, day);   -- 한 집에 하루 한 줄
alter table public.house_guestbook enable row level security;
drop policy if exists "house_guestbook_insert_own" on public.house_guestbook;
create policy "house_guestbook_insert_own" on public.house_guestbook for insert to authenticated
  with check (auth.uid() = user_id and exists (select 1 from public.village_houses h where h.house_no = house_guestbook.house_no));
-- 지우기는 쓴 사람·집주인만. Postgres는 where가 있는 delete에 읽기 정책도 요구해서 같은 조건의 읽기 정책을 둔다(열은 id·house_no만 열림)
drop policy if exists "house_guestbook_select_mine" on public.house_guestbook;
create policy "house_guestbook_select_mine" on public.house_guestbook for select to authenticated
  using (auth.uid() = user_id
     or exists (select 1 from public.village_houses h where h.house_no = house_guestbook.house_no and h.user_id = auth.uid()));
drop policy if exists "house_guestbook_delete" on public.house_guestbook;
create policy "house_guestbook_delete" on public.house_guestbook for delete to authenticated
  using (auth.uid() = user_id
     or exists (select 1 from public.village_houses h where h.house_no = house_guestbook.house_no and h.user_id = auth.uid()));
revoke all on public.house_guestbook from anon, authenticated;
grant insert (house_no, user_id, name, body), delete on public.house_guestbook to authenticated;   -- 읽기는 아래 함수로만(누가 썼는지 id는 안 보임)
grant select (id, house_no) on public.house_guestbook to authenticated;   -- 지우기(where id=…)에 필요한 열만. 읽기 정책이 없어 행은 안 보인다

-- 3) 남의 방 읽기(손님 포함). 추모함·헌화·강아지 모습만, 일기장·기기 방명록은 빼고.
create or replace function public.house_room(p_house smallint)
returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object(
    'house_no', h.house_no,
    'has_room', r.user_id is not null,
    'mine', (auth.uid() is not null and h.user_id = auth.uid()),
    'shelf', r.data -> 'shelf',
    'flowers', r.data -> 'flowers',
    'dog', r.data -> 'dog',
    'updated_at', r.updated_at)
  from public.village_houses h
  left join public.rooms r on r.user_id = h.user_id
  where h.house_no = p_house;
$$;

-- 4) 하트·토닥 수(오늘·모두)
create or replace function public.house_cheers(p_house smallint)
returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object(
    'heart', count(*) filter (where kind = 'heart'),
    'pat',   count(*) filter (where kind = 'pat'),
    'heart_today', count(*) filter (where kind = 'heart' and day = (now() at time zone 'Asia/Seoul')::date),
    'pat_today',   count(*) filter (where kind = 'pat' and day = (now() at time zone 'Asia/Seoul')::date),
    'me_heart', coalesce(bool_or(kind = 'heart' and user_id = auth.uid() and day = (now() at time zone 'Asia/Seoul')::date), false),
    'me_pat',   coalesce(bool_or(kind = 'pat'   and user_id = auth.uid() and day = (now() at time zone 'Asia/Seoul')::date), false))
  from public.room_cheers where house_no = p_house;
$$;

-- 5) 하트·토닥 남기기 — 로그인한 손님만, 본인 집 제외, 하루 한 번씩(두 번째는 조용히 무시)
create or replace function public.house_cheer(p_house smallint, p_kind text)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare v_owner uuid;
begin
  if auth.uid() is null then raise exception 'login required'; end if;
  if p_kind not in ('heart','pat') then raise exception 'bad kind'; end if;
  select user_id into v_owner from public.village_houses where house_no = p_house;
  if v_owner is null then raise exception 'empty house'; end if;
  if v_owner = auth.uid() then raise exception 'own house'; end if;
  insert into public.room_cheers (house_no, user_id, kind) values (p_house, auth.uid(), p_kind)
  on conflict do nothing;
  return public.house_cheers(p_house);
end $$;

-- 6) 방명록 읽기(최근 50줄). 쓴 사람 id 대신 '내가 쓴 줄인지'·'지울 수 있는지'만 알려 준다.
create or replace function public.house_guestbook_list(p_house smallint)
returns table (id bigint, name text, body text, created_at timestamptz, mine boolean, can_delete boolean)
language sql stable security definer set search_path = public as $$
  select g.id, g.name, g.body, g.created_at,
         (auth.uid() is not null and g.user_id = auth.uid()),
         (auth.uid() is not null and (g.user_id = auth.uid()
            or exists (select 1 from public.village_houses h where h.house_no = g.house_no and h.user_id = auth.uid())))
  from public.house_guestbook g
  where g.house_no = p_house
  order by g.created_at desc
  limit 50;
$$;

revoke all on function public.house_room(smallint), public.house_cheers(smallint), public.house_guestbook_list(smallint) from public;
grant execute on function public.house_room(smallint), public.house_cheers(smallint), public.house_guestbook_list(smallint) to anon, authenticated;
revoke all on function public.house_cheer(smallint,text) from public, anon;   -- Supabase는 새 함수에 anon 실행 권한을 기본으로 주므로 손님(로그인 안 함)에게서 따로 뺀다
grant execute on function public.house_cheer(smallint,text) to authenticated;

-- 실행 후 확인(표 2개 행 0, 정책 4개)
-- select count(*) from public.room_cheers; select count(*) from public.house_guestbook;
-- select tablename, policyname from pg_policies where tablename in ('room_cheers','house_guestbook');
