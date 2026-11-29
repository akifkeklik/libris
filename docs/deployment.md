# Deployment

`main` deploys to Vercel (web) and Render (API). Database migrations are applied by hand, in order, never automatically; see [supabase_setup.md](supabase_setup.md). Back up first.

Migrations 09, 10, 13 and 16–21 and the catalogue write lockdown (`hardening/01c`) are applied in production.

## Still open

**Database**
- Run `backend/scripts/hardening/04_DRAFT_harden_vector_rpcs.sql`. It pins `search_path` and caps `match_count` on `match_query_embeddings`, creates the missing `match_book_embeddings`, and grants EXECUTE only to `anon`, `authenticated` and `service_role`. Expect the notice that both functions are active. Rollback: `04_DRAFT_harden_vector_rpcs_rollback.sql`.

**Render**
- `APP_URL` (the unsubscribe redirect needs it).
- Optional: `VAPID_PUBLIC_KEY`, `FSRS_ENABLED`, `SENTRY_DSN`.

**Sign-in**
- Google: enable the Supabase provider and set `NEXT_PUBLIC_AUTH_GOOGLE_ENABLED`.
- Supabase redirect URLs: `/auth/callback`, `/reset-password`.

**After release**
- `/api/health` and `/api/health/ready` return 200.
- One test account end to end: sign up → note → review → import → export → delete account.

## Reminders

Built and switched off (`NEXT_PUBLIC_REMINDERS_ENABLED=false`). To turn them on:

1. Migrations `17_reminders.sql` and `18_push_and_events.sql` (already applied).
2. Give the worker role a login: `ALTER ROLE reminder_worker LOGIN PASSWORD '<strong password>';` and use its **pooler** connection string as `REMINDER_DB_URL`. The role can read only who is due right now and the send log, never notes or cards.
3. Resend: verify the sending domain (SPF/DKIM) and create an API key.
4. Web Push (optional): `python -m backend.scripts.generate_vapid_keys`. Public key → Render `VAPID_PUBLIC_KEY`; private key → GitHub secret `VAPID_PRIVATE_KEY`; `VAPID_SUBJECT` = `mailto:<you>`.
5. GitHub Actions secrets: `REMINDER_DB_URL`, `RESEND_API_KEY`, `REMINDER_FROM`, `APP_URL`, `API_URL` (and the two VAPID ones).
6. Run **Review Reminders** once by hand with `dry_run = true` and check the counts.
7. Install an hourly external trigger: `backend/scripts/ops/reminder_scheduler.sql` (Supabase `pg_cron` + `pg_net`). GitHub's own schedule is not reliable for this: measured on 2026-11-24/25, it ran 4 times in about 31 hours instead of hourly. The send log keeps extra runs safe.

To stop reminders, disable the workflow in Actions. Code rollback is a revert; database rollbacks are in `backend/scripts/rollbacks/`.

## Rollback

Redeploy the previous build on Render or Vercel. For the database, use the matching script in `backend/scripts/rollbacks/`.
