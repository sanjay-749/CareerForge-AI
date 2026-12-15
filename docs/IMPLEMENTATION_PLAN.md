# Implementation Plan — CareerForge AI

## Phase 1: Foundation & Database Architecture
- Initialize `careerforge-ai/` monorepo with `backend/` (FastAPI + SQLAlchemy 2.x + Alembic) and `frontend/` (Next.js App Router + TypeScript + Tailwind CSS).
- Implement 12 relational ORM tables (`users`, `user_settings`, `resumes`, `job_descriptions`, `analyses`, `extracted_skills`, `skill_matches`, `resume_suggestions`, `interview_questions`, `interview_practice_sessions`, `interview_feedback`, `bookmarked_questions`) with user ownership and cascading deletes.
- Implement JWT authentication, bcrypt password hashing, rate limiting, and CORS.

## Phase 2: Resume, JD, & Semantic AI Matching Pipeline
- PyMuPDF PDF extraction (`%PDF-` validation, 10MB cap, sanitized filenames, private user storage).
- Job description parser supporting pasted text, PDF, and TXT uploads with content validation.
- Curated NLP skill extractor with canonical aliasing and verbatim context evidence capture.
- Sentence-Transformer (`all-MiniLM-L6-v2`) semantic embedding engine with TF-IDF + char n-gram fallback.
- Explainable weighted scoring engine (Technical Skills 40%, Experience 25%, Education 10%, Responsibilities 15%, Keywords 10%).

## Phase 3: Gap Diagnostics, Resume Optimization, Interview Prep & Exports
- Three-tier skill gap analyzer (matched / partial / missing) with priority roadmap.
- Zero-fabrication resume improvement engine (Gemini / OpenAI / deterministic NLP fallback).
- Personalized Technical & Behavioral (STAR) interview question generator + Interactive Practice Evaluator.
- Branded DOCX (`python-docx`) and PDF (`ReportLab`) export endpoints.

## Phase 4: Commercial SaaS Frontend & Verification
- Build all 13 responsive pages with dark/light theme toggle, Recharts visualizations, Framer Motion progress indicators, confirmation dialogs, and error boundaries.
- Generate Alembic initial migration, run comprehensive pytest integration suite, run Next.js production build, and verify live end-to-end API & UI execution.
