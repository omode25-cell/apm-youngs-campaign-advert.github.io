# Live March & Community Media

This is an additive route at `/live-march/`. The existing home page and its approved design are not replaced.

## Configure
1. Deploy the API and set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_DB_URL` as backend environment variables.
2. Set the public frontend values `apiBaseUrl`, `supabaseUrl`, and `supabaseAnonKey` in `site/assets/js/config.js`. Only the Supabase public/anon key belongs in browser configuration. Never put a service-role key or admin token in the frontend.
3. Apply `supabase/migrations/202612210001_live_march_media.sql` to the same Supabase project.
4. Configure Supabase Auth email/password sign-up and email confirmation. Create member accounts normally. Assign the organiser's Supabase user UUID the `coordinator` or `administrator` role using the existing secure role-assignment process.
5. The organiser signs in and adds a supported YouTube, Vimeo or Facebook Live URL in the Live Broadcast panel. The URL is saved in the database; the public page reads it.
6. Run backend tests and verify an authenticated upload, owner edit/delete, public feed paging, moderation and live-link permissions in staging before public use.

## Behaviour and safeguards
- Images up to 20 MB and videos up to 500 MB; one file per upload. Storage uploads stream progress into a visible queue.
- New uploads are private to the uploader's dashboard and enter `pending` moderation. A reviewer/coordinator/administrator can publish, hide or reject them through the moderation API.
- Public feed returns published items only, 12 at a time, with an older-ID cursor. The browser preserves its scroll position and checks for new items every 30 seconds; it never replaces the feed automatically while someone is reading.
- Supabase Storage bucket `march-media` is public-read and authenticated-write to a folder named with the uploader's own UUID. The SQL migration creates the bucket and owner-folder policies.
- The current frontend provides upload, caption edit and remove. Removal deletes the metadata row and then the user's storage object.
- The feed shows only approved media. User uploads are never automatically public.
- The public video embed supports YouTube, Vimeo and Facebook video/live URLs. Some Facebook streams require the source page's public embed permissions.
