-- 구름별 정원 · 마을 건의함 (12-23)
-- 추가만 한다: 기존 테이블·데이터는 건드리지 않는다. 여러 번 실행해도 같다.
-- 실행: Supabase 대시보드 > SQL Editor에 이 파일 전체를 붙여 한 번 실행.
-- 되돌리기: drop function if exists public.suggest(text); drop table if exists public.suggestions;
--
-- 규칙:
--   · 로그인한 사람만 남긴다(게스트는 화면에서 로그인 안내만). 하루(최근 24시간) 3번까지, 2~500자.
--   · 표는 아무도 직접 읽고 쓰지 못한다(RLS 켜고 정책 없음). 쓰기는 suggest() 함수로만.
--   · 읽기는 관리자만: Supabase 대시보드 > Table Editor > suggestions (대시보드는 RLS를 건너뜀).

create table if not exists public.suggestions (
  id         bigserial primary key,
  user_id    uuid not null references auth.users(id) on delete cascade,
  house_no   int,                                   -- 남긴 사람의 집 번호(있으면). 답장할 때 참고용
  body       text not null check (char_length(body) between 2 and 500),
  created_at timestamptz not null default now()
);
create index if not exists suggestions_user_time on public.suggestions(user_id, created_at desc);

alter table public.suggestions enable row level security;
revoke all on public.suggestions from anon, authenticated;
revoke all on sequence public.suggestions_id_seq from anon, authenticated;

create or replace function public.suggest(msg text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); n int; t text := btrim(coalesce(msg, '')); h int;
begin
  if uid is null then return jsonb_build_object('ok', false, 'why', 'login'); end if;
  if char_length(t) < 2 or char_length(t) > 500 then return jsonb_build_object('ok', false, 'why', 'length'); end if;
  select count(*) into n from public.suggestions where user_id = uid and created_at > now() - interval '24 hours';
  if n >= 3 then return jsonb_build_object('ok', false, 'why', 'max'); end if;
  begin execute 'select house_no from public.village_houses where user_id = $1 limit 1' into h using uid;
  exception when others then h := null; end;
  insert into public.suggestions(user_id, house_no, body) values (uid, h, t);
  return jsonb_build_object('ok', true, 'left', 2 - n);
end; $$;

revoke all on function public.suggest(text) from public, anon;
grant execute on function public.suggest(text) to authenticated;

-- 실행 후 확인: select count(*) from public.suggestions;   (0이 나오면 정상)
