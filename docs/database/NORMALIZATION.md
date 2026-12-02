# 📐 ANSE Database Normalization (UNF → 1NF → 2NF → 3NF)

> This explains **why** the ANSE schema looks the way it does. It starts from the
> hardcoded sample data in the React pages and normalizes it step by step until
> it reaches **Third Normal Form (3NF)**, which is the schema now in `backend/`.

---

## 0. Unnormalized Form (UNF): the data as the frontend shows it

If all the sample data in `account.jsx`, `dashboard.jsx`, `progress.jsx`, and `setting.jsx`
were dumped into one big "student record", it would look like this:

| Field | Example value | Problem |
|---|---|---|
| name | Trixia Castillo | Full name in one field (not atomic) |
| email | tbcstll24@example.com | |
| joined | January 2026 | |
| achievements | 12 | **Stored count**: goes out of date |
| streak | 7 | **Stored count**: goes out of date |
| totalSubjects, studyMaterials | 6, 129 | **Stored counts** |
| subjects | Math, Science, History, … | **Repeating group** |
| subjectScores | Math 88 / 82%, Science 94 / 91%, … | **Repeating group** + stored averages |
| studyTimeData | Mon 3.2h, Tue 4.5h, … | **Repeating group** + stored totals |
| activityData | Flashcards 40%, PPT 25%, … | **Repeating group** + stored percentages |
| earnedBadges | 🏆 First Subject, 🔥 Week Streak, … | **Repeating group** + badge details copied per user |
| recentActivities | "Completed flashcard set, Mathematics, 2 hours ago", … | **Repeating group** + text that describes other data |
| notifications | push=on, email=off, reminders=on | |
| chatHistory | [{text, sender, time}, …] | **Repeating group** |

---

## 1. First Normal Form (1NF): atomic values, no repeating groups

**Rule:** every cell holds one value, and there are no lists inside a row. Each row has a primary key.

What changed:
- **Split repeating groups into their own tables**, one row per item:
  `Subject`, `Module`, `StudyMaterial`, `MaterialItem`, `StudySession`, `QuizAttempt`,
  `UserAchievement`, `Message`.
- **Made values atomic:** `name` → `first_name` + `last_name` (Django's `auth_user`);
  "2 hours ago" → a real timestamp (`created_at`, `started_at`, `taken_at`).
- **Every table got a primary key** (`id`, a BigAutoField).

1NF example: study time stops being "Mon 3.2h" inside the user row and becomes rows:

| StudySession.id | user_id | activity_type | started_at | duration_minutes |
|---|---|---|---|---|
| 1 | 1 | flashcards | 2026-10-12 19:00 | 120 |
| 2 | 1 | ai_chat | 2026-10-12 21:30 | 72 |

---

## 2. Second Normal Form (2NF): no partial dependencies

**Rule:** in 1NF, and every non-key column depends on the **whole** primary key, not just part of it.
This only matters for tables with a **composite key**.

In 1NF the earned badges table looked like this, with key `(user_id, achievement)`:

| user_id | achievement | icon | description | earned_at |
|---|---|---|---|---|
| 1 | First Subject | 🏆 | Created your first subject | 2026-01-20 |
| 2 | First Subject | 🏆 | Created your first subject | 2026-02-03 |

`icon` and `description` depend only on the **achievement**, not on the user,
so they're a partial dependency, copied for every user who earns the badge.

**Fix:** split into a catalog and a link table.

| Table | Key | Columns |
|---|---|---|
| `Achievement` (catalog) | `id` (+ unique `code`) | `icon`, `title`, `description` |
| `UserAchievement` (link) | `id` (+ unique `(user, achievement)`) | `earned_at` |

`earned_at` depends on *both* the user and the badge, so it stays in the link table.
All other tables have a single-column key, so they are automatically in 2NF.

---

## 3. Third Normal Form (3NF): no transitive dependencies

**Rule:** in 2NF, and non-key columns depend **only** on the key, not on another non-key column.

| Transitive dependency found | Fix in the schema |
|---|---|
| `Module.user_id` / `StudyMaterial.user_id`: the owner is already known through `subject → user` | Removed. Only `Subject` stores `user`; modules, materials and items reach the owner through their parent |
| `StudyMaterial.subject_id` / `MaterialItem.user_id` / `subject_id` | Removed. Reached through `module → subject → user` |
| `QuizAttempt.user_id` | Removed. Reached through `subject → user` |
| `QuizAttempt.score_percent` depends on `correct_count` and `total_count` | Not stored; computed by the `score_percent` property |
| User profile counts (`achievements`, `streak`) depend on other tables' rows | Not stored; computed with queries |

### Derived data: computed, never stored

These numbers on the pages are **query results**, so they can never disagree with the real data:

| Shown on page | Computed from |
|---|---|
| Total Subjects | `COUNT(Subject)` for the user |
| Study Materials | `COUNT(StudyMaterial)` through the user's subjects |
| Study Time Today / per day | `SUM(StudySession.duration_minutes)` grouped by date |
| Study Streak | Consecutive days that have at least one `StudySession` |
| Activity mix (Flashcards 40%, …) | `SUM(duration_minutes)` grouped by `activity_type` ÷ total |
| Average Score / subject scores | `AVG(correct_count / total_count)` from `QuizAttempt` |
| Achievements count | `COUNT(UserAchievement)` |
| Recent Activity feed | Latest rows from `StudySession`, `Module`, `StudyMaterial`, `MaterialItem`, `QuizAttempt` |

> If any of these gets slow later, add a cache. The tables stay as the source of truth.

---

## 4. Final 3NF schema

| Table | Primary key | Foreign keys | Other columns | Rules enforced by the database |
|---|---|---|---|---|
| `auth_user` (Django) | `id` | | username, email, password, first_name, last_name, date_joined | unique username |
| `accounts_userprofile` | `id` | `user` (1:1) | avatar_url, updated_at | one per user |
| `accounts_userpreference` | `id` | `user` (1:1) | push_notifications, email_updates, study_reminders, pomodoro_minutes, updated_at | one per user; pomodoro_minutes between 1 and 180 |
| `study_subject` | `id` | `user` | link_id, name, icon, color, created_at | unique `(user, link_id)`; unique `(user, name)` when name isn't blank |
| `study_module` | `id` | `subject` | name, created_at | |
| `study_studymaterial` | `id` | `module` | title, file_url, created_at | |
| `study_materialitem` | `id` | `module` | item_type, prompt, answer, position, created_at | type ∈ flashcard / qa |
| `progress_studysession` | `id` | `user`, `subject` (nullable) | activity_type, started_at, duration_minutes | duration ≥ 1; index `(user, started_at)` |
| `progress_quizattempt` | `id` | `subject`, `module` (nullable) | correct_count, total_count, taken_at | total ≥ 1; correct ≤ total |
| `progress_achievement` | `id` | | code, icon, title, description | unique code; 8 badges seeded |
| `progress_userachievement` | `id` | `user`, `achievement` | earned_at | unique `(user, achievement)` |
| `chat_conversation` | `id` | `user` | title, created_at, updated_at | |
| `chat_message` | `id` | `conversation` | role, content, created_at | role ∈ user / assistant; index `(conversation, created_at)` |

### Deletion rules
- Deleting a **user** deletes everything they own (`CASCADE`).
- Deleting a **subject** deletes its modules, materials, items, and quiz attempts, but **keeps** study sessions (their `subject` becomes empty, `SET NULL`), so study-hour history and the streak survive.
- Deleting a **module** deletes its materials and items, and keeps quiz attempts (`module` becomes empty).

---

## 5. Known trade-off (documented on purpose)

`StudySession` stores **both** `user` and an optional `subject`.
When a subject is set, `user` could in theory be found through `subject → user`.
We keep `user` because:
1. `subject` is optional (an AI chat session has no subject), so `user` can't always come from it.
2. The subject may be deleted later (`SET NULL`), and the session must still belong to someone.

**Rule for the API layer:** when saving a session with a subject, the subject must belong to the same user. This will be checked in the serializers when endpoints are built.

## Login tables (added Session 11)
`token_blacklist_outstandingtoken` and `token_blacklist_blacklistedtoken` come from the `djangorestframework-simplejwt` package, not from ANSE's own models. They track refresh tokens so logging out can cancel them. Row-level security is turned on by `accounts/migrations/0003`.

No ANSE table changed: email + password accounts use `auth_user` (`is_active` = email verified, `username` = email). Google accounts use `username` = `google_<Google ID>`.

*Created by Fairy 🧚*
