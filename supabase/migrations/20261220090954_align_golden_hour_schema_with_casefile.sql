alter table public.cases
 add column if not exists case_id text,
 add column if not exists reported_at timestamptz,
 add column if not exists deadlines jsonb not null default '{}'::jsonb,
 add column if not exists bank_reported_on date,
 add column if not exists bank_reference text,
 add column if not exists victim jsonb not null default '{}'::jsonb,
 add column if not exists officer_notes text,
 add column if not exists history jsonb not null default '[]'::jsonb;
create unique index if not exists cases_owner_case_id_uidx on public.cases(owner_id,case_id) where case_id is not null;
create index if not exists cases_status_updated_idx on public.cases(owner_id,status,updated_at desc);
alter table public.case_attachments alter column case_id drop not null;
alter table public.study_runs
 add column if not exists ready_to_call_s numeric check(ready_to_call_s is null or ready_to_call_s between 0 and 7200),
 add column if not exists step_s jsonb not null default '[]'::jsonb,
 add column if not exists backs integer not null default 0 check(backs between 0 and 500),
 add column if not exists help_opens integer not null default 0 check(help_opens between 0 and 500),
 add column if not exists ease smallint check(ease is null or ease between 1 and 7);
drop policy if exists "signed in users can add anonymous study metrics" on public.study_runs;
drop policy if exists "users can read their study metrics" on public.study_runs;
create policy "anonymous study submissions contain no account id" on public.study_runs for insert to anon with check(owner_id is null);
create policy "signed-in study submissions belong to the caller" on public.study_runs for insert to authenticated with check(owner_id=(select auth.uid()));
create policy "users can read their own study metrics" on public.study_runs for select to authenticated using(owner_id=(select auth.uid()));
update storage.buckets set file_size_limit=5242880,allowed_mime_types=array['image/png','image/jpeg','image/webp','application/pdf'] where id='case-evidence';
grant select,insert,update,delete on public.cases to authenticated;
grant select,insert on public.case_events to authenticated;
grant select,insert,delete on public.case_attachments to authenticated;
grant insert on public.study_runs to anon,authenticated;
grant select on public.study_runs to authenticated;
