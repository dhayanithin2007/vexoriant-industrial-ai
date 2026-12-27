-- Keep a single active threshold alert per asset.
-- Advisory locking makes the check-and-update atomic for concurrent gateway samples.
create or replace function public.upsert_threshold_alert(
  p_equipment_id uuid,
  p_severity text,
  p_title text,
  p_message text
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  existing_alert_id uuid;
  saved_alert_id uuid;
  was_created boolean := false;
begin
  if p_severity not in ('warning', 'critical') then
    raise exception 'Unsupported threshold alert severity';
  end if;

  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_equipment_id::text, 0));

  select id
    into existing_alert_id
    from public.alerts
   where equipment_id = p_equipment_id
     and source = 'threshold_engine'
     and status = 'open'
   order by created_at desc
   limit 1
   for update;

  if existing_alert_id is not null then
    update public.alerts
       set severity = p_severity,
           title = p_title,
           message = p_message
     where id = existing_alert_id
     returning id into saved_alert_id;
  else
    insert into public.alerts (equipment_id, severity, title, message, status, source)
    values (p_equipment_id, p_severity, p_title, p_message, 'open', 'threshold_engine')
    returning id into saved_alert_id;
    was_created := true;
  end if;

  return jsonb_build_object(
    'alert_id', saved_alert_id,
    'created', was_created,
    'status', 'open'
  );
end;
$$;

revoke all on function public.upsert_threshold_alert(uuid, text, text, text) from public;
revoke all on function public.upsert_threshold_alert(uuid, text, text, text) from anon;
revoke all on function public.upsert_threshold_alert(uuid, text, text, text) from authenticated;
grant execute on function public.upsert_threshold_alert(uuid, text, text, text) to service_role;
