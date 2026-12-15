# API Documentation — CareerForge AI

Base URL: `http://localhost:8000/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`

All protected endpoints require header: `Authorization: Bearer <access_token>`.

## Authentication & User
- `POST /auth/register` — Register user, initialize default `UserSettings`, return JWT.
- `POST /auth/login` — Authenticate credentials, return JWT.
- `POST /auth/logout` — Acknowledge logout.
- `GET /auth/me` — Get current user profile.
- `PUT /auth/me` — Update current user profile.
- `GET /auth/settings` — Get persistent user settings.
- `PUT /auth/settings` — Update theme, notifications, default weights, and LLM preference.

## Resumes
- `POST /resumes/upload` — Multipart PDF upload (`file`), PyMuPDF extraction, skill extraction.
- `GET /resumes` — List user's resumes.
- `GET /resumes/{resume_id}` — Get detailed parsed resume.
- `DELETE /resumes/{resume_id}` — Delete resume & stored PDF file.

## Job Descriptions
- `POST /job-descriptions` — Create & parse JD from JSON (`title`, `company`, `raw_text`).
- `POST /job-descriptions/upload` — Upload `.pdf` or `.txt` JD file.
- `GET /job-descriptions` — List user's JDs.
- `GET /job-descriptions/{jd_id}` — Get JD details & extracted skills.
- `PUT /job-descriptions/{jd_id}` — Update & re-parse JD.
- `DELETE /job-descriptions/{jd_id}` — Delete JD.

## Analyses & Matching
- `POST /analyses` — Run full matching, skill gap, resume suggestions, and interview generation pipeline.
- `GET /analyses?search=` — List user's analyses with optional search query.
- `GET /analyses/compare?ids=1,2` — Side-by-side comparison of analyses.
- `GET /analyses/{analysis_id}` — Get full analysis breakdown, skill matches, suggestions, and questions.
- `DELETE /analyses/{analysis_id}` — Delete analysis record.
- `POST /analyses/{analysis_id}/suggestions/regenerate` — Regenerate tailored resume suggestions.
- `POST /analyses/improve-bullet` — Optimize a single custom bullet point.

## Interview Preparation & Practice
- `POST /interview/generate` — Generate/refresh interview question set (`all`, `technical`, `behavioral`).
- `POST /interview/questions/{question_id}/regenerate` — Regenerate a single question.
- `POST /interview/questions/{question_id}/bookmark` — Toggle bookmark on a question.
- `GET /interview/bookmarks` — List bookmarked questions.
- `POST /interview/practice` — Submit practice answer and receive structured AI feedback.
- `GET /interview/practice/history` — List recent practice attempts and feedback scores.

## Exports
- `GET /exports/{analysis_id}/suggestions/docx` — Download tailored resume improvements as DOCX.
- `GET /exports/{analysis_id}/suggestions/pdf` — Download tailored resume improvements as PDF.
- `GET /exports/{analysis_id}/skill-gap/pdf` — Download skill gap analysis report as PDF.
- `GET /exports/{analysis_id}/interview/pdf` — Download personalized interview question bank as PDF.

## Dashboard
- `GET /dashboard/stats` — Real database analytics, recent analyses, activity feed, and score trends.
