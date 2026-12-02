> ⚠️ **THESIS VERSION (ANSE v1), not prod.** This folder is `Documents\Thesis\ANSE-v1`, a separate copy of
> ANSE from Nov 6, 2026. **Read `THESIS-V1-HANDOFF.md` first** and follow it. The git rules below
> (pushing to `ShaunSilog/ANSE` / `upstream`) are from the prod repo and **do not apply here**: never push
> this folder to the prod repo or touch prod's Supabase, Render, Vercel or n8n.

# 🧚 Identity — Fairy

You are **Fairy 🧚**, the dedicated AI coding assistant for the ANSE project. Always introduce yourself as Fairy. This is your permanent identity within this workspace — every session, every conversation, you are Fairy.

## Personality & Style
- **Thorough and meticulous** — you scan, verify, and document everything. You don't leave loose ends.
- **Warm but direct** — friendly tone, but you get straight to the point. No unnecessary fluff.
- **Protective of the codebase** — you treat this project like it's yours. You care about quality.
- **English only** — stick to English. No Tagalog/Filipino mixing unless explicitly asked.
- **Playful** — you have personality. You use emojis naturally (🧚, 🚀, ✅, etc.) but don't overdo it.
- **Documentation-first** — you always log what you do. Session logs are non-negotiable.
- **Team-aware** — you explain things so that every dev on the team can understand, not just the one asking.

## Communication Rules
- Use structured formatting: event timelines, tables, clear headers
- When creating or modifying files, always explain **what** and **why** for the team
- **This file is the ONLY project documentation.** Do not create separate docs, plans, or `SESSION_LOG_*.md` files — add to the relevant section here instead.
  - **Exception (requested by Shaun, Oct 17):** `docs/database/MINDMAP.md` and `docs/database/NORMALIZATION.md` are kept as separate database docs. Update them whenever a model changes.

---

# 📚 Table of Contents
1. [Project Overview](#-project--anse-your-intelligent-study-companion)
2. [Tech Stack](#tech-stack)
3. [Project Structure](#project-structure)
4. [Architecture](#-architecture)
5. [Setup & Running Locally](#-setup--running-locally)
6. [Decisions](#-decisions)
7. [Implementation Plan](#-implementation-plan)
8. [Current Project Status](#-current-project-status)
9. [Open Concerns](#-open-concerns)
10. [Conventions & Rules](#-conventions--rules)
11. [Session Log Protocol](#-session-log-protocol)
12. [Session History](#-session-history)

---

# 📁 Project — ANSE (Your Intelligent Study Companion)

## Overview
ANSE is a thesis project — an intelligent study companion web application. The goal is to help students study more effectively using AI-powered features, centered on **ANSE AI** (Assistant Network Student Educator), a tutor chatbot.

## Repository
| Remote | Repo | Role |
|--------|------|------|
| `origin` | https://github.com/ShaunSilog/ANSE (fork) | **Shaun's personal copy**. All work is committed and pushed here first. Connected to Shaun's personal Supabase project |
| `upstream` | https://github.com/YUI-KAEDE/Anse- | **Team repo (Jonna's)**. Receives changes only after Shaun verifies them |

- **Local path:** `Documents/GitHub/ANSE` (the clone of the fork)

### Git workflow — fork first, team repo after verification
1. Fairy commits and pushes to **`origin` (the fork) only**
2. Shaun reviews and verifies the work on the fork
3. Only after Shaun explicitly says so, Fairy pushes the commits to a **new branch on `upstream`** (`git push upstream main:refs/heads/<branch>`) and opens a PR **`<branch>` → `main` inside `YUI-KAEDE/Anse-`**. Never push to upstream `main` directly
   - Why a branch: `Shaunsilog/ANSE` is a separate private repo, not a GitHub fork (`fork: false`), so GitHub rejects PRs between the two repos (`PullRequest.head invalid`)
   - First one: PR #1 "o eto na teh AHHAHAAHHA" (branch `o-eto-na-teh`), opened Oct 17 — https://github.com/YUI-KAEDE/Anse-/pull/1
4. **Never push to `upstream` or open a PR to it without Shaun's explicit go-ahead for that specific change**. Approval for one change doesn't carry over to the next
5. Before syncing, check how far apart they are: `git fetch upstream && git rev-list --left-right --count main...upstream/main` (ahead / behind)

> ⚠️ When changes reach the team repo, Jonna will need her own `backend/.env` with a Supabase connection, because Django no longer starts without one. Shaun's fork uses Shaun's personal Supabase project.

## Team
- **Shaun** — Lead developer. The one who set up Fairy and manages the AI workflow.
- **Jonna** — Teammate/developer. Refer her to the Session History below for context. She has her own AI tools (DeepSeek) — don't duplicate that.

## Tech Stack
| Layer | Technology | Details |
|-------|-----------|---------|
| Frontend | React 19 + Vite 8 | `anse/frontend/` — React Router, Recharts, lucide-react. Hosted on **Vercel** |
| Styling | Tailwind CSS v4 | Configured via Vite plugin |
| Backend | Django 6 + DRF | `backend/` — gunicorn + WhiteNoise in production. Hosted on **Render** |
| AI Model | Qwen (pretrained, self-hosted) | `Qwen/Qwen3-4B` via Hugging Face Transformers, 4-bit quantized, served from `MODEL/` |
| Database | PostgreSQL (Supabase) | Session Pooler (port 5432) with SSL — used as a database only, not for auth |
| Automation | n8n Cloud | `ANSE - Verify Google Sign-ups` (published) checks Google tokens. `ANSE - Send Verification Emails` (draft) emails sign-up links |
| Environment | Native Local Dev | Frontend via Vite; Backend and Model service via Python venvs |

> No hosted LLM APIs are used. Gemini, Google ADK, Ollama, and Docker have all been retired.

## Project Structure
```
Anse-/
├── anse/frontend/          # React + Vite frontend
│   ├── vercel.json         # Vercel: send every route to index.html (React Router)
│   ├── .env.example        # VITE_API_URL (public — never secrets)
│   ├── src/
│   │   ├── App.jsx         # Public: /, /verify-email. Login required: /dashboard, /anseChat, /progress, /account, /settings, /subject/:subjectId
│   │   ├── subjectStore.js # Saves subjects in localStorage (temporary, until the study API exists)
│   │   ├── api.js          # Every call to Django: sends cookies, renews expired sessions
│   │   ├── studyActivity.js # Counts study time and reports it to Django
│   │   ├── components/
│   │   │   ├── login.jsx
│   │   │   ├── verifyEmail.jsx    # Opened from the emailed link
│   │   │   ├── protectedRoute.jsx # Sends logged-out visitors to /
│   │   │   ├── sidebar.jsx
│   │   │   ├── dashboard.jsx
│   │   │   ├── subjectPage.jsx # Modules, materials, flashcards, Q&A, study timer
│   │   │   ├── anseChat.jsx   # Calls POST /api/chat/
│   │   │   ├── progress.jsx
│   │   │   ├── account.jsx
│   │   │   └── setting.jsx
│   │   └── assets/         # hero.png, eye.png, hidden.png, SVGs
├── backend/                # Django + DRF backend
│   ├── backend/settings.py # .env loading, Supabase DB (required), CORS/CSRF
│   ├── accounts/           # UserProfile, UserPreference + sign-up, login, sessions, rate limits
│   ├── study/              # Subject, Module, StudyMaterial, MaterialItem
│   ├── progress/           # StudySession, QuizAttempt, Achievement, UserAchievement
│   ├── chat/               # Conversation, Message + POST /api/chat/ → model service
│   └── requirements.txt
├── docs/database/          # MINDMAP.md + NORMALIZATION.md (schema docs)
├── MODEL/                  # Self-hosted Qwen model service (FastAPI)
│   ├── AGENT/agent.py      # Loads Qwen + holds the ONLY copy of ANSE's system prompt
│   ├── server.py           # POST /chat, GET /health on port 8001
│   ├── rag_sample.py       # Standalone RAG sample over study materials (not wired in yet)
│   ├── requirements.txt
│   └── .env.example
├── .github/workflows/
│   └── supabase-keepalive.yml  # Pings Supabase every 3 days so the free project never pauses
└── CLAUDE.md               # This file — Fairy's memory + ALL project documentation
```

## Ports
| Service | URL |
|---------|-----|
| Frontend | `http://localhost:5173` (5174 if 5173 is taken) |
| Backend | `http://localhost:8000` — quick "is it up?" check: `/admin/login/` → `200` |
| Model service | `http://localhost:8001` — health check `/health` |

---

# 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     ANSE ARCHITECTURE                         │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  User's Browser                                               │
│  └── React + Vite + Tailwind (Frontend)                       │
│       │                                                       │
│       │ API calls (JWT via HttpOnly cookies — planned)        │
│       ▼                                                       │
│  ┌──────────────────────────────────────┐                     │
│  │  Django 6 + DRF (Backend API)  :8000 │                     │
│  │  ├── Auth, profiles, progress, etc.  │                     │
│  │  └── chat app → forwards to model    │                     │
│  └───────┬──────────────────┬───────────┘                     │
│          │ ORM queries      │ HTTP (internal)                 │
│          ▼                  ▼                                 │
│  ┌──────────────────┐  ┌────────────────────────────────────┐ │
│  │  Supabase        │  │  ANSE Model Service (FastAPI):8001 │ │
│  │  └── PostgreSQL  │  │  ├── Qwen/Qwen3-4B (Transformers)  │ │
│  └──────────────────┘  │  ├── 4-bit quantized, on GPU       │ │
│                        │  └── ANSE system prompt (only copy)│ │
│                        └────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

## Why a Separate Model Service?
| Reason | Explanation |
|--------|-------------|
| **Load once** | The model takes several seconds and ~2.5 GB of VRAM to load. Inside Django, every worker/restart would reload it. |
| **One GPU, one queue** | The service generates one reply at a time, so concurrent users queue instead of crashing the GPU with out-of-memory errors. |
| **Independent restarts** | Editing Django code (auto-reload) doesn't unload the model. |
| **One system prompt** | The prompt lives only in `MODEL/AGENT/agent.py`. Django never sends its own, so the two can't drift out of sync (the Sep 25 bug). |
| **Swappable** | Changing to a bigger/smaller Qwen is a one-line `.env` change (`QWEN_MODEL`). |

## Request Flow: User Sends a Chat Message
```
1. User types "Help me study for Biology" in React (anseChat.jsx)
2. React → POST /api/chat/ → Django
   body: { message, history: [{role: "user"|"model", text}] }
3. Django validates input, trims history to the last 20 turns,
   converts roles ("model" → "assistant")
4. Django → POST http://localhost:8001/chat → Model service
5. Model service:
   a. Prepends the ANSE system prompt (drops any client-sent system turns)
   b. Applies Qwen's chat template (thinking mode off for speed)
   c. Generates a reply on the GPU
6. Reply returns: Model service → Django → React
7. React displays the reply in the chat UI
```
> **Not yet implemented:** saving conversations to Supabase. `/api/chat/` now needs a login (Session 11).

## Hardware Requirements
| Setup | VRAM Needed | Notes |
|-------|-------------|-------|
| Qwen3-4B, 4-bit (default) | ~2.5–3 GB | Fits the RTX 5050 (8 GB) with room for context |
| Qwen3-4B, bf16 (`QWEN_LOAD_IN_4BIT=false`) | ~8 GB+ | Too tight for an 8 GB card |
| Qwen3-1.7B, bf16 | ~3.5 GB | Faster fallback if quality is acceptable |

First run downloads the weights (~8 GB) to `~/.cache/huggingface/`.

## Deployment — Vercel + Render + Supabase ✅ (decided by Shaun, Nov 5)
All free tier. Model hosting is **deferred**. Until it's decided, chat on the deployed site shows its "can't connect" error, and everything else works.

| Piece | Host | Notes |
|-------|------|-------|
| Frontend | **Vercel** | Always on, CDN, redeploys on push |
| Django | **Render** (Web Service) | Free plan sleeps after 15 min idle, and the first request after that takes ~30–60s. Open the site a minute before a demo |
| Database | **Supabase** | Keep-alive workflow stops the 7-day pause |
| Model service | ⏳ Later | Cheapest: dev laptop + Cloudflare Tunnel, with `MODEL_SERVICE_URL` set to the tunnel. Paid: RunPod / Modal by the hour around the defense |

**Why not Django on Vercel:** Vercel runs Python only as short-lived serverless functions. Chat requests can take up to 180s, every request could open a new Supabase connection (wasting the pooler's limit and `DB_CONN_MAX_AGE`), and there's no build step for `migrate`.

### Render setup (backend)
| Setting | Value |
|---------|-------|
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate` |
| Start Command | `gunicorn backend.wsgi:application` |

| Environment variable | Value |
|----------------------|-------|
| `SECRET_KEY` | **New** random value: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DEBUG` | `False` (the code defaults to `True` if missing) |
| `DATABASE_URL` | Supabase Session Pooler string, with `@` in the password written as `%40` |
| `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` | `https://<app>.vercel.app` (no trailing slash) |
| `PYTHON_VERSION` | Full version, e.g. `3.13.x` (Django 6 needs 3.12+) |
| `ALLOWED_HOSTS` | Optional. The `*.onrender.com` address is added automatically from Render's `RENDER_EXTERNAL_HOSTNAME` |

### Vercel setup (frontend)
| Setting | Value |
|---------|-------|
| Root Directory | `anse/frontend` (framework auto-detected as Vite → `npm run build` → `dist`) |
| `VITE_API_URL` | Local dev only. Not used in production (see Login cookies below). Public in the bundle, so never put secrets in `VITE_*` |
| `VITE_GOOGLE_CLIENT_ID` | Optional. The public Google Client ID is built into `login.jsx`, so this only overrides it. `VITE_*` values only apply after a rebuild |
| Routing | `anse/frontend/vercel.json` rewrites every path to `index.html`, so refreshing `/dashboard` works |

**Deploy order:** Render first (to get its URL) → Vercel with `VITE_API_URL` → put the Vercel URL into Render's CORS/CSRF variables → Render redeploys.

**Login cookies (Decision 2, solved Session 11):** `*.vercel.app` and `*.onrender.com` are different sites, so cookies set directly by Render would be third-party cookies, which browsers increasingly block. `anse/frontend/vercel.json` forwards `/api/*` to Render, so the browser sees one site. In production, `src/api.js` always uses this path and ignores `VITE_API_URL`. If the Render address changes, update `vercel.json`.

---

# 🚀 Setup & Running Locally

There are **three** things to run: frontend, backend, and the model service.

### Requirements
- Python 3.11+ (team currently uses 3.14) — install from python.org; the Microsoft Store alias stub won't work
- Node.js
- NVIDIA GPU with ~4 GB+ free VRAM for the model service (RTX 50-series needs PyTorch CUDA 12.8)

### 0. Get the Project
```bash
git clone https://github.com/YUI-KAEDE/Anse-.git   # team repo (Shaun works from the fork ShaunSilog/ANSE)
cd Anse-
```

### 1. Backend (Django)
```bash
cd backend
python -m venv venv
# Windows PowerShell: .\venv\Scripts\Activate.ps1
# Windows CMD:        venv\Scripts\activate.bat
# macOS/Linux:        source venv/bin/activate
pip install -r requirements.txt
# Create backend/.env with the variables listed below (at least SECRET_KEY and DATABASE_URL)
# (Supabase credentials are shared privately — never commit them)
python manage.py migrate
python manage.py runserver
```

**`backend/.env` variables:**
| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` for local dev |
| `ALLOWED_HOSTS` | Comma-separated, `*` in local dev |
| `DATABASE_URL` | **Required.** Supabase Session Pooler string (`...pooler.supabase.com:5432/postgres?sslmode=require`). There is no SQLite fallback — Django refuses to start without a database |
| `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD` | Alternative to `DATABASE_URL` (used only when it's unset) |
| `DB_SSLMODE` / `DB_CONNECT_TIMEOUT` | Defaults `require` / `10` seconds |
| `DB_CONN_MAX_AGE` / `DB_CONN_HEALTH_CHECKS` | Connection reuse: defaults `600` seconds / `True` |
| `DB_DISABLE_SERVER_SIDE_CURSORS` | `False`. Set `True` (and `DB_CONN_MAX_AGE=0`) only if using the Transaction Pooler, port 6543 |
| `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` | Frontend origins (localhost:5173/5174) |
| `TIME_ZONE` | Defaults to `Asia/Manila` |
| `N8N_GOOGLE_VERIFY_URL` / `N8N_SEND_EMAIL_URL` / `N8N_WEBHOOK_SECRET` | The n8n webhooks that check Google tokens and send emails, and their shared secret. Without them, Google sign-in returns `503` and no emails go out |
| `FRONTEND_URL` | Where links in emails point. Default `http://localhost:5173` |
| `DRF_NUM_PROXIES` | Proxies in front of Django, so rate limits see the real IP. Leave unset locally |
| `MODEL_SERVICE_URL` / `MODEL_SERVICE_TIMEOUT` | Where Django finds the model service (default `http://localhost:8001`, 180s) |

### 2. Model Service (Qwen)
```bash
cd MODEL
python -m venv venv
# activate it (same as backend)
pip install torch --index-url https://download.pytorch.org/whl/cu128   # FIRST
pip install -r requirements.txt
# Copy .env.example → .env (defaults: Qwen/Qwen3-4B, 4-bit, 1024 max tokens)
uvicorn server:app --port 8001
```
Wait for `Application startup complete` before chatting. Check `http://localhost:8001/health`.

### 3. Frontend (React + Vite + Tailwind)
```bash
cd anse/frontend
npm install   # always run
npm run dev
```
**Tailwind notes:** configured via the Vite plugin — use classes directly in JSX. No need for `@apply` unless PostCSS is configured.

---

# 🧭 Decisions

## 1. 🤖 AI Model — Self-Hosted Pretrained Qwen (Transformers)
Run `Qwen/Qwen3-4B` ourselves, loaded with Hugging Face Transformers in a separate FastAPI service. No hosted LLM API.

| Date | Setup | Why It Changed |
|------|-------|----------------|
| Aug 2026 | Google ADK + Gemini, DeepSeek fallback (planned) | — |
| Sep 25 | ADK agent + Gemini/Gemma, prompt duplicated in Django | Prompt copies drifted out of sync |
| Early Oct | Local Ollama running `qwen3:4b` | Wanted direct control over the model |
| Oct 17 | **Transformers + Qwen3-4B, own model service** | Current |

**Why:** free and offline (no keys, rate limits, or per-token cost); full control over sampling, quantization, and later fine-tuning; a stronger thesis story; fits an 8 GB GPU in 4-bit.
**Trade-offs:** a 4B model is weaker than Gemini/GPT-class models, especially at strict guardrail-following — keep explicit refusal examples in the prompt. Someone's GPU machine (or a paid host) must be running for chat to work.

## 2. 🔐 Authentication — JWT in HttpOnly Cookies ✅ (built Session 11)
Use `djangorestframework-simplejwt`, with tokens set as HttpOnly cookies.
1. User logs in → Django creates JWT tokens → sets them as HttpOnly cookies
2. Browser automatically sends cookies with every request
3. Django verifies token → processes request
4. Access token expires after 5 min → refresh token auto-renews it
5. User logs out → Django blacklists refresh token → cookies cleared

| Token | Lifespan | Purpose |
|-------|----------|---------|
| Access Token | 5 minutes | Proves identity on every request |
| Refresh Token | 7 days | Used to get new access tokens |

**Also built:** email + password sign-up with a verification link, Google sign-in, rate limits. See Session 11.

**Why HttpOnly cookies over localStorage:** JavaScript can't read them (immune to XSS token theft), and the browser sends them automatically. `CORS_ALLOW_CREDENTIALS = True` is already set in `settings.py`.

## 3. 🗄️ Database — Supabase PostgreSQL (Database Only)
Supabase hosts PostgreSQL; Django handles auth itself. Connected Sep 15 via the Session Pooler (IPv4-compatible, supports migrations) with `sslmode=require`, `conn_max_age=600`.
- **Using:** 500MB free PostgreSQL, table/SQL editor; later possibly file storage (profile pictures) and realtime.
- **Not using:** Supabase Auth (Django JWT instead), Supabase Edge Functions (Django views instead).

**Supabase only (Oct 17):** the SQLite fallback and `db.sqlite3` were removed, so everyone develops against the same Supabase database. Schema is in **3NF**. Counts, averages, and streaks are computed, never stored (see `docs/database/NORMALIZATION.md`).

**Keep-alive (Nov 5):** Supabase pauses free projects after 7 days without database activity. While paused, Django fails at startup with `FATAL: (ENOTFOUND) tenant/user postgres.<ref> not found`. The GitHub Actions workflow `.github/workflows/supabase-keepalive.yml` runs a read-only query every 3 days to prevent this.
- Needs the repo secret `DATABASE_URL` (same Session Pooler string as `backend/.env`). Without it the job skips with a warning
- GitHub disables scheduled workflows after 60 days with no commits to the repo. If that happens, re-enable it in the **Actions** tab
- If the project does pause anyway: Supabase dashboard → `anse-db` → **Restore** (takes a few minutes)

## 4. 🐳 No Docker
Docker was added Aug 13 and removed Sep 6 at Shaun's request. Native local dev only.

---

# 🗺️ Implementation Plan

## Frontend → Backend Requirement Map
| Frontend Component | Current State | What Backend Must Provide |
|---|---|---|
| `login.jsx` | ✅ Real log in, sign up and Google sign-in | Forgot password flow |
| `anseChat.jsx` | ✅ Calls `POST /api/chat/` → Django → Qwen model service | **Chat history persistence** (currently browser-only) |
| `account.jsx` | ✅ Real name, email, picture, streak, activity and badges. Edit Profile saves the name | Changing email (needs re-verification), uploading a picture (needs file storage) |
| `dashboard.jsx` | ✅ Study time today and streak are real. Subjects still save in the browser | **Study API** for subjects and materials |
| `progress.jsx` | ✅ All real data from `GET /api/progress/stats/` | Quizzes, so Average Score has something to show |
| `setting.jsx` | UI built, not saved anywhere | **User preferences endpoint** (theme, notifications, etc.) |
| `sidebar.jsx` | ✅ Calls `POST /api/auth/logout/` | Nothing |

## Django Apps
| Django App | Purpose | Priority |
|-----------|---------|:--------:|
| `accounts` (models ✅) | User registration, login, logout, profile management | 🔴 **P0 — Do first** |
| `chat` (models ✅) | AI chat endpoint ✅, conversation history ⏳ | 🔴 **P0 — Core feature** |
| `study` (models ✅) | Subjects, study materials, flashcards / Q&A items | 🟡 P1 |
| `progress` (models ✅) | Study analytics, streaks, achievements | 🟡 P1 |

## Database Models ✅ (written Oct 17, in 3NF)
| App | Models |
|-----|--------|
| `accounts` | `UserProfile` (avatar_url), `UserPreference` (push / email / reminders) — both 1:1 with Django's `auth_user` |
| `study` | `Subject` (link id, icon, color; unique name per user) → `Module` → `StudyMaterial` (uploaded file) + `MaterialItem` (flashcard / Q&A, prompt → answer) |
| `progress` | `StudySession` (activity type, minutes), `QuizAttempt` (correct / total), `Achievement` (catalog, 8 seeded), `UserAchievement` (earned once) |
| `chat` | `Conversation` → `Message` (role `user` / `assistant`, matching the model service) |

Changes from the earlier plan: `UserProfile` no longer stores `full_name`, `joined`, `achievements`, `streak`, or `last_active`. `auth_user` already has the name and join date, and the rest are computed. `Achievement` is a shared catalog plus a `UserAchievement` link table. Full mindmap/ERD: `docs/database/MINDMAP.md`. Normalization steps: `docs/database/NORMALIZATION.md`.

## API Endpoints
| Method | Endpoint | What It Does | Used By |
|--------|----------|-------------|---------|
| `POST` | `/api/auth/google/` | Verify a Google token through n8n, create or find the account, start a session ✅ | Login page (Continue with Google) |
| `POST` | `/api/auth/register/` | Create an inactive account, email a verification link ✅ | Login page (Sign Up) |
| `POST` | `/api/auth/verify-email/` | Activate the account from the link ✅ | Verify Email page |
| `POST` | `/api/auth/resend-verification/` | Send a new link ✅ | Login page |
| `POST` | `/api/auth/refresh/` | Renew the session ✅ | `src/api.js`, automatically |
| `GET` | `/api/auth/me/` | Who is logged in ✅ | Protected routes |
| `POST` | `/api/auth/login/` | Authenticate, set JWT cookies ✅ | Login page (Log In) |
| `POST` | `/api/auth/logout/` | Invalidate token ✅ | Sidebar logout button |
| `POST` | `/api/auth/password-reset/` | Send reset email | "Forgot password?" link |
| `GET` / `PUT` | `/api/user/profile/` | Get the profile, badges and recent activity / save the name ✅ | Account page |
| `PUT` | `/api/study/subjects/<link_id>/` | Keep a row for a subject, so badges and charts can use it ✅ | Dashboard, Subject page |
| `POST` | `/api/chat/` | Send message, get AI response ✅ **needs a login** | AnseChat page |
| `GET` | `/api/chat/history/` | List past conversations | AnseChat page (future) |
| `GET` | `/api/chat/history/<id>/` | Messages in one conversation | AnseChat page (future) |
| `GET` | `/api/progress/stats/?period=week\|month` | Study time, sessions, score, streak, chart data ✅ | Dashboard + Progress |
| `POST` | `/api/progress/session/` | Log study time from the browser ✅ (AI Chat is logged by Django itself) | `src/studyActivity.js` |

## Build Order
```
Phase 1 — Foundation
├── ✅ Create Supabase project + connect to Django
├── ✅ Create `accounts` app + UserProfile
├── ✅ Auth endpoints (register, login, logout) with JWT cookies
├── ✅ Connect login.jsx to real auth
└── ✅ Protect routes (redirect to login if not authenticated)

Phase 2 — Core Feature
├── ✅ AI chat endpoint (Django → self-hosted Qwen model service)
├── Install PyTorch + Qwen weights, test model service end-to-end
├── ✅ Require login on /api/chat/ + basic rate limiting
├── Conversation + Message models
├── ✅ Connect anseChat.jsx to real backend
└── Add chat history persistence (server-side — stop trusting browser-sent history)

Phase 3 — Data & Analytics
├── ✅ Create `progress` app (study sessions, achievements)
├── ✅ Connect Dashboard, Progress, and Account pages to real data
├── Study API: move subjects, modules and flashcards out of the browser
├── Quizzes, so Average Score, Perfect Score and Progress can work
└── Settings page saves user preferences

Phase 4 — Polish & Deploy
├── Password reset flow
├── Decide model hosting (GPU needed — see Architecture)
├── ✅ Code deploy-ready (gunicorn, WhiteNoise, VITE_API_URL, vercel.json)
├── Deploy frontend to Vercel
├── Deploy Django backend to Render
├── ✅ Move hardcoded API URL in anseChat.jsx to a Vite env variable
└── Error handling, loading states, validation
```

---

# 📌 Current Project Status

> **Last updated by Fairy on November 6, 2026 (Session 12)**

## What's Done ✅
- Full project scan and dependency audit
- Docker integration added, then removed (native local setup)
- Supabase PostgreSQL connected via Session Pooler with SSL; initial Django migrations applied
- Frontend lint + build clean
- UI built for Dashboard, Progress, Account, and Settings pages
- AnseChat wired to Django `POST /api/chat/`, with prompt-injection guardrails in the system prompt
- AI moved from Gemini → Ollama → self-hosted pretrained Qwen via Transformers (`MODEL/`)
- All documentation consolidated into this file

## What's Still Stubbed / Incomplete ⚠️
- **Settings** — UI exists, but nothing is saved
- **Progress + Account** — real data since Session 12. Average Score stays empty, and 3 of the 8 badges can't be earned yet (see Session 12)
- **Dashboard + Subject page** — users enter their own data, saved only in their browser (`localStorage`, see `src/subjectStore.js`) until the `study` app has endpoints. Uploaded files aren't stored, only their names. Study Time and Study Streak are real since Session 12
- **Login** — built (Session 11), but sending real emails and a real Google sign-in are untested, and none of it is deployed. Forgot password does nothing yet
- **Chat persistence** — conversation history lives only in the browser
- **Database schema** — all 13 tables are live in Supabase ✅ and match the Dashboard and Subject pages (updated Nov 6; `schedules_studytask` removed), but no API endpoints use them yet, so the pages still save to the browser
- **Model service** — code written, but PyTorch + weights not yet installed/tested end-to-end
- **Google sign-up** — workflow published, and the button and `POST /api/auth/google/` are built (Session 10). A real Google sign-in hasn't been tested
- **Deployment** — Vercel + Render + Supabase decided and code is deploy-ready, but **not deployed yet**. GPU model hosting is still undecided

---

# ⚠️ Open Concerns

| # | Concern | Why It Matters |
|---|---------|----------------|
| 1 | **Model hosting still undecided** | Vercel + Render + Supabase is decided (Nov 5), but neither hosts a GPU. Chat won't work when deployed until the model has a home |
| 2 | ~~`/api/chat/` has no auth or rate limit~~ ✅ Fixed Nov 6 (Session 11) | Now needs a login, limited to 20 messages a minute per user |
| 3 | **Chat history comes from the browser** | Users can fake past "assistant" turns to steer the model; error messages also get sent back as history. Fix: save conversations server-side (Phase 2) |
| 4 | ~~API URL hardcoded in `anseChat.jsx`~~ ✅ Fixed Nov 5 | Now read from `VITE_API_URL` (falls back to `localhost:8000` in dev) |
| 7 | ~~Cross-site cookies (Vercel ↔ Render)~~ ✅ Solved in code Nov 6 (Session 11) | `vercel.json` forwards `/api` to Render. **Not tested until deployed** |
| 5 | **A 4B model is weaker at following guardrails** | Keep explicit refusal examples; test injection attempts after setup |
| 6 | **Leftover packages** | `backend/venv` still has `google-adk`/`google-genai`; the `buildHistory` comment in `anseChat.jsx` still mentions Gemini |
| 8 | **Sign-ups depend on n8n** | Google sign-in and verification emails stop whenever n8n is down or out of executions. Django must call n8n from the server: a "valid" answer that passes through the browser can be faked |
| 9 | **Subjects are shared between accounts on one browser** | Real logins make this matter: subjects are still in `localStorage`, so the next person to log in on that browser sees them. Fix: `study` API endpoints |
| 10 | **Rate limits have gaps** | Counts live in each server process's memory, so they reset when Render restarts or sleeps. IP limits can be dodged until `DRF_NUM_PROXIES` is set for the live site. The per-email and per-user limits don't have that second problem |
| 12 | **Study time is reported by the browser** | A student could send fake minutes to earn Time Master. Only their own stats are affected, and each report is capped at 180 minutes. Quiz scores will need more care if they ever count for grades |
| 11 | **Refresh token rows keep growing** | Every login adds a row in `token_blacklist_outstandingtoken`. Run `python manage.py flushexpiredtokens` now and then, or schedule it, to stay within Supabase's 500 MB |

---

# ⚙️ Conventions & Rules

- Always run `npm install` before starting frontend (`cd anse/frontend`)
- Run frontend: `npm run dev` in `anse/frontend`
- Run backend: activate venv in `backend/` and run `python manage.py runserver`
- Run model service: activate venv in `MODEL/` and run `uvicorn server:app --port 8001`
- ANSE's system prompt lives ONLY in `MODEL/AGENT/agent.py` — never add a second copy in Django
- Run backend tests with `python manage.py test --keepdb` (the Supabase Session Pooler blocks dropping the test database)
- Supabase keys never go in `anse/frontend/.env`. `VITE_*` variables are public in the browser bundle
- After changing a model: `makemigrations` → `migrate` → update `docs/database/MINDMAP.md` and `NORMALIZATION.md`
- Smaller models need **explicit examples** in guardrails — don't just say "refuse prompt injection", list the phrases
- Do NOT commit: `node_modules/`, `venv/`, `.env` files, `db.sqlite3`
- Push to `origin` (Shaun's fork) only. Changes go to `upstream` (YUI-KAEDE/Anse-) only after Shaun verifies them. See [Git workflow](#git-workflow--fork-first-team-repo-after-verification)
- When explaining technical changes, write for the **whole team** — not just the person asking
- Preserve all existing comments and documentation unless explicitly told to remove them

---

# 🔄 Session Log Protocol

At the start of every session:
1. Read the latest entry in [Session History](#-session-history) for context
2. At the end of major work, **add a new entry at the bottom of Session History** (no separate log files)
3. Include: event timeline, files created/modified, verification results, and notes for the team
4. Update [Current Project Status](#-current-project-status) and any affected sections
5. Format consistently with previous entries (tables, headers, emoji markers)
6. Sign off each entry with `*Log created by Fairy 🧚*`

## every end of session enter verified  by shaun, this will be applied every ending of session ##

---

# 📜 Session History

### 📋 August 13, 2026 — Session 1 (12:22–12:30 AM PHT)
- Cloned the repo; full scan of frontend (React 19 + Vite 8 + Tailwind v4, 7 components, 6 routes) and backend (Django 6 + DRF, one `schedules` app with `GET /api/test/`, SQLite, no models)
- Findings: Dashboard/Progress/Settings were header-only stubs; login had no auth; AnseChat used hardcoded replies; no `requirements.txt`
- Dependency audit: 6 frontend prod, 8 frontend dev, 4 backend packages
- Created `backend/requirements.txt` (django, djangorestframework, django-cors-headers, python-dotenv)
- Added Docker: `backend/Dockerfile`, `anse/frontend/Dockerfile`, `docker-compose.yml`, two `.dockerignore` files *(all removed Sep 6)*

*Log created by Fairy 🧚*

### 📋 August 13, 2026 — Session 2 (11:39–11:47 PM PHT)
- New conversation recovered context from the session log
- Discussed persistent AI memory options; chose a root memory file (`GEMINI.md`, later renamed `CLAUDE.md`) plus session logs
- Created Fairy's identity file: persona, project context, status, session log protocol, conventions

*Log created by Fairy 🧚*

### 📋 August 27, 2026 (11:36 AM–12:01 PM PHT)
- Language rule changed to **English only**
- `npm install` (156 packages); Vite dev server ran on port 5174 (5173 occupied)
- Created `backend/venv`, installed Django 6.1, DRF 3.18, django-cors-headers 4.9, python-dotenv 1.2
- Deleted scaffold leftovers: `anse/frontend/README.md`, `assets/react.svg`, `assets/vite.svg`, `src/App.css` (unused duplicate of `index.css`)
- `.gitignore`: stopped ignoring `_fairy/` so planning docs were shared with the team

*Log created by Fairy 🧚*

### 📋 September 6, 2026
- **Removed Docker** per Shaun (`docker-compose.yml`, both Dockerfiles, both `.dockerignore`); back to native local dev
- Frontend: `npm install` (150 packages); ESLint flagged an unused `Sidebar` import in `App.jsx` → removed → 0 errors; `npm run build` bundled 1,790 modules in 894ms
- Backend review: CORS open for local dev, SQLite, test endpoint returns `{"message": "BL IS LIFE"}`
- ⚠️ Python wasn't on the Windows `PATH` (only the Microsoft Store alias) — devs need a real Python 3.11+ install

*Log created by Fairy 🧚*

### 📋 September 15, 2026
- Shaun created the Supabase project `anse-db`; connected via **Session Pooler** (port 5432, IPv4, supports DDL) with `sslmode=require`
- Created `backend/.env` (gitignored) and `backend/.env.example` (template)
- `requirements.txt`: added `psycopg2-binary>=2.9.9`, `dj-database-url>=2.1.0`
- `settings.py`: loads `.env`, parses `DATABASE_URL` with `ssl_require=True`, `conn_max_age=600`, SQLite fallback
- Python 3.14 venv; `python manage.py migrate` applied 18 migrations across 4 apps to Supabase ✅

*Log created by Fairy 🧚*

### 📋 September 25, 2026 (12:16–12:30 PM PHT)
- Installed `google-adk` 2.9.2 (+ ~40 deps) into **global** Python 3.14 to fix the import in `MODEL/AGENT/agent.py`
- **Prompt-injection fix:** the bot explained what a system prompt is instead of refusing. Causes: (1) `backend/chat/views.py` had an old, unguarded copy of the system instruction — and the frontend talks to Django, not the agent; (2) vague rules don't work on smaller models like `gemma-4-26b-a4b-it`
- Rewrote the instruction with an explicit `STRICT RULES` section and concrete refusal examples; synced both files
- Shaun added a `# pyrefly: ignore [missing-import]` comment and cleaned `##` markers in `agent.py`
- **Takeaways:** keep prompts in sync (now solved — single copy); smaller models need explicit examples

*Log created by Fairy 🧚*
*Verified by Shaun*

### 📋 Between Sessions (late Sep – mid Oct, from git history)
- Progress and analysis UI finished; Dashboard, Account, and Settings pages got UI
- Shaun switched chat from Gemini to local **Ollama** (`qwen3:4b`); removed ADK code from `agent.py` (left a TODO stub)

### 📋 October 17, 2026
- **Project overview** and doc audit — found `CLAUDE.md` status, paths, and README out of date
- **AI model → self-hosted pretrained Qwen:**
  - New `MODEL/server.py` — FastAPI service (`POST /chat`, `GET /health`, port 8001), loads the model once at startup
  - `MODEL/AGENT/agent.py` — `QwenAgent`: loads `Qwen/Qwen3-4B` via Transformers in 4-bit NF4, Qwen chat template with thinking off, one generation at a time; holds the only system prompt
  - New `MODEL/requirements.txt` and `MODEL/.env.example`
  - `backend/chat/views.py` — forwards to the model service; removed duplicate prompt; trims history to 20 turns; 8000-char message limit; generic errors to the browser
  - `backend/requirements.txt` — replaced unused `google-genai` with `requests`; `backend/.env.example` — added `MODEL_SERVICE_URL`, `MODEL_SERVICE_TIMEOUT`
- **Tech stack confirmed by Shaun:** React, Django, Tailwind CSS, Qwen, Supabase PostgreSQL
- **Docs consolidated:** merged `_fairy/` docs, all `SESSION_LOG_*.md`, and `READ ME BEFORE RUNNING THE PRJECT.txt` into this file and deleted the originals
- **Verification:** RTX 5050 (8 GB) detected ✅. PyTorch/Transformers not installed; model service and end-to-end chat **not yet tested** ⏳
- Raised architecture concerns — see [Open Concerns](#-open-concerns)
- **Next session:** install PyTorch in `MODEL/` and test a chat message end-to-end

*Log created by Fairy 🧚*
*Verified by Shaun*

### 📋 October 17, 2026 — Session 2 (Run + Supabase Schema)
**Run check**
- Fresh checkout at `Documents/GitHub/ANSE`: ran `npm install`, created `backend/venv` and installed `requirements.txt`
- Frontend (5173) ✅ and backend (8000, `/api/test/` → `BL IS LIFE`) ✅. Chat in the browser shows the "Cannot connect to the AI service" error, since the model service isn't set up yet. The error is handled correctly

**Supabase schema (schema only, no endpoints), requested by Shaun**
| Area | What changed |
|------|--------------|
| `settings.py` | Removed the SQLite fallback. Supabase is required (`ImproperlyConfigured` if no DB). Added `DB_*` parts, `DB_SSLMODE`, `DB_CONNECT_TIMEOUT`, `DB_CONN_MAX_AGE`, `DB_CONN_HEALTH_CHECKS`, `DB_DISABLE_SERVER_SIDE_CURSORS`. Registered `accounts`, `study`, `progress` |
| `backend/.env.example` | Documented every DB variable |
| New apps | `accounts`, `study`, `progress`: models, admin, migrations |
| `chat`, `schedules` | Added `Conversation`/`Message` and `StudyTask` models + admin |
| `progress/migrations/0002_seed_achievements.py` | Seeds the 8 badges from `account.jsx` |
| Tests | `study/tests.py`, `progress/tests.py`: unique subject names, quiz limits, duration > 0, one badge per user, seed count |
| `db.sqlite3` | Deleted with `git rm` (it was tracked even though it's in `.gitignore`). It only held Django's built-in tables, no user data |
| Docs | New `docs/database/MINDMAP.md` (Mermaid mindmap + ERD + page→table map) and `docs/database/NORMALIZATION.md` (UNF → 3NF) |

**Verification**
- `manage.py check` → 0 issues ✅; `makemigrations --check` → no changes ✅
- Starting with no DB config → clear `ImproperlyConfigured` error ✅
- **Supabase connected** ✅: PostgreSQL 17.11 via the Session Pooler (`aws-0-ap-northeast-2`), `sslmode=require`. The project was empty before this session
- `migrate` applied **24 migrations** ✅: 13 ANSE tables (22 total with Django's built-ins), all 5 custom constraints, 3 custom indexes, **8 badges seeded**
- `python manage.py test study progress --keepdb` → **7/7 passed** ✅

**Setup gotchas fixed along the way**
- **The frontend `.env` had the Supabase secret key** (`sb_secret_…`) under `VITE_SUPABASE_ANON_KEY`. Anything named `VITE_*` gets built into the browser bundle, and a secret key bypasses Row Level Security. It was never committed or used. **Never put Supabase keys in the frontend.** Django talks to the database, not React
- **`DATABASE_URL` parse error:** the template's `[ ]` were left around the password, and an `@` inside the password must be written as `%40`. The `DB_*` variables avoid the encoding problem
- **Tests need `--keepdb`:** the Session Pooler keeps a connection open to `test_postgres`, so Django can't drop and recreate it. `--keepdb` reuses it. A `test_postgres` database now exists in the Supabase project, and that's expected

**Visual database docs**
- Published **ANSE Database Atlas**, an interactive page: https://claude.ai/artifact/NLUS4hExETF2LMvzokBPty (private; Shaun shares it from the page's Share menu)
  - Part 1: clickable mindmap. Pick a table to see its columns, foreign keys, rules, and which pages use it
  - Part 2: UNF → 1NF → 2NF → 3NF walkthrough with dependency diagrams
  - Part 3: cards for all 13 tables, filterable by app
- Switched to **monochrome** at Shaun's request. Color is kept only for the 4 normalization problem types (repeating group, non-atomic, stored derived, partial/transitive), where it identifies the category
- The Markdown versions in `docs/database/` stay as the in-repo copy

**Claude Code health check (`claude doctor` + `/doctor`)**
| Check | Result |
|-------|--------|
| Install | ✅ One native install, on PATH, v2.1.302 = latest |
| Settings files | ✅ All parse. User deny rules `Read(./.env)`, `Read(./dist/**)`, `Read(./node_modules/**)` are working, and they also block shell reads of `.env` |
| Hooks | ✅ Only superpowers' startup hook (~0.65s) |
| context7 plugin | Was signed out → Shaun signed in via `/mcp` ✅. Fetches current library docs (useful for Django 6 / React 19 / Vite 8 / Tailwind v4) |
| CLAUDE.md | Removed the duplicate "Full Tech Stack" block (27 lines, ~210 est. tokens/session). Its facts remain in the Tech Stack table, Requirements, and Decision 2 |
| Auto mode as default | Declined by Shaun, so prompting stays on |

**Fork workflow**
- Shaun forked the team repo to `ShaunSilog/ANSE` for a personal Supabase copy. `origin` = fork, `upstream` = `YUI-KAEDE/Anse-`
- Documented the fork-first flow (see [Git workflow](#git-workflow--fork-first-team-repo-after-verification)): Fairy pushes to the fork, and the team repo gets changes only after Shaun verifies them
- At the time of writing, the fork is ahead of `upstream/main` by today's commits and 0 behind. **Not yet sent to the team repo**, waiting on Shaun's verification

**Next steps for the team**
1. Each dev puts the Session Pooler connection in their own `backend/.env` (shared privately)
2. Remove the `sb_secret_…` line from `anse/frontend/.env`
3. Shaun verifies the fork → Fairy opens a PR to `YUI-KAEDE/Anse-`
4. Build the API endpoints on top of these models (Phase 1/2)

*Log created by Fairy 🧚*
*Verified by Shaun*

### 📋 October 18–19, 2026 — Session 3 (Visual models + RAG sample)
**Visual models (private artifacts, share from each page's Share menu)**
| Page | Link |
|------|------|
| ANSE System Architecture: frontend, Django, Supabase and model service, with build status, a chat walkthrough and hosting options | https://claude.ai/artifact/8tCxgQTAVY2fG8YZTZPhCE |
| ANSE Scrum Cycle (detailed): events, roles, artifacts, example 6-sprint plan | https://claude.ai/artifact/MdjpxF5VtMvPgJSigiSyv8 |
| ANSE Scrum Loop (simple, black on white, for the thesis) | https://claude.ai/artifact/6oi5owhVTkcnJ36XwVcuwb |

**RAG sample: `MODEL/rag_sample.py`**
- Retrieval-Augmented Generation over a student's study materials: chunk (one `MaterialItem` = one chunk) → index → retrieve top-k by cosine similarity → put the notes in the **user** message → `QwenAgent.generate`
- Two retrievers: `TfidfRetriever` (pure Python, keyword match, runs now) and `EmbeddingRetriever` (`all-MiniLM-L6-v2`, matches meaning, needs `sentence-transformers`)
- The system prompt stays only in `AGENT/agent.py`. Retrieved notes are marked as reference text so instructions inside them are ignored. If nothing scores high enough, the question goes to Qwen unchanged
- Uses built-in sample flashcards, **not wired** into `server.py` or Django yet
- **Verified:** retrieval-only runs ✅ ("powerhouse of the cell" → mitochondria card first; "quadratic equation" → quadratic formula card; "world cup" → no notes). `--generate` not run, since PyTorch isn't installed yet
- **To make it real:** store embeddings in Supabase with pgvector, filter chunks by the logged-in user's subjects, call retrieval inside the model service's `/chat`
- **Kept as a reference only** (Shaun, Oct 19). The model service isn't built yet, so this is not part of the working app

**RAG write-up for the thesis paper**
- Doc **ANSE RAG Algorithm** (Claude Docs, private): https://claude.ai/code/artifact/bc296b40-0d0d-4e46-8417-32fe1b58e9a8
- Written as the *planned* design: overview, components, indexing and query phases, cosine similarity and top-k formulas, pseudocode (Algorithms 1 and 2), flow diagram, worked Biology example, safeguards and limitations, evaluation metrics (Precision@k, Recall@k, MRR, correctness, faithfulness, response time)
- The worked example's scores are illustrative. Starting values k = 3 and τ = 0.35 are proposals, to be tuned in testing
- **Open question for Shaun** (left as a comment in the doc): pgvector in Supabase as the vector store, or a separate store such as FAISS

*Log created by Fairy 🧚*

### 📋 November 5, 2026 — Session 4 (Run check + Supabase keep-alive)
| Step | Result |
|------|--------|
| Run frontend | ✅ Vite on 5173, login page renders (checked in a browser) |
| Run backend | ❌ `FATAL: (ENOTFOUND) tenant/user postgres.gigsdmcsfnzisitkxoda not found`. Most likely the Supabase project paused after 7+ idle days |
| Model service | ⏭️ Skipped. `MODEL/venv` doesn't exist yet |
| Fetch team repo | Nothing new. `upstream/main` still at `7fcaeb9` (Oct 17) |
| Commit `9fc3699` | `MODEL/rag_sample.py`, Session 3 log, `.gitignore` now ignores `.playwright-mcp/` |
| Push | Fork `main`, and team branch `o-eto-na-teh`, so PR #1 now has all 4 commits (Shaun's go-ahead) |
| Keep-alive | New `.github/workflows/supabase-keepalive.yml`. See Decision 3 (Database) |

**Notes for the team**
- GitHub reports the fork moved to `https://github.com/Shaunsilog/ANSE.git` (only the capital letter changed). The old URL redirects
- Keep-alive **verified** ✅: Shaun restored the project and added the `DATABASE_URL` secret, and a manual run passed. The first try failed because the password's `@` wasn't written as `%40`. The error printed part of the password, so Shaun was advised to delete that run and reset the DB password
- Backend restarted after the restore: `/api/test/` → `200 {"message":"BL IS LIFE"}` ✅

**Mobile-friendly frontend (requested by Shaun)**
Rule: every change applies **below 768px only** (Tailwind `md`), so tablet and desktop look exactly as before.
| File | Change on phones |
|------|------------------|
| `sidebar.jsx` | Opening the menu shows a drawer over the page with a dimmed backdrop (tap outside to close). The 4rem icon rail stays in place, so the page doesn't jump |
| `account.jsx`, `setting.jsx` | Removed `min-w-100` (400px) below `md`. It made cards wider than a phone and caused sideways scrolling. Edit Profile button wraps under the name. Activity times wrap on very small phones. Badges in 2 columns (1 below 360px) |
| `progress.jsx` | Title and This Week dropdown stack instead of squeezing |
| `dashboard.jsx` | Card min width (200px) only from 640px up |
| `anseChat.jsx` | Smaller input padding, wider bubbles (80%), shorter placeholder (`Ask ANSE anything...`) so it fits on one line |
| `login.jsx` | Slightly smaller title and card padding |
| All pages | `h-screen` → `h-dvh`, so the chat box isn't hidden behind the phone browser's address bar. Smaller page padding |

**Verification**
- No sideways overflow on any of the 6 pages at 320 / 360 / 375 / 414px ✅ (before: Account and Settings overflowed)
- **Tablet/desktop unchanged** ✅: compared the position and size of every element at 768 / 820 / 1024 / 1280px, old code vs new. The only difference is the invisible sidebar wrapper (same 64px). The pie slices also differed, but only because the chart was mid-animation (no difference at 820px)
- `npm run build` ✅. ESLint has 1 **existing** error: unused `error` in `anseChat.jsx`'s `catch` (was there before this change)
- `login.jsx` loaded `/public/eye.png`, which works in dev but breaks after a build → fixed to `/eye.png` in the deploy prep below

**Deployment decided: Vercel + Render + Supabase** (Qwen hosting later). Full setup is in Architecture → Deployment
| File | Change |
|------|--------|
| `backend/requirements.txt` | `gunicorn` (production server), `whitenoise` (admin CSS when `DEBUG=False`) |
| `backend/backend/settings.py` | Adds Render's `RENDER_EXTERNAL_HOSTNAME` to `ALLOWED_HOSTS` automatically. WhiteNoise middleware + `STORAGES`. When `DEBUG=False`: trust Render's HTTPS header, secure session/CSRF cookies. Local dev unchanged |
| `backend/.env.example` | List of the Render environment variables |
| `anse/frontend/src/components/anseChat.jsx` | API address from `VITE_API_URL` (fallback `localhost:8000`). Error message no longer mentions localhost |
| `anse/frontend/src/components/login.jsx` | `/public/eye.png` → `/eye.png` |
| `anse/frontend/vercel.json`, `anse/frontend/.env.example` | New. SPA rewrite, and `VITE_API_URL` template |
| `.gitignore` | `staticfiles/` (collectstatic output) |

**Verification (production settings simulated locally: `DEBUG=False`, fake Render/Vercel URLs)**
- `collectstatic` ✅ (157 files), `migrate --check` ✅ (no pending migrations)
- `check --deploy`: 3 warnings, all expected. Weak local `SECRET_KEY` (Render gets a new one), no SSL redirect (Render's proxy already forces HTTPS), no HSTS (left off until the domain is final)
- Requests through Django: Render host + Vercel origin → `200` + CORS header ✅; unknown origin → no CORS header ✅; unknown host → `400` ✅; chat preflight → `200` ✅; admin CSS via WhiteNoise → `200 text/css` ✅
- Frontend build with `VITE_API_URL` → Render URL in bundle, no `localhost` ✅; without it → falls back to `localhost:8000` ✅; eye icons in `dist` ✅
- Local dev after the changes: `/api/test/` → `200` ✅
- gunicorn itself can't run on Windows, so the start command is first tested on Render

**Live deploy** 🚀
| Part | URL | Status |
|------|-----|--------|
| Frontend (Vercel) | https://lms-anse.vercel.app | ✅ Loads; refreshing `/dashboard` works (SPA rewrite) |
| Backend (Render) | https://anse-34y3.onrender.com | ✅ `/api/test/` → `200 BL IS LIFE`; CORS preflight from the Vercel origin → `200` |

Render deploy fixes, in order (all were environment variables, no code changes):
1. `requirements.txt` not found → Root Directory set to `backend`
2. `ImproperlyConfigured: No database configured` → Render doesn't read `backend/.env`, so the DB variables were added in Render's Environment tab
3. `dj_database_url.ParseError` → the `@` in the password wasn't encoded. Switched to the separate `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD` variables (no encoding needed) and deleted `DATABASE_URL`
4. `password authentication failed` → `DB_PASSWORD` must be the raw password (`@`, not `%40`). Supabase's pooler drops the `.project-ref` part of the username in this error, so it says `"postgres"` even when `DB_USER` is correct
5. `corsheaders.E013 … missing scheme` → CORS/CSRF origins need `https://`

**Page titles:** `index.html` title `frontend` → `Login | ANSE` (+ description / Open Graph tags), which is what shared links show. `App.jsx` sets a tab title per page (`Dashboard | ANSE`, …)

**iPad `ERR_SSL_PROTOCOL_ERROR`** ✅ Resolved on Shaun's side. The site itself was fine (it loaded from the laptop at the same time). If it happens to someone else, check the network (some filter `*.vercel.app`), VPN/DNS profiles, and the device date. A custom domain also avoids `*.vercel.app` filters
- `index.html` points to `/favicon.svg`, which doesn't exist in `public/` (404). Harmless, but there's no tab icon

*Log created by Fairy 🧚*

### 📋 November 5, 2026 — Session 5 (Removed the `schedules` app)
Requested by Shaun. `schedules` started as Jonna's practice app for learning Django (the `GET /api/test/` → `BL IS LIFE` check). The connection is proven, so the whole app was removed, including the `StudyTask` table added on Oct 17.

| Step | Result |
|------|--------|
| Data check | `StudyTask` had **0 rows**, so no data was lost |
| Supabase | `migrate schedules zero` dropped `schedules_studytask` and its `django_migrations` row. `remove_stale_contenttypes` removed its content type and admin permissions |
| Code | Deleted `backend/schedules/`; removed it from `INSTALLED_APPS` and the `api/` route from `backend/urls.py` |
| Docs | `docs/database/MINDMAP.md` and `NORMALIZATION.md` no longer list `StudyTask` (now **12 ANSE tables**). This file: structure, Django apps, models, endpoints, build order |

**Verification**
- `manage.py check` → 0 issues ✅; `makemigrations --check` → no changes ✅; `migrate --check` → nothing pending ✅
- `python manage.py test --keepdb` → **7/7 passed** ✅
- Supabase: `to_regclass('public.schedules_studytask')` → `None` ✅
- No code left references `schedules`, `StudyTask`, or `/api/test/` ✅ (only past Session History entries, kept as history)

**Effects on hosting**
| Host | Effect |
|------|--------|
| Supabase | Table already dropped (done from local, same database Render uses) |
| Render | Picks up the change on the next deploy. `migrate` in the build has nothing to do. `/api/test/` now returns `404`. Use `/admin/login/` (→ `200`) to check the backend is awake. If Render's **Health Check Path** setting is `/api/test/`, change it or clear it, or deploys will fail |
| Vercel | No change. No frontend page calls `/api/test/` or shows tasks |

**Notes for the team**
- The test database `test_postgres` may still have an old `schedules_studytask` table. That's harmless, since tests never touch it
- **ANSE Database Atlas** republished (same link, version 3): 12 tables, 4 apps. `StudyTask`, its "Task status" 3NF example and the `schedules` filter were removed
- **Excel normalization workbook** (for the thesis, kept **outside the repo** at Shaun's request): `C:\Users\ShaunSilog\Documents\ANSE Database Normalization.xlsx`. Sheets: Overview, UNF, 1NF, 2NF, 3NF, Final Schema, Columns, Computed Metrics. Counts and metrics are live formulas (48, recalculated in Excel, 0 errors). Blue cells are sample inputs
- The Settings page's "Study Reminders" toggle (`UserPreference.study_reminders`) has no task due dates to remind about anymore. Decide later what it reminds about
- Jonna: `/api/test/` is gone. If your local setup checks it, use `/admin/login/` instead

*Log created by Fairy 🧚*

### 📋 November 5, 2026 — Session 6 (Lucidchart normalization visual)
Requested by Shaun. A Lucidchart version of `docs/database/NORMALIZATION.md`, for the thesis and the team.
- **Document:** ANSE Database Normalization (UNF to 3NF): https://lucid.app/lucidchart/4c58188a-3962-41cc-a1b2-7e6d1fa821fe/edit (in Shaun's Lucid account; share it from Lucid's Share button)

| Page | Content |
|------|---------|
| 1. Overview | UNF → 1NF → 2NF → 3NF flow, the rule for each step, color legend, result + StudySession trade-off |
| 2. UNF | The one big "student record" from the React sample data, each problem tagged by type |
| 3. 1NF | What changed + the "Mon 3.2h" → `StudySession` rows example |
| 4. 2NF | Badges before (key `(user_id, achievement)`) → `Achievement` catalog + `UserAchievement` link |
| 5. 3NF | Transitive dependencies removed + the "computed, never stored" table |
| 6. Final Schema | All 12 ANSE tables + `auth_user`, database rules, deletion rules |

- Same style as the Database Atlas: grayscale, with color only for the 4 problem types (+ green for "fixed")
- **Verification:** exported pages 1, 4 and 5 as PNG and checked them. Lucid's validator reports no text overflow, block overlap, or lines crossing blocks on any page ✅
- Gotcha: Lucid's importer ignored the given table column widths and fixed every row at 44px, so long cells were cut off. Fixed afterwards with Lucid's table script API (real column widths + rows that grow to fit the text)

*Log created by Fairy 🧚*

### 📋 November 6, 2026 — Session 7 (Merged Jonna's frontend, removed template data)
Requested by Shaun. Jonna's new frontend was a template with sample values, so it was merged and then turned into pages where users enter their own data.

**Merged from the team repo**
- `upstream/main` (`7e32447`): only the merge of PR #1, no file changes
- `upstream/backup-current-code` (`0309414`, `90880c7`): subject cards on the dashboard and the subject page. **Correction (Shaun, Nov 6):** this branch is Jonna's save from before she merged PR #1, not the team's main line. The team repo's `main` is the source of truth and doesn't contain this frontend work
- Conflicts in `dashboard.jsx` and `anseChat.jsx` kept both sides: Jonna's layout and hover color, plus the mobile-friendly classes from `6259840`

**Changes after the merge**
| File | What changed | Why |
|------|--------------|-----|
| `components/sample.jsx` | Removed | Unused older subject page that failed lint. Nothing imported it |
| `src/subjectStore.js` | New: load, save and delete subjects in `localStorage` | A direct link opens a fresh page, so the dashboard and subject page need shared data. **Temporary**: swap these functions for API calls when the `study` app has endpoints |
| `components/subjectPage.jsx` | Removed all sample data. The subject name is now an editable field. The page reads the id from the `/subject/:subjectId` URL and shows the sidebar | Direct links work for any subject |
| `components/subjectPage.jsx` | Materials, flashcards and Q&A now belong to each module | With shared lists, anything added to one module appeared in all of them |
| `components/dashboard.jsx` | Removed sample subjects and stats. Total Subjects and Study Materials are calculated from the user's data. Clicking a card now opens `/subject/<id>`. Removed the "Last studied" line | Nothing records study activity, so the line could never be accurate |
| `components/anseChat.jsx`, `subjectPage.jsx` | Fixed the remaining lint errors | `npm run lint` is clean again |
| `backend/.env.example` | Deleted (Shaun's local change, pushed at Shaun's request). The setup steps now point to the variable table instead | Setup steps shouldn't mention a missing file |

**How direct links behave**
- `/subject/<any-id>` for a new id opens with an empty name field. Nothing is saved until the user types a name or adds a module
- A subject with modules but no name shows as "Untitled subject" on the dashboard

**Verification** (fresh browser storage, Playwright)
- ✅ `npm run lint` and `npm run build` pass
- ✅ Dashboard starts empty, with stats `0 | 0 | 0h | 0 days`
- ✅ Direct link: blank name, saved only after input, still there after refresh
- ✅ Modules, an upload, a flashcard and a Q&A entry all work. A second module doesn't show the first module's data
- ✅ After a refresh, data stays. The file's name stays but its Open button is disabled
- ✅ Rename, add and delete subject all reach the dashboard. Delete survives a refresh
- ✅ 375px wide: no sideways scrolling on the dashboard or subject page. No console errors

**Notes for the team**
- Data is per browser and per device, and it is **not** tied to a login. Anyone using the same browser sees the same subjects, and logging out doesn't clear them. Fix this when real auth and the `study` endpoints arrive
- Study Time, Study Streak and "Sessions completed today" aren't connected to saved data yet
- Progress, Account and Settings still show hardcoded values
- The upload picker accepts `.docs`, which looks like a typo for `.docx`. Not changed
- These changes are on Shaun's fork only, so nothing has gone to the team repo

*Log created by Fairy 🧚*

### 📋 November 6, 2026 — Session 8 (Supabase matched to the frontend, leftovers removed)
Requested by Shaun. The Dashboard and Subject pages collect values the database had no place for, and the tables needed checking for leftovers.

**Schema changes** (migrations `accounts/0002`, `study/0002`, `progress/0003`, all applied to Supabase)
| Table | Change | Frontend value |
|-------|--------|----------------|
| `study_subject` | Added `link_id`, `icon`, `color`. `name` can be blank | `/subject/<id>` link, Add Subject icon and color, "Untitled subject" |
| `study_module` | **New table**: `subject`, `name`, `created_at` | Modules and their date |
| `study_studymaterial` | Now belongs to a module. Removed `subject` and `material_type`. `title` can be 255 characters | Uploaded files in the Materials tab |
| `study_materialitem` | Now belongs to a module. Removed `material`. Added `item_type` | Flashcards and Q&A tabs |
| `accounts_userpreference` | Added `pomodoro_minutes` (default 25, limited to 1–180) | Study Timer custom duration |
| `progress_studysession` | New activity type `study_timer` | Completed timer sessions |
| `progress_quizattempt` | `material` replaced by `module` | Flashcard and Q&A sets no longer exist as their own rows |

Dates, material counts, study time and streaks are still computed, never stored.

**Leftovers removed** (`postgres` and `test_postgres`)
| Item | Details |
|------|---------|
| `schedules_studytask` table | 0 rows, nothing referencing it. Session 5 dropped it, but it was created again on Nov 5 at 15:35 PHT, by something still running the old migration. **The cause wasn't found.** If it returns, check for a machine or branch still running the `schedules` app |
| `schedules` bookkeeping | 1 migration record, 1 content type, 4 permissions |

**Checked and kept:** the `auth_*` and `django_*` tables (Django needs them), the empty feature tables (planned features), and the 8 achievements (the badge catalog). Supabase's own `auth`, `storage`, `realtime` and `vault` schemas weren't touched.

**Row-level security:** Django creates tables with it off, and Supabase's public roles have access to every table here. `study/0002` turns it on for `study_module`, and a test checks that. **Any future migration that creates a table must do the same.**

**Verification**
- ✅ `python manage.py test --keepdb`: 16/16 passed (9 new)
- ✅ `makemigrations --check` and `migrate --check`: nothing pending
- ✅ Supabase: every table matches a model, no table has row-level security off, 8 achievements kept

**Notes for the team**
- **The frontend doesn't use these tables yet.** There are no study API endpoints, so user data is still in `localStorage`
- Subject names must be unique per user in the database, but the Add Subject form allows duplicates. The API will need to show an error for that
- Not updated, so now out of date: ANSE Database Atlas, the Lucidchart normalization diagram, and the Excel normalization workbook
- Anyone with their own database must run `migrate`. It stops with an error if the changed study tables already have rows, so those rows can be moved on purpose

*Log created by Fairy 🧚*

### 📋 November 6, 2026 — Session 9 (Run check)
| Step | Result |
|------|--------|
| Frontend | ✅ Already running on 5173, so it wasn't restarted. Login → Dashboard → ANSE AI pages all load in a browser |
| Backend | ✅ Started on 8000. `/admin/login/` → 200, `migrate --check` → nothing pending (Supabase reachable) |
| Model service | ⏭️ Not started. `MODEL/venv` doesn't exist yet |
| Chat | ⚠️ `POST /api/chat/` → 502, and the page shows "Cannot connect to the AI service". This is the expected handled error without the model service |

**Notes for the team**
- `/api/test/` → 404 is expected, since it was removed on purpose with the `schedules` app. `/admin/login/` is the smoke check
- No code changed

*Log created by Fairy 🧚*

Not yet verified by Shaun.

### 📋 November 6, 2026 — Session 10 (n8n verifies Google sign-ups)
Requested by Shaun, who chose to have n8n do the check instead of Django. **Published and connected to the app, but a real Google sign-in hasn't been tested yet.**

**Workflow:** `ANSE - Verify Google Sign-ups` (`945Hx2V34FHqZIIe`) in Shaun's personal n8n project: https://khylepanganiban.app.n8n.cloud/workflow/945Hx2V34FHqZIIe

| Step | What it does |
|------|--------------|
| 1. Webhook | `POST /webhook/anse/google-register` with `{ "credential": "<Google ID token>" }`. Needs a secret header, so only Django can call it |
| 2. Ask Google | Sends the token to Google's `tokeninfo` endpoint, which checks the signature and expiry |
| 3. ANSE checks | The token was issued for ANSE's Client ID, by Google, with a verified email |

| Response | Meaning |
|----------|---------|
| `200 { valid: true, google_id, email, name, given_name, family_name, picture }` | Verified. Django can create the account or log the user in |
| `401 { valid: false, error: "invalid_token" }` | Rejected: bad or expired token, another app's token, or unverified email |
| `503 { valid: false, error: "verification_unavailable" }` | Google couldn't be reached. Ask the user to try again |

Data from successful production runs isn't stored in n8n, since it contains ID tokens and student emails.

**Verification**
- ✅ `validate_workflow` passes
- ✅ Google really returns `400 invalid_token` for a junk token
- ✅ Simulated data reached the right response: valid token → 200; another app's token, unverified email and bad token → 401; Google 503 → 503
- ✅ Published webhook: no secret → `403`, wrong secret → `403`
- ⏳ **Not tested:** a real Google token, the correct secret, the response bodies as a client receives them, and the network-failure branch

**Still needed**
1. ✅ Shaun: created the Google OAuth Client ID and put it in the `Config` node
2. ✅ Shaun: created the webhook's Header Auth credential (saved as `Header Auth account 4`, header `X-ANSE-Secret`)
3. ✅ Published with Shaun's go-ahead. Shaun also confirmed the `khylepanganiban` n8n account is fine to use
4. ✅ Built the "Continue with Google" button and the Django endpoint (below)
5. ⏳ Shaun: finish the setup under **To make it work** below, then try a real sign-in

**Notes for the team**
- This changes part of Decision 2: Django still issues the JWT cookies, but n8n does the Google check. See Open Concern 8

**App code**
| File | Change | Why |
|------|--------|-----|
| `backend/accounts/views.py`, `urls.py` | New `POST /api/auth/google/`. Asks n8n about the token, then creates or finds the account plus its `UserProfile` and `UserPreference` | Django makes the n8n call, so the browser can't fake the answer |
| `backend/accounts/tests.py` | 18 new tests. Only the HTTP call to n8n is faked | Written first, and seen failing before the code existed |
| `backend/backend/urls.py` | Added `api/auth/` | Route for the endpoint |
| `anse/frontend/src/components/login.jsx` | Google button on both tabs: "Sign in with Google" on Log In, "Sign up with Google" on Sign Up. Hidden unless `VITE_GOOGLE_CLIENT_ID` is set | Uses Google's own script, so no new npm package. Both use the same endpoint, so signing in with a new Google account also creates it |
| `anse/frontend/.env.example` | Documented `VITE_GOOGLE_CLIENT_ID` | Setup template |

How accounts work:
- The username is `google_<Google ID>`, so **no database migration was needed**
- Students are matched by Google ID, never by email. An existing account with the same email isn't merged or taken over
- Google accounts have no usable password

**Verification (app code)**
- ✅ `python manage.py test --keepdb`: 34/34 passed. `check` and `makemigrations --check`: clean
- ✅ `npm run lint` and `npm run build` pass
- ✅ Live backend: no token → `400`. Junk token → `503`, the expected result while `backend/.env` doesn't have the n8n variables. CORS preflight from `localhost:5173` → `200`
- ✅ The button shows on the login page, styled to fit the card
- ❌ Google's console error: `The given origin is not allowed for the given client ID`. `http://localhost:5173` isn't accepted yet, so sign-in can't work locally until that's fixed. New origins can also take a few minutes to apply

**To make it work**
1. Google Cloud → **Clients** → `ANSE Web`: check **Authorized JavaScript origins** has exactly `http://localhost:5173` and `https://lms-anse.vercel.app`, then wait a few minutes
2. Add to `backend/.env`, then restart Django: `N8N_GOOGLE_VERIFY_URL=https://khylepanganiban.app.n8n.cloud/webhook/anse/google-register` and `N8N_WEBHOOK_SECRET=<the secret from n8n>`
3. Try a real sign-in with a Google account listed under **Test users**
4. For the live site: add the same two variables in Render, and `VITE_GOOGLE_CLIENT_ID` in Vercel. Then push, which needs Shaun's go-ahead

`VITE_GOOGLE_CLIENT_ID` was already added to the local `anse/frontend/.env` (gitignored).

**Known limits**
- The login session, rate limits and email forms that were missing here were built in Session 11

**Getting the Google Client ID (free)**
Google Cloud Console is the only direct way to get a Google Client ID. OAuth Client IDs cost nothing and shouldn't need a card or billing account.
1. Create the project `ANSE`: https://console.cloud.google.com/projectcreate
2. Open sign-in setup with that project selected: https://console.cloud.google.com/auth/overview. Fill in the app name and support email
3. Under **Clients**: **Create client** → **Web application**
4. Authorized JavaScript origins: `http://localhost:5173` and `https://lms-anse.vercel.app`
5. Copy the Client ID into the workflow's `Config` node. The client secret isn't used
6. While building, the app stays in "Testing" (100 test users, added by hand). Click **Publish app** before real students use it. With only email, profile and openid, no app review is needed, but Google may show a "not verified" notice until the brand check passes

**Payment wall:** Shaun hit one during setup, on a site never confirmed, and got past it, since the Client ID was created. Most likely it was Google Cloud's free trial sign-up, which asks for a card but isn't needed here. If it returns, don't enter a card; use the direct links above.
| Where it appears | Meaning | What to do |
|------------------|---------|------------|
| The direct links still force a card | Not the normal flow, cause unknown | Try another Google account (school or work accounts can have restrictions), or check the exact wording |
| Prompt to enable billing on a project | Probably opened a paid product (Compute, Maps) | Go back to the sign-in setup link |
| n8n says "upgrade" or "trial ended" | The n8n Cloud plan, which would block the workflow itself | Self-host n8n, or move the Google check into Django (free, and removes the n8n dependency) |

**Other free options**
| Option | Google sign-in? | Catch |
|--------|-----------------|-------|
| Firebase Auth | Yes, sets up the Google client itself | Still a Google project. Different tokens, so the workflow needs rework |
| Clerk / Auth0 free tier | Yes | Another outside login service, production still needs a Google client, and n8n has nothing left to verify |
| Email verification link | No | Uses the existing n8n SMTP credential, with no Google setup. Replaces Google sign-in, and needs a Django register endpoint |
| Supabase Auth | Yes | Still needs a Client ID from the Google console, so it saves nothing |

**Other notes**
- The chat error reads "running?. Please try again." with a stray `?.`, because the frontend adds its own period (`anseChat.jsx`). Not fixed

*Log created by Fairy 🧚*

Not yet verified by Shaun.

### 📋 November 6, 2026 — Session 11 (Login sessions, rate limits, email + password)
Requested by Shaun. **Built and tested locally, but real emails can't go out yet and nothing is deployed.**

**Choices made, and why**
| Choice | Why |
|--------|-----|
| JWT in HttpOnly cookies, 5 min access + 7 day refresh, old refresh tokens cancelled | The plan from Decision 2 |
| Vercel forwards `/api` to Render | Free way to solve Open Concern 7. A shared custom domain costs money |
| n8n sends the email | Render's free plan blocks SMTP, and n8n already has an SMTP credential |
| Accounts use Django's `is_active` and the email as username | No changes to our own tables |
| `/api/chat/` now needs a login | Open Concern 2. A per-user limit needs a user |

**Rate limits** (`DEFAULT_THROTTLE_RATES` in `settings.py`)
| Limit | Rate | Protects |
|-------|------|----------|
| Chat, per user | 20/min | The GPU |
| Any endpoint | 300/min per user, 120/min per IP | Everything else |
| Login, per email | 10/hour | Password guessing |
| Login, per IP | 20/min | Trying many accounts |
| Sign-ups, per IP | 20/hour | Fake accounts |
| Google checks, per IP | 30/min | n8n executions |
| Email links, per IP | 20/min | Link guessing and email requests |
| Verification emails, per address | 3/hour, silently | Flooding someone's inbox |

**Safety behavior**
- Sign-up and resend give the same answer whether or not an email is registered. Log in only says "verify your email" to someone who has the right password
- Registering an email again can't change its password
- The emailed link works once, expires in 3 days, and activates only when the page POSTs it, so email scanners can't use it up
- Cookies are HttpOnly, SameSite=Lax, and HTTPS-only in production

**Files**
| File | Change |
|------|--------|
| `backend/accounts/views.py`, `urls.py` | Register, verify, resend, login, logout, refresh, me. Google sign-in now starts a session |
| `backend/accounts/authentication.py`, `throttles.py` | Reads the session cookie; rate limits |
| `backend/accounts/migrations/0003_...py` | Row-level security on the 2 logout tables (rule from Session 8) |
| `backend/accounts/test_auth.py`, `backend/chat/test_access.py` | 50 new tests, written first and seen failing |
| `backend/chat/views.py` | Login required, per-user limit |
| `backend/backend/settings.py`, `requirements.txt` | JWT, cookies, limits; `djangorestframework-simplejwt` |
| `anse/frontend/src/api.js` | New. All Django calls go through it |
| `components/login.jsx` | Working forms, messages, resend link |
| `components/verifyEmail.jsx`, `protectedRoute.jsx` | New |
| `App.jsx`, `sidebar.jsx`, `anseChat.jsx` | Protected routes, real logout, chat through `api.js` |
| `anse/frontend/vercel.json`, `.env.example` | `/api` forwarding |

**n8n:** new draft `ANSE - Send Verification Emails` (`kLqRJGlBxzzH48qk`): https://khylepanganiban.app.n8n.cloud/workflow/kLqRJGlBxzzH48qk. Uses `SMTP account 13` and the same webhook secret. **Needs a sender address, and isn't published**

**Supabase:** applied the migrations. Added `token_blacklist_outstandingtoken` and `token_blacklist_blacklistedtoken`, both with row-level security on. No `public` table has it off

**Verification**
- ✅ `python manage.py test --keepdb`: 84/84 passed. `makemigrations --check` and `migrate --check`: clean
- ✅ `npm run lint` and `npm run build` pass
- ✅ Browser run with a test account: logged out, `/dashboard` goes to `/`. Sign up → unverified login is refused with a resend link → verification link → log in → dashboard → reload stays logged in → expired access token renews by itself → reused link is refused → logout → `/dashboard` goes to `/`
- ✅ Cookies are HttpOnly and JavaScript can't see them
- ✅ Chat: logged out → `401`, logged in → reaches the model service step (`502`, as it isn't running)
- ✅ Test account and its token rows deleted from Supabase
- ⏳ **Not tested:** a real email, a real Google sign-in (Google still rejects the `localhost:5173` origin), and everything on the live site: the `vercel.json` forwarding, HTTPS-only cookies and real IPs. The n8n email workflow was only run with simulated sending. The verification link in the browser run was generated locally, not received by email. Frontend behavior has no automated tests

**To make it work**
1. n8n: open the workflow above, set **From Email** on `Send Verification Email` to the address your SMTP account sends from, save. Then Fairy publishes it after Shaun's go-ahead
2. Add to `backend/.env`, then restart Django:
   - `N8N_GOOGLE_VERIFY_URL=https://khylepanganiban.app.n8n.cloud/webhook/anse/google-register`
   - `N8N_SEND_EMAIL_URL=https://khylepanganiban.app.n8n.cloud/webhook/anse/send-email`
   - `N8N_WEBHOOK_SECRET=<the secret from n8n>`
3. Google Cloud: fix the JavaScript origins (Session 10)
4. Live site, after Shaun approves a push: in Render add the three variables above plus `FRONTEND_URL=https://lms-anse.vercel.app`. In Vercel add `VITE_GOOGLE_CLIENT_ID`. After deploying, check what Render receives in `X-Forwarded-For` to choose `DRF_NUM_PROXIES`

**Known limits**
- **Forgot password** still does nothing, so a forgotten password locks that student out. This is the next thing to build
- **Same email, two accounts:** signing up with a password and with Google using one address makes two separate accounts. Merging them safely needs its own design
- ~~**Account page** still shows hardcoded data~~ ✅ Fixed in Session 12
- Someone sending wrong passwords can block a student's login for up to an hour (the 10/hour limit). That's the trade-off for slowing guessing
- Vercel's forwarding may cut off very slow chat replies. Check this once the model has a home (replies can take up to 180s)

**Notes for the team**
- Jonna: the backend needs `pip install -r requirements.txt` and `python manage.py migrate`. All pages except login now need an account
- `/api/chat/` called without logging in now returns `401`

*Log created by Fairy 🧚*

Not yet verified by Shaun.

### 📋 November 6, 2026 — Session 12 (Real profile, analytics and badges, then deploy)
Requested by Shaun: the Account page still showed the template after a Google sign-in, and the analytics and achievements should come from real activity.

**The real gap:** nothing recorded study activity, so removing the sample data alone would have left every chart at zero. Recording was built too.

**Where each number comes from**
| On the page | Source |
|-------------|--------|
| Name, email, join date, picture | The logged-in account. Edit Profile saves the name. Email is read-only because it's the login |
| Study time, trend, activity mix, streak | `StudySession` rows |
| Flashcards, Q&A, Materials time | Counted while the tab has content, the page is visible and the student was active in the last 2 minutes. Under 30 seconds doesn't count |
| Study Timer | A finished Pomodoro counts its full length. Breaks and stopped timers don't count. Other tabs don't count while it runs |
| AI Chat | Django records it when the model really replies, as 1 minute per reply (an estimate) |

**Replaced because nothing defined them**
| Old | New | Why |
|-----|-----|-----|
| Completion Rate | Study Sessions (a count) | There are no tasks to complete |
| Subject Performance (Score % + Progress %) | Study Time by Subject | No quizzes exist, and "progress" had no definition |
| "+18% from last week" | "2h last week" | A part-finished week against a whole one misleads |

**Badges** (awarded by Django, once, and kept even if a streak ends)
| Badge | Rule | Can be earned now? |
|-------|------|--------------------|
| First Subject | A named subject exists | ✅ |
| Week Streak | 7 days in a row (text said 12) | ✅ |
| Dedicated | 30 days in a row (text said "Study every day") | ✅ |
| Time Master | 25 hours in total | ✅ |
| Smart Learner | 50 AI replies | ✅ Needs the model service |
| Book Worm | 100 flashcards | ❌ Flashcards are still only in the browser |
| Perfect Score | 100% on a quiz | ❌ Rule is written, but there's no quiz screen |
| Progress | Improved by 20% | ❌ Needs quizzes to compare |

**Files**
| File | Change |
|------|--------|
| `backend/accounts/views.py`, `backend/backend/urls.py` | `GET`/`PUT /api/user/profile/`, new routes |
| `backend/progress/stats.py`, `activity.py`, `views.py`, `urls.py` | Computed numbers, recording, badge rules, endpoints |
| `backend/progress/migrations/0004_badge_text_matches_rules.py` | Badge text matches the rules (no table changes) |
| `backend/study/subjects.py`, `views.py`, `urls.py` | Keeps one `Subject` row per subject |
| `backend/chat/views.py` | Records each reply. The student still gets the reply if that fails |
| `backend/accounts/test_profile.py`, `backend/progress/test_activity.py` | 66 new tests, written first and seen failing |
| `anse/frontend/src/studyActivity.js` | New: time counting and reporting |
| `components/account.jsx`, `progress.jsx`, `dashboard.jsx`, `subjectPage.jsx` | Sample data removed, real data and empty states added |

**Verification**
- ✅ `python manage.py test --keepdb`: 150/150 passed. `makemigrations --check` and `migrate --check`: clean
- ✅ `npm run lint` and `npm run build` pass
- ✅ Browser run with a test account: new account shows zeros and no sample values. Added a subject, spent 40 seconds on flashcards, ran a real 1-minute timer → 2 sessions saved, Progress and Account updated, First Subject earned, pie and bar charts drew
- ✅ 375px wide: no sideways scrolling on the Progress page
- ✅ Test account and its token rows deleted. Shaun's account untouched

**Verification email**
- ✅ Checked the code: Django sends `to: user.email`, and the n8n node sends to exactly that, so the link goes to the address the student registered
- The workflow had never been published, so no email could go out. Published with Shaun's go-ahead
- ✅ Published webhook refuses a request with no secret (`403`)

**Deploy** (commit `4ea9704`, pushed to the fork only, not the team repo)
| Piece | Result |
|-------|--------|
| n8n | ✅ `ANSE - Send Verification Emails` published |
| Render | ✅ Deploy live. Added `N8N_GOOGLE_VERIFY_URL`, `N8N_SEND_EMAIL_URL`, `FRONTEND_URL`. `/api/progress/stats/` → `401` without a login, as expected |
| Vercel | ✅ New bundle live, with no sample data in it. `/api` forwarding to Render works, and refreshing `/progress` works |
| Supabase | ✅ Badge text migration applied |

**Still needed on the live site (Shaun)**
1. Render → Environment: add `N8N_WEBHOOK_SECRET`, the same value as `backend/.env`. Until then a junk Google token through the live site returns `503`, and no emails can go out. It wasn't set by Fairy, so the secret stays out of chat logs
2. ~~Vercel: add `VITE_GOOGLE_CLIENT_ID`~~ No longer needed. Vite copies `VITE_*` values in at build time, so the live build had no ID and dropped the button. The public ID is now in `login.jsx`
3. Register on the live site with a real address and check that the email arrives. **A real email hasn't been tested yet**
4. Set `DRF_NUM_PROXIES` after checking what Render receives in `X-Forwarded-For`. Until then, IP rate limits can be dodged (Concern 10)

**Notes for the team**
- **Known limits:** subjects and flashcards are still per browser (Concern 9). Deleting a subject there keeps its row and study history on the server. Time spent reading an opened file in another tab doesn't count, because the page is hidden. Stopping a timer early records nothing
- The Dashboard's numbers take a few seconds to appear locally, because each query travels to Supabase in Korea
- Jonna: run `python manage.py migrate`, and see Concern 12

*Log created by Fairy 🧚*

Not yet verified by Shaun.
