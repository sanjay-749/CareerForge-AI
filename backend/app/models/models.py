"""SQLAlchemy ORM models for CareerForge AI."""

from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    headline: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    target_role: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    experience_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default="Mid-Level")
    location: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    settings: Mapped[Optional["UserSettings"]] = relationship(
        "UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    resumes: Mapped[List["Resume"]] = relationship(
        "Resume", back_populates="user", cascade="all, delete-orphan"
    )
    job_descriptions: Mapped[List["JobDescription"]] = relationship(
        "JobDescription", back_populates="user", cascade="all, delete-orphan"
    )
    analyses: Mapped[List["Analysis"]] = relationship(
        "Analysis", back_populates="user", cascade="all, delete-orphan"
    )
    practice_sessions: Mapped[List["InterviewPracticeSession"]] = relationship(
        "InterviewPracticeSession", back_populates="user", cascade="all, delete-orphan"
    )
    bookmarks: Mapped[List["BookmarkedQuestion"]] = relationship(
        "BookmarkedQuestion", back_populates="user", cascade="all, delete-orphan"
    )


class UserSettings(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    theme: Mapped[str] = mapped_column(String(20), default="system", nullable=False)
    email_notifications: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    weight_technical_skills: Mapped[float] = mapped_column(Float, default=0.40, nullable=False)
    weight_experience: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    weight_education: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    weight_responsibilities: Mapped[float] = mapped_column(Float, default=0.15, nullable=False)
    weight_keywords: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    preferred_llm_provider: Mapped[str] = mapped_column(String(30), default="auto", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="settings")


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    cleaned_text: Mapped[str] = mapped_column(Text, nullable=False)
    structured_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="resumes")
    extracted_skills: Mapped[List["ExtractedSkill"]] = relationship(
        "ExtractedSkill", back_populates="resume", cascade="all, delete-orphan"
    )
    analyses: Mapped[List["Analysis"]] = relationship(
        "Analysis", back_populates="resume", cascade="all, delete-orphan"
    )


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    company: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(20), default="text", nullable=False)
    structured_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="job_descriptions")
    extracted_skills: Mapped[List["ExtractedSkill"]] = relationship(
        "ExtractedSkill", back_populates="job_description", cascade="all, delete-orphan"
    )
    analyses: Mapped[List["Analysis"]] = relationship(
        "Analysis", back_populates="job_description", cascade="all, delete-orphan"
    )


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_description_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_descriptions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    technical_skills_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False)
    education_score: Mapped[float] = mapped_column(Float, nullable=False)
    responsibilities_score: Mapped[float] = mapped_column(Float, nullable=False)
    keywords_score: Mapped[float] = mapped_column(Float, nullable=False)
    weights_used: Mapped[dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ai_summary: Mapped[str] = mapped_column(Text, nullable=False)
    roadmap: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    matching_engine_version: Mapped[str] = mapped_column(String(50), default="semantic-v1", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="analyses")
    resume: Mapped["Resume"] = relationship("Resume", back_populates="analyses")
    job_description: Mapped["JobDescription"] = relationship("JobDescription", back_populates="analyses")
    skill_matches: Mapped[List["SkillMatch"]] = relationship(
        "SkillMatch", back_populates="analysis", cascade="all, delete-orphan"
    )
    resume_suggestions: Mapped[List["ResumeSuggestion"]] = relationship(
        "ResumeSuggestion", back_populates="analysis", cascade="all, delete-orphan"
    )
    interview_questions: Mapped[List["InterviewQuestion"]] = relationship(
        "InterviewQuestion", back_populates="analysis", cascade="all, delete-orphan"
    )
    practice_sessions: Mapped[List["InterviewPracticeSession"]] = relationship(
        "InterviewPracticeSession", back_populates="analysis", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_analyses_user_created", "user_id", "created_at"),)


class ExtractedSkill(Base):
    __tablename__ = "extracted_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resume_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=True
    )
    job_description_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("job_descriptions.id", ondelete="CASCADE"), index=True, nullable=True
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)  # technical | soft | tool | qualification
    importance: Mapped[str] = mapped_column(String(30), default="required", nullable=False)  # required | preferred | mentioned
    evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    resume: Mapped[Optional["Resume"]] = relationship("Resume", back_populates="extracted_skills")
    job_description: Mapped[Optional["JobDescription"]] = relationship(
        "JobDescription", back_populates="extracted_skills"
    )


class SkillMatch(Base):
    __tablename__ = "skill_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analyses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    importance: Mapped[str] = mapped_column(String(30), default="required", nullable=False)
    match_status: Mapped[str] = mapped_column(String(30), nullable=False)  # matched | partial | missing
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    resume_evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    job_requirement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    suggested_improvement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)  # high | medium | low

    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="skill_matches")


class ResumeSuggestion(Base):
    __tablename__ = "resume_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analyses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    section: Mapped[str] = mapped_column(String(60), nullable=False)  # summary | experience | project | skills | draft
    original_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    improved_text: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    keywords_added: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="resume_suggestions")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analyses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_type: Mapped[str] = mapped_column(String(30), nullable=False)  # technical | behavioral
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False)  # Easy | Medium | Hard
    question: Mapped[str] = mapped_column(Text, nullable=False)
    why_asked: Mapped[str] = mapped_column(Text, nullable=False)
    sample_answer: Mapped[str] = mapped_column(Text, nullable=False)
    key_points: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    common_mistakes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    follow_up_questions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="interview_questions")
    practice_sessions: Mapped[List["InterviewPracticeSession"]] = relationship(
        "InterviewPracticeSession", back_populates="question", cascade="all, delete-orphan"
    )
    bookmarks: Mapped[List["BookmarkedQuestion"]] = relationship(
        "BookmarkedQuestion", back_populates="question", cascade="all, delete-orphan"
    )


class InterviewPracticeSession(Base):
    __tablename__ = "interview_practice_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    analysis_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analyses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("interview_questions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_answer: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="practice_sessions")
    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="practice_sessions")
    question: Mapped["InterviewQuestion"] = relationship("InterviewQuestion", back_populates="practice_sessions")
    feedback: Mapped[Optional["InterviewFeedback"]] = relationship(
        "InterviewFeedback", back_populates="practice_session", uselist=False, cascade="all, delete-orphan"
    )


class InterviewFeedback(Base):
    __tablename__ = "interview_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    practice_session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("interview_practice_sessions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    clarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    depth_score: Mapped[float] = mapped_column(Float, nullable=False)
    strengths: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    improvements: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    suggested_revision: Mapped[str] = mapped_column(Text, nullable=False)
    disclaimer: Mapped[str] = mapped_column(
        String(300),
        default="AI-generated guidance for interview preparation only, not an official employer assessment.",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    practice_session: Mapped["InterviewPracticeSession"] = relationship(
        "InterviewPracticeSession", back_populates="feedback"
    )


class BookmarkedQuestion(Base):
    __tablename__ = "bookmarked_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("interview_questions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="bookmarks")
    question: Mapped["InterviewQuestion"] = relationship("InterviewQuestion", back_populates="bookmarks")

    __table_args__ = (UniqueConstraint("user_id", "question_id", name="uq_user_question_bookmark"),)
