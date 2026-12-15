"""Pydantic v2 request and response schemas for CareerForge AI."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Auth & User
# ---------------------------------------------------------------------------
class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    target_role: Optional[str] = Field(default=None, max_length=150)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    headline: Optional[str] = None
    target_role: Optional[str] = None
    experience_level: Optional[str] = None
    location: Optional[str] = None
    bio: Optional[str] = None
    is_active: bool
    created_at: datetime


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    headline: Optional[str] = Field(default=None, max_length=200)
    target_role: Optional[str] = Field(default=None, max_length=150)
    experience_level: Optional[str] = Field(default=None, max_length=50)
    location: Optional[str] = Field(default=None, max_length=120)
    bio: Optional[str] = Field(default=None, max_length=2000)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class UserSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    theme: str
    email_notifications: bool
    weight_technical_skills: float
    weight_experience: float
    weight_education: float
    weight_responsibilities: float
    weight_keywords: float
    preferred_llm_provider: str


class UserSettingsUpdate(BaseModel):
    theme: Optional[str] = Field(default=None, pattern="^(light|dark|system)$")
    email_notifications: Optional[bool] = None
    weight_technical_skills: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    weight_experience: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    weight_education: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    weight_responsibilities: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    weight_keywords: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    preferred_llm_provider: Optional[str] = Field(default=None, pattern="^(auto|gemini|openai|heuristic)$")


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------
class ExtractedSkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill_name: str
    normalized_name: str
    category: str
    importance: str
    evidence: Optional[str] = None


class ResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    file_size_bytes: int
    page_count: int
    cleaned_text: str
    structured_data: Dict[str, Any]
    extracted_skills: List[ExtractedSkillRead] = []
    created_at: datetime


class ResumeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    file_size_bytes: int
    page_count: int
    structured_data: Dict[str, Any]
    created_at: datetime


# ---------------------------------------------------------------------------
# Job Description
# ---------------------------------------------------------------------------
class JobDescriptionCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    company: Optional[str] = Field(default=None, max_length=150)
    raw_text: str = Field(..., min_length=50, max_length=40000)

    @field_validator("raw_text")
    @classmethod
    def validate_meaningful_jd(cls, v: str) -> str:
        words = [w for w in v.strip().split() if len(w) > 1]
        if len(words) < 12:
            raise ValueError(
                "Job description must contain at least 12 meaningful words to perform accurate analysis."
            )
        return v.strip()


class JobDescriptionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    company: Optional[str] = Field(default=None, max_length=150)
    raw_text: Optional[str] = Field(default=None, min_length=50, max_length=40000)


class JobDescriptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: Optional[str] = None
    raw_text: str
    source_type: str
    structured_data: Dict[str, Any]
    extracted_skills: List[ExtractedSkillRead] = []
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Analysis & Skill Gap
# ---------------------------------------------------------------------------
class WeightConfig(BaseModel):
    technical_skills: float = Field(default=0.40, ge=0.0, le=1.0)
    experience: float = Field(default=0.25, ge=0.0, le=1.0)
    education: float = Field(default=0.10, ge=0.0, le=1.0)
    responsibilities: float = Field(default=0.15, ge=0.0, le=1.0)
    keywords: float = Field(default=0.10, ge=0.0, le=1.0)


class AnalysisCreateRequest(BaseModel):
    resume_id: int
    job_description_id: int
    weights: Optional[WeightConfig] = None
    generate_suggestions: bool = True
    generate_interview_questions: bool = True


class SkillMatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill_name: str
    category: str
    importance: str
    match_status: str
    similarity_score: float
    resume_evidence: Optional[str] = None
    job_requirement: Optional[str] = None
    suggested_improvement: Optional[str] = None
    priority: str


class ResumeSuggestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    section: str
    original_text: Optional[str] = None
    improved_text: str
    rationale: str
    keywords_added: List[str] = []
    created_at: datetime


class InterviewQuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: int
    question_type: str
    category: str
    difficulty: str
    question: str
    why_asked: str
    sample_answer: str
    key_points: List[str] = []
    common_mistakes: List[str] = []
    follow_up_questions: List[str] = []
    is_bookmarked: bool = False
    created_at: datetime


class AnalysisSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    job_description_id: int
    resume_filename: str = ""
    job_title: str = ""
    company: Optional[str] = None
    overall_score: float
    technical_skills_score: float
    experience_score: float
    education_score: float
    responsibilities_score: float
    keywords_score: float
    matched_count: int = 0
    partial_count: int = 0
    missing_count: int = 0
    created_at: datetime


class AnalysisDetailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    job_description_id: int
    resume_filename: str = ""
    job_title: str = ""
    company: Optional[str] = None
    overall_score: float
    technical_skills_score: float
    experience_score: float
    education_score: float
    responsibilities_score: float
    keywords_score: float
    weights_used: Dict[str, float]
    score_breakdown: Dict[str, Any]
    ai_summary: str
    roadmap: Dict[str, Any]
    matching_engine_version: str
    skill_matches: List[SkillMatchRead] = []
    resume_suggestions: List[ResumeSuggestionRead] = []
    interview_questions: List[InterviewQuestionRead] = []
    created_at: datetime


# ---------------------------------------------------------------------------
# Resume Improvement
# ---------------------------------------------------------------------------
class ImproveBulletRequest(BaseModel):
    bullet_text: str = Field(..., min_length=10, max_length=2000)
    target_role: Optional[str] = None


class RegenerateSuggestionsRequest(BaseModel):
    focus_section: Optional[str] = None


# ---------------------------------------------------------------------------
# Interview Preparation & Practice
# ---------------------------------------------------------------------------
class InterviewGenerateRequest(BaseModel):
    analysis_id: int
    question_type: str = Field(default="all", pattern="^(all|technical|behavioral)$")
    count: int = Field(default=10, ge=2, le=20)


class RegenerateQuestionRequest(BaseModel):
    question_id: int


class PracticeSubmitRequest(BaseModel):
    analysis_id: int
    question_id: int
    user_answer: str = Field(..., min_length=15, max_length=8000)


class InterviewFeedbackRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quality_score: float
    relevance_score: float
    clarity_score: float
    depth_score: float
    strengths: List[str]
    improvements: List[str]
    suggested_revision: str
    disclaimer: str
    created_at: datetime


class PracticeSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: int
    question_id: int
    question_text: str = ""
    user_answer: str
    feedback: Optional[InterviewFeedbackRead] = None
    created_at: datetime


class BookmarkToggleRequest(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=1000)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
class ActivityItem(BaseModel):
    id: str
    type: str
    title: str
    subtitle: str
    timestamp: datetime
    link: Optional[str] = None


class DashboardStatsRead(BaseModel):
    total_analyses: int
    average_match_score: float
    best_match_score: float
    total_resumes: int
    total_job_descriptions: int
    skills_identified: int
    improvement_suggestions_count: int
    interview_questions_count: int
    practice_sessions_count: int
    average_practice_score: float
    recent_analyses: List[AnalysisSummary]
    recent_activity: List[ActivityItem]
    score_trend: List[Dict[str, Any]]
