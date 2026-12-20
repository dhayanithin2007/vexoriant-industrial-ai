-- VEXORIANT API key management
create table if not exists public.api_keys (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 name text not null check (char_length(name) between 2 and 80),
 key_prefix text not null,
 key_hash text not null unique,
 last_four text not null,
 last_used_at timestamptz,
 expires_at timestamptz,
 revoked_at timestamptz,
 created_at timestamptz not null default now()
);
create index if not exists api_keys_user_created_idx on public.api_keys(user_id, created_at desc);
alter table public.api_keys enable row level security;
-- No public policies: only the private service-role backend can access key hashes.
