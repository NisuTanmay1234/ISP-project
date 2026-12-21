alter table public.cases alter column case_id set not null;
create index if not exists case_events_owner_idx on public.case_events(owner_id);
create index if not exists case_attachments_owner_idx on public.case_attachments(owner_id);
create index if not exists study_runs_owner_idx on public.study_runs(owner_id);
create or replace function public.set_updated_at()
returns trigger language plpgsql set search_path = '' as $$
begin new.updated_at=pg_catalog.now(); return new; end; $$;
-- Only some projects have this helper (it came from a dashboard setting); skip it where it doesn't exist.
do $$ begin
  if to_regprocedure('public.rls_auto_enable()') is not null then
    revoke execute on function public.rls_auto_enable() from public,anon,authenticated;
  end if;
end $$;
