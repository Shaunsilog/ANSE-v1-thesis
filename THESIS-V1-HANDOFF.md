# ANSE v1 (Thesis version): handoff

> **Read this first.** This folder (`Documents\Thesis\ANSE-v1`) is the **thesis version of ANSE**,
> separate from the real product. It is **not** the prod repo (`Documents\GitHub\ANSE`,
> https://github.com/Shaunsilog/ANSE, https://lms-anse.vercel.app). Never push this folder to the prod
> repo, never change prod's Supabase, Render, Vercel or n8n workflows from here.
>
> Started Dec 2, 2026 by Fairy 🧚 in the prod session (Session 63's follow-up), continued here.

## What it is

Shaun asked for "a v1 ANSE in its thesis version still intact … the early phase", deployed with its
own Supabase, Render and Vercel, "not as scaled as the prod version".

| | |
|---|---|
| Source | Prod commit `eb8743a` (Nov 6, 2026): the first working app. Login (email + password), subjects/modules, profile, study tracking, badges, ANSE chat |
| Not included (on purpose) | Reviewer, highlights, quiz, notes, dark theme, optimistic UI, Study Together, ANSE ✨ / GPT, Turnstile, file reading (RAG), everything after Nov 6 |
| Git | Its own repo, branch `main`. Remote `origin` = https://github.com/Shaunsilog/ANSE-v1-thesis (**private**, created Dec 3). Commits: `1836c8d` (snapshot), `a775e01` (v1 deploy changes), `b59f71f` (this handoff) |
| Old `CLAUDE.md` | The Nov 6 copy, kept as it was. Its git rules (push to `ShaunSilog/ANSE`, `upstream`) are **out of date for this folder**: ignore them |

## Shaun's decisions (Dec 2)

| Topic | Decision |
|---|---|
| Point in time | Nov 6 version (first working app) |
| Hosting | New, separate Supabase + Render + Vercel, free plans, smaller than prod |
| AI | **Gemma 4 on Cloudflare Workers AI** (`@cf/google/gemma-4-26b-a4b-it`) instead of the laptop's Qwen3-4B. The Qwen service (`MODEL/`) is still in the folder and still works locally when `LLM_BASE_URL` is empty |
| Login | **Email + password only**, verification email through n8n. **No Google sign-in** |
| Emails | A **separate** n8n workflow, clearly marked THESIS v1, so it can't be confused with prod |

## Changes made to the Nov 6 code (only these)

| File | Change |
|---|---|
| `backend/chat/views.py` | If `LLM_BASE_URL` is set, chat calls Gemma 4 (`POST {LLM_BASE_URL}/chat/completions`) with the same prompt, read as text from `MODEL/AGENT/agent.py` (no torch needed). Daily cap `DAILY_REPLY_CAP` (default 100 replies for the whole site, in process memory) then "come back tomorrow" (429). Without `LLM_BASE_URL`: the old local Qwen service, unchanged |
| `anse/frontend/src/components/login.jsx` | `GOOGLE_CLIENT_ID = ""`, so the Google button is hidden |

Not yet changed: `anse/frontend/vercel.json` still forwards `/api` to the **retired prod backend**
`https://anse-34y3.onrender.com`. Change it to the v1 Render URL once that exists (step 5 below).

## Done so far

| Step | Status |
|---|---|
| Copy of `eb8743a` in this folder, own git repo | ✅ |
| Gemma 4 chat + daily cap, Google removed | ✅ committed (`a775e01`). Not run or tested yet |
| Private GitHub repo `Shaunsilog/ANSE-v1-thesis`, `main` pushed | ✅ Dec 3 |
| n8n workflow **"THESIS v1 - ANSE (Thesis) Verification Emails"** (id `jcgOfLgJTE1SM5GG`, https://khylepanganiban.app.n8n.cloud/workflow/jcgOfLgJTE1SM5GG). Webhook `POST https://khylepanganiban.app.n8n.cloud/webhook/thesis-v1/anse-v1-send-email`, header `X-ANSE-SECRET`. Subject "[ANSE v1 · Thesis] Verify your email", sender name "ANSE v1 (Thesis)", sends with the same Gmail account as prod ("Gmail account 126") | ⚠️ Created, **not published**. n8n auto-attached **prod's** secret credential ("Header Auth account 4") to the webhook: it must be swapped for a new one first |

## Next steps

1. **n8n (Shaun):** in the workflow, on "THESIS v1 Email Webhook", create a **new** Header Auth credential
   `THESIS v1 - ANSE webhook secret` (name `X-ANSE-SECRET`, value = a new random secret). Keep the value.
   Then publish the workflow (or ask Fairy to).
2. **Supabase (Shaun, dashboard):** new free project, e.g. `anse-v1-thesis`, region Seoul
   (free plan allows 2; prod is the first). Copy the **Session Pooler** connection string.
   The Supabase MCP in the prod session only reaches prod, so it can't create or set up this one.
3. ~~GitHub~~ ✅ done: https://github.com/Shaunsilog/ANSE-v1-thesis (private). Push here with `git push` (only this folder).
4. **Render:** Shaun **created the web service himself** in the dashboard (Dec 3); its URL isn't known
   to Fairy yet, so ask for the `.onrender.com` URL (or look it up with the Render MCP, which works
   for the `anse-sg` workspace). Settings it should have (checked against this folder's code, Dec 3):

   | Field | Value |
   |---|---|
   | Root Directory | **empty** |
   | Build | `cd backend && pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate` |
   | Start | `cd backend && gunicorn backend.wsgi:application --timeout 120` (gunicorn is in `requirements.txt`; `backend/backend/wsgi.py`) |
   | Region / plan | Singapore, Free |
   | Health Check Path | `/api/health/` |

   Env vars (names read by this folder's code; values only in the Render dashboard, never chat/git):

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | v1 Supabase Session Pooler string (**not** prod's). Must exist before the first deploy, the build runs `migrate` |
   | `SECRET_KEY` | new random string |
   | `DEBUG` | `False` |
   | `FRONTEND_URL` | v1 Vercel URL (after step 6) |
   | `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` | v1 Vercel URL, comma-separated, e.g. `https://xxx.vercel.app` |
   | `N8N_SEND_EMAIL_URL` | `https://khylepanganiban.app.n8n.cloud/webhook/thesis-v1/anse-v1-send-email` |
   | `N8N_WEBHOOK_SECRET` | the new **thesis** secret from step 1 (not prod's) |
   | `LLM_BASE_URL` | `https://api.cloudflare.com/client/v4/accounts/<same account id as prod>/ai/v1` |
   | `LLM_MODEL` | `@cf/google/gemma-4-26b-a4b-it` |
   | `LLM_API_KEY` | a **separate** Cloudflare token made only for v1 |
   | `DAILY_REPLY_CAP` | optional, default 100; `50` if the shared neurons worry Shaun |

   Not needed: `N8N_GOOGLE_VERIFY_URL` (no Google), `ALLOWED_HOSTS` (the code adds `RENDER_EXTERNAL_HOSTNAME` itself).

   **Separate LLM key (Shaun, Dec 3: "same account but separate api key"):** same Cloudflare account and
   same Gemma 4 as prod, but its own token. Shaun makes it: Cloudflare → Manage Account → **Account API
   Tokens** → Create Token → Custom, name `ANSE v1 thesis`, permissions Account · Workers AI · **Read** and
   **Edit** → paste straight into Render as `LLM_API_KEY`. Either key can be revoked without touching the other.
   Neurons are still shared (the 10,000/day is per account); see "Watch out".
5. **`vercel.json`:** change the `/api/(.*)` destination to the new Render URL, commit, push.
6. **Vercel (Shaun, dashboard):** import the repo, **Root Directory `anse/frontend`**, framework Vite.
   No `VITE_GOOGLE_CLIENT_ID`. Then put the Vercel URL into Render's `FRONTEND_URL` / CORS / CSRF.
7. **Check end to end:** sign up → v1 email arrives (subject says ANSE v1 · Thesis) → verify → log in →
   make a subject and module → chat answers (Gemma) → Progress shows the chat minute.
   Also check prod still works (https://lms-anse.vercel.app).

## "Not as scaled as prod"

- Free plans only; Render sleeps after 15 minutes idle (first request is slow).
- **No keep-alive**: Supabase pauses v1 after 7 days without use; restore it with one click in the dashboard.
  (`.github/workflows/supabase-keepalive.yml` from Nov 6 is still here; it skips without a `DATABASE_URL` secret.)
- One gunicorn worker, chat without streaming, a daily reply cap.

## Watch out

- **Neurons are shared.** v1 has its own API key but the same Cloudflare account as prod, and prod's daily budget (9,000 of
  10,000 free neurons) doesn't see v1's usage. The cap keeps v1 small; a separate Cloudflare token/account
  for v1 would separate them fully.
- **Same Gmail sender as prod** (only the name and subject differ). Swap the Gmail credential in the
  v1 workflow if v1 should send from another address.
- The v1 code hasn't been run since the changes: run the backend tests locally against the v1 database
  once it exists (`cd backend`, a venv, `python manage.py test`).
- Never read `.env` files; keep every secret in the dashboards.

*Handoff written by Fairy 🧚, Dec 2, 2026*
