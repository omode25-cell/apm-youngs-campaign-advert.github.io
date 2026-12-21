-- Live March and member media library.
-- Create the bucket and enforce user-owned object paths in Supabase Storage.
create table if not exists public.media_posts (
  id bigserial primary key,
  user_id uuid not null,
  object_path text not null unique,
  media_type text not null check (media_type in ('photo','video')),
  content_type text not null,
  caption text not null default '',
  alt_text text,
  status text not null default 'pending' check (status in ('pending','published','hidden','rejected')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists media_posts_public_feed_idx on public.media_posts(status, id desc);
create index if not exists media_posts_user_idx on public.media_posts(user_id, id desc);
create table if not exists public.media_settings (
  setting_key text primary key,
  setting_value text not null default '',
  updated_by uuid,
  updated_at timestamptz not null default now()
);
alter table public.media_posts enable row level security;
alter table public.media_settings enable row level security;
revoke all on public.media_posts, public.media_settings from anon, authenticated;
insert into storage.buckets (id,name,public,file_size_limit,allowed_mime_types)
values ('march-media','march-media',true,524288000,
  array['image/jpeg','image/png','image/webp','image/gif','video/mp4','video/webm','video/quicktime'])
on conflict (id) do update set public=true,file_size_limit=524288000,
  allowed_mime_types=excluded.allowed_mime_types;
drop policy if exists "march media authenticated upload own folder" on storage.objects;
create policy "march media authenticated upload own folder" on storage.objects
for insert to authenticated with check (
  bucket_id='march-media' and (storage.foldername(name))[1]=auth.uid()::text
);
drop policy if exists "march media public read" on storage.objects;
create policy "march media public read" on storage.objects
for select to anon,authenticated using (bucket_id='march-media');
drop policy if exists "march media owner delete" on storage.objects;
create policy "march media owner delete" on storage.objects
for delete to authenticated using (
  bucket_id='march-media' and (storage.foldername(name))[1]=auth.uid()::text
);
