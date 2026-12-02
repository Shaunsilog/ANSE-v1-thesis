# 🧠 ANSE Database Mindmap

> Database: **Supabase PostgreSQL** (the only database — no SQLite).
> Every table below is created by Django migrations in `backend/`.
> GitHub, VS Code (with a Mermaid extension), and mermaid.live render this diagram.

```mermaid
mindmap
  root((ANSE DB<br/>Supabase PostgreSQL))
    accounts
      auth_user
        Django built-in
        username, email, password hash
        first_name, last_name, date_joined
      UserProfile
        1 per user
        avatar_url
      UserPreference
        1 per user
        push_notifications
        email_updates
        study_reminders
        pomodoro_minutes (1-180)
    study
      Subject
        belongs to a user
        link_id unique per user
        name unique per user (can be blank)
        icon, color
      Module
        belongs to a subject
        name
      StudyMaterial
        belongs to a module
        an uploaded file
        title, file_url
      MaterialItem
        belongs to a module
        flashcard / qa
        prompt → answer
        position
    progress
      StudySession
        user, optional subject
        flashcards / ppt_review / qa_practice / ai_chat / study_timer
        started_at, duration_minutes
      QuizAttempt
        subject, optional module
        correct_count / total_count
        score % computed
      Achievement
        badge catalog
        code, icon, title, description
        8 seeded badges
      UserAchievement
        user ↔ achievement
        earned once per user
    chat
      Conversation
        belongs to a user
        title
      Message
        belongs to a conversation
        role: user / assistant
        content
    Computed, never stored
      Dashboard totals
      Study hours per day
      Activity mix %
      Average & subject scores
      Study streak
      Recent activity feed
```

## Relationships (ERD)

```mermaid
erDiagram
    auth_user ||--|| UserProfile : has
    auth_user ||--|| UserPreference : has
    auth_user ||--o{ Subject : owns
    Subject ||--o{ Module : contains
    Module ||--o{ StudyMaterial : contains
    Module ||--o{ MaterialItem : contains
    auth_user ||--o{ StudySession : logs
    Subject |o--o{ StudySession : "about (optional)"
    Subject ||--o{ QuizAttempt : "tested in"
    Module |o--o{ QuizAttempt : "source (optional)"
    auth_user ||--o{ UserAchievement : earns
    Achievement ||--o{ UserAchievement : "awarded as"
    auth_user ||--o{ Conversation : starts
    Conversation ||--o{ Message : contains
```

## Which page uses which table

| Frontend page | Tables it will read / write |
|---|---|
| `login.jsx` | `auth_user` |
| `dashboard.jsx` | `Subject`, `Module`, `StudyMaterial`, `StudySession` |
| `subjectPage.jsx` | `Subject`, `Module`, `StudyMaterial`, `MaterialItem`, `StudySession`, `UserPreference` (timer length) |
| `progress.jsx` | `StudySession`, `QuizAttempt`, `Subject` |
| `account.jsx` | `auth_user`, `UserProfile`, `UserAchievement` + `Achievement`, recent activity (from `StudySession`, `Module`, `StudyMaterial`, `MaterialItem`, `QuizAttempt`) |
| `setting.jsx` | `UserPreference`, `auth_user` (password change) |
| `anseChat.jsx` | `Conversation`, `Message` |

## Login tables (added Session 11)
`token_blacklist_outstandingtoken` and `token_blacklist_blacklistedtoken` come from the `djangorestframework-simplejwt` package, not from ANSE's own models. They track refresh tokens so logging out can cancel them. Row-level security is turned on by `accounts/migrations/0003`.

No ANSE table changed: email + password accounts use `auth_user` (`is_active` = email verified, `username` = email). Google accounts use `username` = `google_<Google ID>`.

*Created by Fairy 🧚*
