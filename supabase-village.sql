-- 구름별 정원 · 구름마을 집 분양 기록 테이블
-- 추가만 한다: 기존 테이블(memorials/posts/comments/gifts/post_likes/rooms)과 그 데이터는 건드리지 않는다.
-- 실행: Supabase 대시보드 > SQL Editor에 이 파일 전체를 붙여 한 번 실행(여러 번 실행해도 같다).
-- 되돌리기: drop table if exists public.village_houses;   (다른 테이블 영향 없음)
--
-- 규칙(사용자 12-21): 한 사람은 집 한 채만, 한 집에는 한 사람만.
--   house_no 가 기본 키 → 두 사람이 같은 집을 잡을 수 없음
--   user_id 가 unique   → 한 사람이 두 채를 잡을 수 없음

create table if not exists public.village_houses (
  house_no    smallint primary key check (house_no between 1 and 16),
  user_id     uuid not null unique references auth.users(id) on delete cascade,
  created_at  timestamptz not null default now()
);

alter table public.village_houses enable row level security;

-- 누구나(로그인 안 한 손님 포함) 어느 집이 찼는지는 볼 수 있다. 누가 주인인지(user_id)는 로그인한 사람에게만 열고,
-- 그마저 화면에서는 '내 집인지' 확인하는 데만 쓴다.
drop policy if exists "village_houses_select_all" on public.village_houses;
create policy "village_houses_select_all" on public.village_houses for select to anon, authenticated using (true);
-- 분양은 본인 이름으로만
drop policy if exists "village_houses_insert_own" on public.village_houses;
create policy "village_houses_insert_own" on public.village_houses for insert to authenticated with check (auth.uid() = user_id);
-- 집을 내놓는 것도 본인만(바꾸기는 없음: 내놓고 다시 분양)
drop policy if exists "village_houses_delete_own" on public.village_houses;
create policy "village_houses_delete_own" on public.village_houses for delete to authenticated using (auth.uid() = user_id);

revoke all on public.village_houses from anon, authenticated;
grant select (house_no, created_at) on public.village_houses to anon;
grant select (house_no, user_id, created_at), insert (house_no, user_id), delete on public.village_houses to authenticated;

-- 실행 후 확인(행 0개, 정책 3개가 나오면 정상)
-- select count(*) from public.village_houses;
-- select policyname from pg_policies where tablename = 'village_houses';
