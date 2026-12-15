# Database Schema — CareerForge AI

CareerForge AI uses SQLAlchemy 2.x ORM with Alembic migrations, targeting PostgreSQL in production and SQLite as a local development fallback.

## Entity Relationship Diagram

```mermaid
erDiagram
    users ||--|| user_settings : has
    users ||--o{ resumes : owns
    users ||--o{ job_descriptions : owns
    users ||--o{ analyses : owns
    users ||--o{ interview_practice_sessions : owns
    users ||--o{ bookmarked_questions : owns

    resumes ||--o{ extracted_skills : contains
    resumes ||--o{ analyses : analyzed_in

    job_descriptions ||--o{ extracted_skills : contains
    job_descriptions ||--o{ analyses : targeted_in

    analyses ||--o{ skill_matches : produces
    analyses ||--o{ resume_suggestions : produces
    analyses ||--o{ interview_questions : generates
    analyses ||--o{ interview_practice_sessions : tracks

    interview_questions ||--o{ interview_practice_sessions : answered_in
    interview_questions ||--o{ bookmarked_questions : bookmarked_in
    interview_practice_sessions ||--|| interview_feedback : receives
```

## Tables (12 Total)
1. `users` — Account identity, hashed bcrypt password, profile metadata.
2. `user_settings` — Theme, notifications, configurable default weights, LLM provider preference.
3. `resumes` — Original & stored sanitized filenames, page count, raw/cleaned text, structured JSON.
4. `job_descriptions` — Title, company, raw text, source type (`text`/`pdf`/`txt`), structured JSON.
5. `analyses` — Overall & 5 component scores, normalized weights used, explainable breakdown JSON, summary, roadmap JSON.
6. `extracted_skills` — Normalized skill entries linked to a resume or job description with category, importance, and text evidence.
7. `skill_matches` — Per-skill comparison (`matched`, `partial`, `missing`), cosine similarity, resume evidence, JD requirement, priority.
8. `resume_suggestions` — Section-level and complete-draft improvements with rationale and matched keywords.
9. `interview_questions` — Technical & behavioral questions with difficulty, why-asked, STAR/technical sample answers, key points, common mistakes, follow-ups.
10. `interview_practice_sessions` — User's submitted practice response linked to analysis and question.
11. `interview_feedback` — Quality, relevance, clarity, depth scores, strengths, improvements, guided revision, disclaimer.
12. `bookmarked_questions` — Unique `(user_id, question_id)` bookmarks with optional notes.
