-- Supabase PostgreSQL schema for Ibadan Anthem / Oyo Youth Creative Hub.
-- Apply this migration in Supabase SQL Editor or through Supabase CLI migrations.
-- The API and scheduled Meta worker connect using SUPABASE_DB_URL (server-side only).

create table if not exists public.participants (
  id bigserial primary key,
  name text not null,
  email text not null,
  lga text,
  interest text not null,
  message text,
  consent boolean not null,
  privacy_notice_version text not null,
  created_at timestamptz not null default now()
);
create index if not exists participants_created_at_idx on public.participants(created_at desc);

create table if not exists public.feedback (
  id bigserial primary key,
  category text not null,
  message text not null,
  consent boolean not null,
  status text not null default 'pending',
  created_at timestamptz not null default now()
);
create index if not exists feedback_created_at_idx on public.feedback(created_at desc);
create index if not exists feedback_status_created_at_idx on public.feedback(status, created_at desc);

create table if not exists public.meta_social_snapshots (
  id bigserial primary key,
  payload jsonb not null,
  checked_at timestamptz not null default now(),
  data_as_of timestamptz
);
create index if not exists meta_social_snapshots_checked_at_idx on public.meta_social_snapshots(checked_at desc);

create table if not exists public.user_roles (
  user_id uuid primary key,
  role text not null check (role in ('member','field_agent','coordinator','reviewer','administrator')),
  lga text,
  active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.field_updates (
  id bigserial primary key,
  agent_id uuid not null references public.user_roles(user_id),
  category text not null,
  lga text not null,
  ward text,
  message text not null,
  status text not null default 'submitted'
    check (status in ('submitted','reviewed','resolved','rejected')),
  created_at timestamptz not null default now()
);
create index if not exists field_updates_created_at_idx on public.field_updates(created_at desc);
create index if not exists field_updates_agent_idx on public.field_updates(agent_id, created_at desc);

-- The app server uses the Supabase database connection as a trusted backend.
-- Keep application tables unavailable to anonymous browser clients by default.
alter table public.participants enable row level security;
alter table public.feedback enable row level security;
alter table public.meta_social_snapshots enable row level security;
alter table public.user_roles enable row level security;
alter table public.field_updates enable row level security;

revoke all on public.participants, public.feedback, public.meta_social_snapshots,
  public.user_roles, public.field_updates from anon, authenticated;
