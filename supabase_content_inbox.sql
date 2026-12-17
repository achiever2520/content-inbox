-- 콘텐츠 인박스 전용 테이블 (memo_inbox · hookpod 데이터와 완전 분리)
-- Supabase → SQL Editor 에 붙여넣고 한 번 실행하면 됩니다.
-- 실행 후 앱 설정에서 '지금 동기화'를 한 번 누르면 자동으로 이 테이블에 저장됩니다.

create table if not exists public.content_inbox_states (
  user_id uuid primary key references auth.users(id) on delete cascade,
  state jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.content_inbox_states enable row level security;

-- 로그인한 사용자에게 테이블 권한 부여 (RLS 정책과 함께 동작 — 본인 행만)
grant select, insert, update on public.content_inbox_states to authenticated;

-- 본인 행만 읽고/쓰고/고칠 수 있게 (앱은 publishable(anon) 키로 접근)
create policy "own content select" on public.content_inbox_states
  for select using (auth.uid() = user_id);

create policy "own content insert" on public.content_inbox_states
  for insert with check (auth.uid() = user_id);

create policy "own content update" on public.content_inbox_states
  for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- (선택) 인덱스: user_id가 PK라 별도 인덱스는 필요 없습니다.
