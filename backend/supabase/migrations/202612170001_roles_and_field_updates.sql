-- Supabase/PostgreSQL migration for Oyo Youth Hub role and field-agent workflows.
-- Apply in Supabase SQL Editor after creating the project.
create table if not exists public.user_roles (
  user_id uuid primary key references auth.users(id) on delete cascade,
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

create index if not exists field_updates_created_at_idx
  on public.field_updates(created_at desc);
create index if not exists field_updates_agent_idx
  on public.field_updates(agent_id, created_at desc);

alter table public.user_roles enable row level security;
alter table public.field_updates enable row level security;

-- The application backend uses its server-side database connection.
-- Direct client access is denied by default; add narrowly scoped policies only
-- if direct Supabase client access is deliberately introduced in a later release.
revoke all on public.user_roles from anon, authenticated;
revoke all on public.field_updates from anon, authenticated;
