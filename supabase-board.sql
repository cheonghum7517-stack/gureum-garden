-- 구름별 정원 · 꼬순내 게시판 (12-23)
-- 추가만 한다: 옛 메인의 posts/comments/post_likes 표와 데이터는 건드리지 않고, 새 표는 board_ 로 시작한다.
-- 실행: Supabase 대시보드 > SQL Editor에 이 파일 전체를 붙여 한 번 실행(여러 번 실행해도 같다).
--       paw_wallets 표(supabase-wallet.sql, 12-23 판)가 먼저 있어야 한다.
-- 되돌리기(글·사진 기록이 지워짐):
--   drop function if exists public.board_post(text,text), public.board_like(bigint), public.board_comment(bigint,text),
--     public.board_del_comment(bigint), public.board_del_post(bigint), public.board_report(bigint);
--   drop table if exists public.board_reports, public.board_likes, public.board_comments, public.board_posts;
--
-- 규칙(12-23 청훈):
--   · 누구나(게스트도) 읽는다. 글·좋아요·댓글·신고는 로그인한 사람만, 표에 직접 쓰지 못하고 아래 함수로만.
--   · 좋아요: 한 사람이 한 글에 한 번(취소 없음), 내 글엔 못 누름. 좋아요 1개마다 글쓴이 발도장 +1, 하루 상한 없음("상한 빼고 가").
--   · 글은 한 사람이 하루(한국 날짜)에 1개, 댓글은 한 사람이 글 하나에 1개(12-23 청훈). 글 500자, 댓글 300자.
--   · 사진은 화면에서 줄여(긴 변 1080px webp) 'board' 저장소에 내 폴더(<내 id>/...)로만 올린다. 한 장 400KB까지.
--   · 신고 3번이면 글이 자동으로 숨겨진다(관리자가 대시보드에서 hidden=false 로 되살릴 수 있음).
--   · 내 글은 지울 수 있고, 내 글에 달린 댓글도 내가 지울 수 있다. 내 댓글은 어디서든 지울 수 있다.

create table if not exists public.board_posts (
  id         bigserial primary key,
  user_id    uuid not null references auth.users(id) on delete cascade,
  house_no   int,
  body       text not null default '' check (char_length(body) <= 500),
  photo      text check (photo is null or char_length(photo) <= 200),   -- 'board' 저장소 안 경로
  like_n     int not null default 0,
  comment_n  int not null default 0,
  report_n   int not null default 0,
  hidden     boolean not null default false,
  created_at timestamptz not null default now()
);
create index if not exists board_posts_time on public.board_posts(created_at desc) where not hidden;
create index if not exists board_posts_user on public.board_posts(user_id, created_at desc);
create index if not exists board_posts_hot on public.board_posts(like_n desc, created_at desc) where not hidden;   -- 인기순

create table if not exists public.board_comments (
  id         bigserial primary key,
  post_id    bigint not null references public.board_posts(id) on delete cascade,
  user_id    uuid not null references auth.users(id) on delete cascade,
  house_no   int,
  body       text not null check (char_length(body) between 1 and 300),
  created_at timestamptz not null default now()
);
create index if not exists board_comments_post on public.board_comments(post_id, created_at);
create index if not exists board_comments_user on public.board_comments(user_id, created_at desc);

create table if not exists public.board_likes (
  post_id    bigint not null references public.board_posts(id) on delete cascade,
  user_id    uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (post_id, user_id)
);

create table if not exists public.board_reports (
  post_id    bigint not null references public.board_posts(id) on delete cascade,
  user_id    uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (post_id, user_id)
);

alter table public.board_posts    enable row level security;
alter table public.board_comments enable row level security;
alter table public.board_likes    enable row level security;
alter table public.board_reports  enable row level security;
revoke all on public.board_posts, public.board_comments, public.board_likes, public.board_reports from anon, authenticated;
grant select on public.board_posts, public.board_comments to anon, authenticated;
grant select on public.board_likes to authenticated;

drop policy if exists "board_posts_read" on public.board_posts;
create policy "board_posts_read" on public.board_posts for select to anon, authenticated using (not hidden);
drop policy if exists "board_comments_read" on public.board_comments;
create policy "board_comments_read" on public.board_comments for select to anon, authenticated
  using (exists (select 1 from public.board_posts p where p.id = post_id and not p.hidden));
drop policy if exists "board_likes_read_own" on public.board_likes;
create policy "board_likes_read_own" on public.board_likes for select to authenticated using (user_id = auth.uid());

-- 사진 저장소: 누구나 보기, 로그인한 사람은 자기 폴더에만 올리고 지우기
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('board', 'board', true, 409600, array['image/webp', 'image/jpeg'])
on conflict (id) do update set public = true, file_size_limit = 409600, allowed_mime_types = array['image/webp', 'image/jpeg'];
drop policy if exists "board_photo_read" on storage.objects;
create policy "board_photo_read" on storage.objects for select to anon, authenticated using (bucket_id = 'board');
drop policy if exists "board_photo_insert_own" on storage.objects;
create policy "board_photo_insert_own" on storage.objects for insert to authenticated
  with check (bucket_id = 'board' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "board_photo_delete_own" on storage.objects;
create policy "board_photo_delete_own" on storage.objects for delete to authenticated
  using (bucket_id = 'board' and (storage.foldername(name))[1] = auth.uid()::text);

create or replace function public.board_house(uid uuid) returns int language plpgsql security definer set search_path = public as $$
declare h int;
begin
  begin execute 'select house_no from public.village_houses where user_id = $1 limit 1' into h using uid;
  exception when others then h := null; end;
  return h;
end; $$;
revoke all on function public.board_house(uuid) from public, anon, authenticated;

create or replace function public.board_post(msg text, pic text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); n int; t text := btrim(coalesce(msg, '')); p text := nullif(btrim(coalesce(pic, '')), ''); nid bigint;
begin
  if uid is null then return jsonb_build_object('ok', false, 'why', 'login'); end if;
  if char_length(t) > 500 then return jsonb_build_object('ok', false, 'why', 'length'); end if;
  if t = '' and p is null then return jsonb_build_object('ok', false, 'why', 'empty'); end if;
  if p is not null and (p not like uid::text || '/%' or p like '%..%' or char_length(p) > 200) then
    return jsonb_build_object('ok', false, 'why', 'photo'); end if;
  select count(*) into n from public.board_posts
   where user_id = uid and (created_at at time zone 'Asia/Seoul')::date = (now() at time zone 'Asia/Seoul')::date;
  if n >= 1 then return jsonb_build_object('ok', false, 'why', 'max'); end if;
  insert into public.board_posts(user_id, house_no, body, photo) values (uid, public.board_house(uid), t, p) returning id into nid;
  return jsonb_build_object('ok', true, 'id', nid);
end; $$;

create or replace function public.board_like(pid bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); author uuid; added int;
begin
  if uid is null then return jsonb_build_object('ok', false, 'why', 'login'); end if;
  select user_id into author from public.board_posts where id = pid and not hidden;
  if author is null then return jsonb_build_object('ok', false, 'why', 'gone'); end if;
  if author = uid then return jsonb_build_object('ok', false, 'why', 'own'); end if;
  insert into public.board_likes(post_id, user_id) values (pid, uid) on conflict do nothing;
  get diagnostics added = row_count;
  if added = 0 then return jsonb_build_object('ok', false, 'why', 'already'); end if;
  update public.board_posts set like_n = like_n + 1 where id = pid;
  insert into public.paw_wallets(user_id) values (author) on conflict (user_id) do nothing;
  update public.paw_wallets set kk = kk + 1, updated_at = now(),                            -- 글쓴이 발도장 +1, 받은 좋아요 수 +1(칭호)
    prof = jsonb_set(prof || jsonb_build_object('cnt', coalesce(prof -> 'cnt', '{}'::jsonb)), '{cnt,like}',
                     to_jsonb(coalesce((prof -> 'cnt' ->> 'like')::int, 0) + 1))
   where user_id = author;
  return jsonb_build_object('ok', true, 'like_n', (select like_n from public.board_posts where id = pid));
end; $$;

create or replace function public.board_comment(pid bigint, msg text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); n int; t text := btrim(coalesce(msg, '')); nid bigint;
begin
  if uid is null then return jsonb_build_object('ok', false, 'why', 'login'); end if;
  if char_length(t) < 1 or char_length(t) > 300 then return jsonb_build_object('ok', false, 'why', 'length'); end if;
  if not exists (select 1 from public.board_posts where id = pid and not hidden) then return jsonb_build_object('ok', false, 'why', 'gone'); end if;
  if exists (select 1 from public.board_comments where post_id = pid and user_id = uid) then
    return jsonb_build_object('ok', false, 'why', 'one comment'); end if;
  insert into public.board_comments(post_id, user_id, house_no, body) values (pid, uid, public.board_house(uid), t) returning id into nid;
  update public.board_posts set comment_n = comment_n + 1 where id = pid;
  return jsonb_build_object('ok', true, 'id', nid);
end; $$;

create or replace function public.board_del_comment(cid bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); c record;
begin
  if uid is null then return jsonb_build_object('ok', false, 'why', 'login'); end if;
  select bc.post_id, bc.user_id as cu, bp.user_id as pu into c
    from public.board_comments bc join public.board_posts bp on bp.id = bc.post_id where bc.id = cid;
  if c is null then return jsonb_build_object('ok', false, 'why', 'gone'); end if;
  if uid <> c.cu and uid <> c.pu then return jsonb_build_object('ok', false, 'why', 'not mine'); end if;
  delete from public.board_comments where id = cid;
  update public.board_posts set comment_n = greatest(0, comment_n - 1) where id = c.post_id;
  return jsonb_build_object('ok', true);
end; $$;

create or replace function public.board_del_post(pid bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); p text;
begin
  if uid is null then return jsonb_build_object('ok', false, 'why', 'login'); end if;
  delete from public.board_posts where id = pid and user_id = uid returning photo into p;
  if not found then return jsonb_build_object('ok', false, 'why', 'not mine'); end if;
  return jsonb_build_object('ok', true, 'photo', p);       -- 사진 파일은 화면이 저장소에서 지운다(내 폴더라 지울 수 있음)
end; $$;

create or replace function public.board_report(pid bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); added int;
begin
  if uid is null then return jsonb_build_object('ok', false, 'why', 'login'); end if;
  if not exists (select 1 from public.board_posts where id = pid) then return jsonb_build_object('ok', false, 'why', 'gone'); end if;
  insert into public.board_reports(post_id, user_id) values (pid, uid) on conflict do nothing;
  get diagnostics added = row_count;
  if added = 0 then return jsonb_build_object('ok', false, 'why', 'already'); end if;
  update public.board_posts set report_n = report_n + 1, hidden = (report_n + 1 >= 3) or hidden where id = pid;
  return jsonb_build_object('ok', true);
end; $$;

revoke all on function public.board_post(text,text), public.board_like(bigint), public.board_comment(bigint,text),
  public.board_del_comment(bigint), public.board_del_post(bigint), public.board_report(bigint) from public, anon;
grant execute on function public.board_post(text,text), public.board_like(bigint), public.board_comment(bigint,text),
  public.board_del_comment(bigint), public.board_del_post(bigint), public.board_report(bigint) to authenticated;

-- 실행 후 확인: select count(*) from public.board_posts;   (0이 나오면 정상)
--             select id, public from storage.buckets where id = 'board';   (true 가 나오면 정상)
