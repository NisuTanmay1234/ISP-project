create extension if not exists pgcrypto;
create table public.cases (
 id uuid primary key default gen_random_uuid(),
 owner_id uuid not null references auth.users(id) on delete cascade,
 case_code text not null,
 status text not null default 'reported' check (status in ('draft','reported','bank_reported','escalation','closed')),
 amount_inr numeric(14,2) check (amount_inr is null or amount_inr >= 0),
 transaction_at timestamptz, bank text, utr text, payee_handle text, scam_type text, payment_method text, ack_number text,
 case_data jsonb not null default '{}'::jsonb, created_at timestamptz not null default now(),
 updated_at timestamptz not null default now(), unique(owner_id,case_code)
);
create index cases_owner_updated_idx on public.cases(owner_id,updated_at desc);
create table public.case_events (
 id uuid primary key default gen_random_uuid(), case_id uuid not null references public.cases(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade, event_type text not null, description text not null,
 metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
create index case_events_case_created_idx on public.case_events(case_id,created_at);
create table public.case_attachments (
 id uuid primary key default gen_random_uuid(), case_id uuid not null references public.cases(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade, storage_path text not null unique,
 original_name text not null, mime_type text not null, byte_size bigint not null check(byte_size>0),
 created_at timestamptz not null default now()
);
create index case_attachments_case_idx on public.case_attachments(case_id);
create table public.study_runs (
 id uuid primary key default gen_random_uuid(), owner_id uuid references auth.users(id) on delete set null,
 session_hash text not null, lang text not null check(lang in ('en','hi')), device text not null check(device in ('phone','computer')),
 proof_kind text not null check(proof_kind in ('sample','manual','none')), finished boolean not null,
 total_s numeric not null check(total_s between 0 and 7200), metrics jsonb not null default '{}'::jsonb,
 created_at timestamptz not null default now()
);
create or replace function public.set_updated_at() returns trigger language plpgsql as $$
begin new.updated_at=now(); return new; end; $$;
create trigger cases_set_updated_at before update on public.cases for each row execute function public.set_updated_at();
alter table public.cases enable row level security;
alter table public.case_events enable row level security;
alter table public.case_attachments enable row level security;
alter table public.study_runs enable row level security;
create policy "case owners can read their cases" on public.cases for select to authenticated using((select auth.uid())=owner_id);
create policy "case owners can create their cases" on public.cases for insert to authenticated with check((select auth.uid())=owner_id);
create policy "case owners can update their cases" on public.cases for update to authenticated using((select auth.uid())=owner_id) with check((select auth.uid())=owner_id);
create policy "case owners can delete their cases" on public.cases for delete to authenticated using((select auth.uid())=owner_id);
create policy "case owners can read their events" on public.case_events for select to authenticated using((select auth.uid())=owner_id);
create policy "case owners can create their events" on public.case_events for insert to authenticated with check((select auth.uid())=owner_id and exists(select 1 from public.cases c where c.id=case_id and c.owner_id=(select auth.uid())));
create policy "case owners can read their attachments" on public.case_attachments for select to authenticated using((select auth.uid())=owner_id);
create policy "case owners can create their attachments" on public.case_attachments for insert to authenticated with check((select auth.uid())=owner_id and exists(select 1 from public.cases c where c.id=case_id and c.owner_id=(select auth.uid())));
create policy "case owners can delete their attachments" on public.case_attachments for delete to authenticated using((select auth.uid())=owner_id);
create policy "signed in users can add anonymous study metrics" on public.study_runs for insert to authenticated with check(owner_id=(select auth.uid()));
create policy "users can read their study metrics" on public.study_runs for select to authenticated using(owner_id=(select auth.uid()));
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values('case-evidence','case-evidence',false,10485760,array['image/png','image/jpeg','image/webp','application/pdf']) on conflict(id) do nothing;
create policy "owners can read their evidence files" on storage.objects for select to authenticated using(bucket_id='case-evidence' and (storage.foldername(name))[1]=(select auth.uid())::text);
create policy "owners can upload their evidence files" on storage.objects for insert to authenticated with check(bucket_id='case-evidence' and (storage.foldername(name))[1]=(select auth.uid())::text);
create policy "owners can delete their evidence files" on storage.objects for delete to authenticated using(bucket_id='case-evidence' and (storage.foldername(name))[1]=(select auth.uid())::text);
