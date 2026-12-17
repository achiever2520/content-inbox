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

-- ═══════════════════════════════════════════════════════════════
-- v27: 주간 뉴스레터 구독자 (콘텐츠 인박스 하단 ✉️ 신청 카드)
--   · 누구나(anon) · 로그인 사용자(authenticated) 모두 insert 가능
--   · select 는 service_role 만 — 신청자 이메일을 앱에서 다시 읽지 않습니다(개인정보 보호)
-- ═══════════════════════════════════════════════════════════════
create table if not exists public.newsletter_subscribers (
  id uuid primary key default gen_random_uuid(),
  email text not null,
  user_id uuid references auth.users(id) on delete set null,
  source text not null default 'content-inbox',
  created_at timestamptz not null default now()
);

-- 같은 이메일이 여러 번 쌓이지 않게 (중복 신청은 앱에서 '이미 신청됨'으로 처리)
create unique index if not exists newsletter_subscribers_email_key
  on public.newsletter_subscribers (lower(email));

alter table public.newsletter_subscribers enable row level security;

-- 신청(insert)은 누구나 — 읽기(select)는 service_role 만
create policy "anyone can subscribe" on public.newsletter_subscribers
  for insert to anon, authenticated with check (true);

grant insert on public.newsletter_subscribers to anon, authenticated;
grant select on public.newsletter_subscribers to service_role;
