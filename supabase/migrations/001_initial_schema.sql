-- VEXORIANT Industrial AI: Supabase schema
create extension if not exists pgcrypto;

create table if not exists public.plants (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  site_code text unique,
  timezone text not null default 'Asia/Kolkata',
  created_at timestamptz not null default now()
);

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  role text not null default 'operator' check (role in ('owner','admin','engineer','technician','operator','viewer')),
  plant_id uuid references public.plants(id) on delete set null,
  created_at timestamptz not null default now()
);

create table if not exists public.equipment (
  id uuid primary key default gen_random_uuid(),
  plant_id uuid references public.plants(id) on delete cascade,
  name text not null,
  asset_type text not null,
  location text,
  serial_number text unique,
  temperature_limit_c numeric not null default 85,
  vibration_limit_mm_s numeric not null default 6,
  status text not null default 'unknown' check (status in ('healthy','warning','critical','unknown','offline')),
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.telemetry (
  id bigint generated always as identity primary key,
  equipment_id uuid not null references public.equipment(id) on delete cascade,
  temperature_c numeric not null,
  vibration_mm_s numeric not null,
  current_a numeric,
  voltage_v numeric,
  pressure_bar numeric,
  source text not null default 'gateway',
  recorded_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);
create index if not exists telemetry_equipment_recorded_idx on public.telemetry(equipment_id, recorded_at desc);

create table if not exists public.alerts (
  id uuid primary key default gen_random_uuid(),
  equipment_id uuid not null references public.equipment(id) on delete cascade,
  severity text not null check (severity in ('info','warning','critical')),
  title text not null,
  message text,
  status text not null default 'open' check (status in ('open','acknowledged','resolved')),
  source text not null default 'system',
  acknowledged_by uuid references auth.users(id),
  acknowledged_at timestamptz,
  resolved_at timestamptz,
  created_at timestamptz not null default now()
);
create index if not exists alerts_status_created_idx on public.alerts(status, created_at desc);

create table if not exists public.maintenance_work_orders (
  id uuid primary key default gen_random_uuid(),
  equipment_id uuid not null references public.equipment(id) on delete cascade,
  title text not null,
  description text,
  priority text not null default 'medium' check (priority in ('low','medium','high','urgent')),
  status text not null default 'open' check (status in ('open','in_progress','blocked','completed','cancelled')),
  assigned_to uuid references auth.users(id),
  due_at timestamptz,
  created_by uuid references auth.users(id),
  completed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.alert_rules (
  id uuid primary key default gen_random_uuid(),
  equipment_id uuid not null references public.equipment(id) on delete cascade,
  metric text not null check (metric in ('temperature_c','vibration_mm_s','current_a','voltage_v','pressure_bar')),
  operator text not null default '>' check (operator in ('>','>=','<','<=')),
  threshold numeric not null,
  severity text not null default 'warning' check (severity in ('info','warning','critical')),
  enabled boolean not null default true,
  created_at timestamptz not null default now()
);

create table if not exists public.audit_logs (
  id bigint generated always as identity primary key,
  actor_id uuid references auth.users(id),
  action text not null,
  resource_type text not null,
  resource_id text,
  details jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

-- Automatically create a profile when a new Supabase Auth user registers.
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public
as $$
begin
  insert into public.profiles (id, full_name)
  values (new.id, coalesce(new.raw_user_meta_data->>'full_name', split_part(new.email,'@',1)))
  on conflict (id) do nothing;
  return new;
end;
$$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
for each row execute procedure public.handle_new_user();

alter table public.plants enable row level security;
alter table public.profiles enable row level security;
alter table public.equipment enable row level security;
alter table public.telemetry enable row level security;
alter table public.alerts enable row level security;
alter table public.maintenance_work_orders enable row level security;
alter table public.alert_rules enable row level security;
alter table public.audit_logs enable row level security;

-- Users can read their own profile; service-role backend performs controlled writes.
create policy "profile read own" on public.profiles for select to authenticated using (id = auth.uid());
create policy "plant read assigned" on public.plants for select to authenticated using (
  exists (select 1 from public.profiles p where p.id = auth.uid() and (p.role in ('owner','admin') or p.plant_id = plants.id))
);
create policy "equipment read assigned plant" on public.equipment for select to authenticated using (
  exists (select 1 from public.profiles p where p.id = auth.uid() and (p.role in ('owner','admin') or p.plant_id = equipment.plant_id))
);
create policy "telemetry read assigned plant" on public.telemetry for select to authenticated using (
  exists (select 1 from public.profiles p join public.equipment e on e.plant_id=p.plant_id where p.id=auth.uid() and (p.role in ('owner','admin') or e.id=telemetry.equipment_id))
);
create policy "alerts read assigned plant" on public.alerts for select to authenticated using (
  exists (select 1 from public.profiles p join public.equipment e on e.plant_id=p.plant_id where p.id=auth.uid() and (p.role in ('owner','admin') or e.id=alerts.equipment_id))
);
create policy "work orders read assigned plant" on public.maintenance_work_orders for select to authenticated using (
  exists (select 1 from public.profiles p join public.equipment e on e.plant_id=p.plant_id where p.id=auth.uid() and (p.role in ('owner','admin') or e.id=maintenance_work_orders.equipment_id))
);
create policy "alert rules read assigned plant" on public.alert_rules for select to authenticated using (
  exists (select 1 from public.profiles p join public.equipment e on e.plant_id=p.plant_id where p.id=auth.uid() and (p.role in ('owner','admin') or e.id=alert_rules.equipment_id))
);
create policy "audit read admins" on public.audit_logs for select to authenticated using (
  exists (select 1 from public.profiles p where p.id=auth.uid() and p.role in ('owner','admin'))
);

-- The service-role key is used only by the private FastAPI server, never by the browser.
