# The "flaky" test that was a real bug

**Symptom.** The end-to-end job failed now and then, on `main` and on unrelated branches. It looked like a flaky test.

**Cause.** The first Ask AI request added columns to the catalogue data frame, and that frame was shared by every request thread. Two chats arriving at the same moment on a cold server could corrupt it. After that, chat and every recommendation failed until the process restarted.

**Fix.** `backend/application/use_cases/ai_rag.py` no longer writes to the shared frame; the extra columns live in a separate cache. `backend/tests/test_shared_catalog_thread_safety.py` reproduces the race and fails 3 out of 3 times on the old code. A side effect: books added after the first chat are now findable in chat too.

**Why it matters in production.** The Docker image runs gunicorn with one `gthread` worker and `WEB_THREADS` threads (default 4, see `backend/Dockerfile`), so production is a threaded server. The separate cache and the test are what keep this race out; do not remove either.

**A second one found on the way.** `test_18_push_and_events.sql` failed once because `now()` is constant inside a transaction, so "the newest device" was picked at random. `push_subscribe` now uses `clock_timestamp()` and never drops the device it just added (200/200 runs locally).
