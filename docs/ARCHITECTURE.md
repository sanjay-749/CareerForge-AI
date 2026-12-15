# System Architecture — CareerForge AI

## High-Level Architecture

CareerForge AI follows a clean, decoupled three-tier SaaS architecture:

```mermaid
flowchart LR
    U[Browser / Next.js 15 App Router] -->|HTTPS / REST + JWT| API[FastAPI Backend]
    API --> AUTH[JWT & Bcrypt Security Layer]
    API --> PDF[PyMuPDF Resume & JD Parser]
    API --> NLP[Skill Extractor & Semantic Matching Engine]
    API --> AI[LLM Client: Gemini / OpenAI / Deterministic Fallback]
    API --> EXP[ReportLab PDF & python-docx Exporter]
    NLP --> EMB[Sentence Transformers / TF-IDF Fallback]
    API --> ORM[SQLAlchemy 2.x + Alembic]
    ORM --> DB[(PostgreSQL / SQLite)]
    API --> FS[(Isolated User PDF Storage)]
```

## Resume Analysis & Matching Workflow

```mermaid
sequenceDiagram
    actor User
    participant FE as Next.js Frontend
    participant API as FastAPI Backend
    participant PDF as PyMuPDF Parser
    participant NLP as Matching & Gap Engine
    participant AI as Resume & Interview AI
    participant DB as SQLAlchemy DB

    User->>FE: Upload Resume PDF + Target JD
    FE->>API: POST /api/v1/resumes/upload
    API->>PDF: Validate %PDF- & Extract Text/Sections
    PDF-->>API: Structured Resume + Extracted Skills
    API->>DB: Persist Resume & Skills (user-isolated)
    User->>FE: Run Analysis (Optional Custom Weights)
    FE->>API: POST /api/v1/analyses
    API->>NLP: Compute Embeddings + Weighted Score + Skill Gaps
    API->>AI: Generate Truthful Resume Suggestions & Interview Questions
    API->>DB: Persist Analysis, SkillMatches, Suggestions, Questions
    API-->>FE: Return Full AnalysisDetail JSON
```

## Core Engineering Principles

1. **Explainable Weighted Scoring**: Match scores are computed mathematically from actual skill matches, experience years/bullet similarity, education alignment, responsibility similarity, and tool/keyword coverage—never hallucinated by an LLM.
2. **Zero-Fabrication Resume Guardrail**: Suggestions and drafts use only verified user history and insert explicit placeholders where metrics are missing.
3. **Graceful AI Resilience**: Works with Google Gemini API, OpenAI-compatible APIs, or completely offline via deterministic NLP + TF-IDF semantic matching.
4. **Strict User Isolation**: Every resource query filters by `user_id == current_user.id` and cascading deletes clean up dependent records.
