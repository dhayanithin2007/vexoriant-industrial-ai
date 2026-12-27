-- Cache auth.uid() once per statement instead of re-evaluating it for each row.
alter policy "profile read own" on public.profiles
  using (id = (select auth.uid()));

alter policy "plant read assigned" on public.plants
  using (exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid())
      and (p.role in ('owner', 'admin') or p.plant_id = plants.id)
  ));

alter policy "equipment read assigned plant" on public.equipment
  using (exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid())
      and (p.role in ('owner', 'admin') or p.plant_id = equipment.plant_id)
  ));

alter policy "telemetry read assigned plant" on public.telemetry
  using (exists (
    select 1
    from public.profiles p
    join public.equipment e on e.plant_id = p.plant_id
    where p.id = (select auth.uid())
      and (p.role in ('owner', 'admin') or e.id = telemetry.equipment_id)
  ));

alter policy "alerts read assigned plant" on public.alerts
  using (exists (
    select 1
    from public.profiles p
    join public.equipment e on e.plant_id = p.plant_id
    where p.id = (select auth.uid())
      and (p.role in ('owner', 'admin') or e.id = alerts.equipment_id)
  ));

alter policy "work orders read assigned plant" on public.maintenance_work_orders
  using (exists (
    select 1
    from public.profiles p
    join public.equipment e on e.plant_id = p.plant_id
    where p.id = (select auth.uid())
      and (p.role in ('owner', 'admin') or e.id = maintenance_work_orders.equipment_id)
  ));

alter policy "alert rules read assigned plant" on public.alert_rules
  using (exists (
    select 1
    from public.profiles p
    join public.equipment e on e.plant_id = p.plant_id
    where p.id = (select auth.uid())
      and (p.role in ('owner', 'admin') or e.id = alert_rules.equipment_id)
  ));

alter policy "audit read admins" on public.audit_logs
  using (exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid())
      and p.role in ('owner', 'admin')
  ));

alter policy "Users manage their own PCB projects" on public.pcb_projects
  using (owner_id = (select auth.uid()))
  with check (owner_id = (select auth.uid()));
