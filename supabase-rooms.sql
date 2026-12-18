-- 구름별 정원 · room3d 「내 아이 방」 계정 저장 테이블
-- 추가만 한다: 기존 테이블(memorials/posts/comments/gifts/post_likes)과 그 데이터는 건드리지 않는다.
-- 실행: Supabase 대시보드 > SQL Editor에 이 파일 전체를 붙여 한 번 실행(여러 번 실행해도 같다).
-- 되돌리기: drop table if exists public.rooms;   (다른 테이블 영향 없음)

create table if not exists public.rooms (
  user_id      uuid primary key references auth.users(id) on delete cascade,
  memorial_id  text references public.memorials(id) on delete set null,  -- 메인 정원의 내 아이 비석(있으면)
  data         jsonb not null default '{}'::jsonb,   -- 추모함 3단(이름·견종·사진·소품 8칸), 헌화, 강아지 견종·털색, 우편함
  diary        jsonb not null default '{}'::jsonb,   -- 일기장(단별)
  updated_at   timestamptz not null default now(),
  created_at   timestamptz not null default now(),
  constraint rooms_size_chk check (pg_column_size(data) + pg_column_size(diary) <= 2000000)
);

alter table public.rooms enable row level security;

-- 지금은 본인 방만 읽고 쓴다(남의 방 구경·마을은 4단계에서 따로 연다)
drop policy if exists "rooms_select_own" on public.rooms;
create policy "rooms_select_own" on public.rooms for select to authenticated using (auth.uid() = user_id);
drop policy if exists "rooms_insert_own" on public.rooms;
create policy "rooms_insert_own" on public.rooms for insert to authenticated with check (auth.uid() = user_id);
drop policy if exists "rooms_update_own" on public.rooms;
create policy "rooms_update_own" on public.rooms for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
drop policy if exists "rooms_delete_own" on public.rooms;
create policy "rooms_delete_own" on public.rooms for delete to authenticated using (auth.uid() = user_id);

revoke all on public.rooms from anon;
grant select, insert, update, delete on public.rooms to authenticated;

-- 실행 후 확인(행 0개, 정책 4개가 나오면 정상)
-- select count(*) from public.rooms;
-- select policyname from pg_policies where tablename = 'rooms';
