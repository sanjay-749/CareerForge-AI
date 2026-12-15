# CareerForge AI — Intelligent Resume Analyzer & Interview Preparation Platform

CareerForge AI is a full-stack, AI-powered career intelligence platform built with **Next.js (App Router, TypeScript, Tailwind CSS)** and **FastAPI (Python, SQLAlchemy, Alembic, PyMuPDF, Sentence Transformers)**. It enables job seekers and graduating students to evaluate resume-to-job compatibility transparently, diagnose skill gaps with verbatim evidence, generate truthful ATS-friendly resume improvements, practice personalized interview questions, and export branded DOCX/PDF reports.

---

## 1. Problem Statement
Applicants frequently face automated ATS rejections without understanding *why* their resume fell short or *which* skills mattered most. Generic keyword counters miss semantic equivalence (e.g., `K8s` vs `Kubernetes`, `PostgreSQL` vs `MySQL`), while naive LLM wrappers often hallucinate arbitrary match scores or invent fake resume achievements.

## 2. Objectives
- Extract structured resume sections and skills accurately from PDF files using PyMuPDF.
- Perform semantic embedding-based matching between resumes and job descriptions.
- Calculate an **explainable weighted compatibility score** from real matching results.
- Deliver evidence-backed skill gap analysis and a priority learning roadmap.
- Improve resume phrasing strictly from verified user history (**zero fabrication**).
- Generate personalized Technical and Behavioral (STAR) interview questions with interactive Practice Mode feedback.
- Export professional DOCX and PDF reports.

## 3. Core Features
- **Authentication & Isolation**: JWT auth, bcrypt password hashing, duplicate email checks, persistent user settings, strict per-user data isolation.
- **Resume Upload & Extraction**: Drag-and-drop PDF upload, size/magic-header validation, PyMuPDF extraction, personal info, skills, experience, projects, education, and certifications parsing.
- **Job Description Manager**: Paste text or upload `.pdf`/`.txt` job descriptions, edit/re-parse, extract required vs. preferred skills and responsibilities.
- **Explainable Semantic Matching Engine**: Configurable weights (Technical Skills 40%, Experience 25%, Education 10%, Responsibilities 15%, Keywords 10%).
- **Skill Gap Diagnostics**: Matched, Partially Matched, and Missing skills with similarity scores, resume evidence, JD requirements, Recharts visualizations, and 3-tier roadmap.
- **AI Resume Improvement Engine**: Section-by-section upgrades, standalone bullet optimizer, verified complete draft, and copy-to-clipboard actions.
- **AI Interview Preparation & Practice Mode**: Technical & STAR behavioral questions, difficulty filters, bookmarking, question regeneration, and interactive answer scoring.
- **Real-Time Dashboard & History**: Database-backed KPIs, score trends, side-by-side analysis comparison, and cascading deletes.
- **Branded Exports**: Downloadable DOCX & PDF resume improvements, Skill Gap PDF reports, and Interview Question Bank PDFs.

## 4. Technology Stack
- **Frontend**: Next.js 15 (App Router), TypeScript, Tailwind CSS, Lucide Icons, Framer Motion, Recharts, Sonner
- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, SlowAPI
- **AI / NLP**: Sentence Transformers (`all-MiniLM-L6-v2` + TF-IDF semantic fallback), Google Gemini API, OpenAI-compatible API, curated canonical skill extractor
- **Document Processing & Exports**: PyMuPDF (`fitz`), `python-docx`, ReportLab
- **Database**: PostgreSQL 17 (production / Docker) & SQLite (local development fallback)

## 5. System Architecture

```mermaid
flowchart TB
    subgraph Client ["Frontend (Next.js App Router)"]
        UI[Pages & Components]
        Charts[Recharts & Motion UI]
    end
    subgraph Server ["Backend (FastAPI)"]
        Auth[JWT Auth & Rate Limiter]
        Parser[PyMuPDF Resume & JD Parsers]
        Matcher[Semantic Embedding & Weighted Scoring]
        Coach[Resume Improver & Interview Engine]
        Exporter[DOCX & PDF Generators]
    end
    subgraph Storage ["Persistence"]
        DB[(PostgreSQL / SQLite)]
        Files[(Isolated PDF Uploads)]
    end

    UI -->|REST + Bearer JWT| Auth
    Auth --> Parser
    Auth --> Matcher
    Auth --> Coach
    Auth --> Exporter
    Parser --> DB
    Parser --> Files
    Matcher --> DB
    Coach --> DB
```

## 6. Resume Analysis & AI Matching Methodology

```mermaid
flowchart LR
    A[PDF Resume] -->|PyMuPDF| B[Clean Text & Sections]
    C[Job Description] --> D[Requirements & Responsibilities]
    B --> E[Canonical Skill Extractor]
    D --> E
    E --> F[Sentence Transformer / Semantic Embeddings]
    F --> G[Weighted Score Calculation]
    G --> H[Skill Gap Roadmap]
    G --> I[Truthful Resume Improver]
    G --> J[Interview Question Generator]
```

### Weighted Score Formula
$$\text{Overall Score} = 0.40 S_{\text{tech}} + 0.25 S_{\text{exp}} + 0.10 S_{\text{edu}} + 0.15 S_{\text{resp}} + 0.10 S_{\text{kw}}$$
Weights are user-configurable in **Settings** and **Resume Analyzer** and normalized automatically to sum to `1.0`. The score represents an estimated compatibility measure, **not** a hiring probability.

## 7. Documentation Index
- [Architecture Overview](docs/ARCHITECTURE.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)

## 8. Setup & Execution

### Backend Setup
```powershell
cd careerforge-ai/backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Optional: Add GEMINI_API_KEY or OPENAI_API_KEY in .env (works out-of-the-box without keys too!)
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```powershell
cd careerforge-ai/frontend
npm install
npm run dev
```

### Docker Compose (PostgreSQL + Backend + Frontend)
```bash
cd careerforge-ai
docker compose up --build
```

## 9. Testing
```powershell
cd careerforge-ai/backend
.\.venv\Scripts\pytest.exe -v
```
Frontend production build verification:
```powershell
cd careerforge-ai/frontend
npm run build
```

## 10. Engineering Decisions & Known Limitations
- **Offline/API-Key Resilience**: If `GEMINI_API_KEY` and `OPENAI_API_KEY` are empty, or if HuggingFace model downloads are unavailable offline, CareerForge AI automatically uses its deterministic NLP enhancement engine and blended word/character-ngram TF-IDF cosine similarity fallback so every workflow remains functional.
- **Scanned Image PDFs**: PyMuPDF extracts embedded text; image-only scanned PDFs without an OCR text layer are rejected with a clear message.
- **Compatibility Disclaimer**: Match scores and interview practice evaluations are educational guidance tools, not official employer hiring predictions.
