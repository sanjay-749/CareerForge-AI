"""Resume-to-Job matching analysis, comparison, and resume improvement endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Analysis,
    BookmarkedQuestion,
    InterviewQuestion,
    JobDescription,
    Resume,
    ResumeSuggestion,
    SkillMatch,
    User,
    UserSettings,
)
from app.schemas.schemas import (
    AnalysisCreateRequest,
    AnalysisDetailRead,
    AnalysisSummary,
    ImproveBulletRequest,
    InterviewQuestionRead,
    ResumeSuggestionRead,
    SkillMatchRead,
)
from app.services.interview_generator import generate_interview_questions
from app.services.matching_engine import SkillEvaluation, run_matching_pipeline
from app.services.resume_improver import generate_resume_suggestions, improve_single_bullet
from app.services.skill_extractor import ExtractedSkillItem
from app.services.skill_gap_analyzer import build_skill_gap_roadmap

router = APIRouter(prefix="/analyses", tags=["Analyses & Matching"])


def _to_skill_items(rows) -> List[ExtractedSkillItem]:
    return [
        ExtractedSkillItem(
            skill_name=r.skill_name,
            normalized_name=r.normalized_name,
            category=r.category,
            importance=r.importance,
            evidence=r.evidence or "",
        )
        for r in rows
    ]


def _serialize_analysis_detail(analysis: Analysis, db: Session, user_id: int) -> AnalysisDetailRead:
    q_ids = [q.id for q in analysis.interview_questions]
    bookmarked_ids = set()
    if q_ids:
        bookmarked_ids = {
            b.question_id
            for b in db.query(BookmarkedQuestion)
            .filter(BookmarkedQuestion.user_id == user_id, BookmarkedQuestion.question_id.in_(q_ids))
            .all()
        }

    questions_out = [
        InterviewQuestionRead(
            id=q.id,
            analysis_id=q.analysis_id,
            question_type=q.question_type,
            category=q.category,
            difficulty=q.difficulty,
            question=q.question,
            why_asked=q.why_asked,
            sample_answer=q.sample_answer,
            key_points=q.key_points or [],
            common_mistakes=q.common_mistakes or [],
            follow_up_questions=q.follow_up_questions or [],
            is_bookmarked=q.id in bookmarked_ids,
            created_at=q.created_at,
        )
        for q in analysis.interview_questions
    ]

    return AnalysisDetailRead(
        id=analysis.id,
        resume_id=analysis.resume_id,
        job_description_id=analysis.job_description_id,
        resume_filename=analysis.resume.original_filename if analysis.resume else "",
        job_title=analysis.job_description.title if analysis.job_description else "",
        company=analysis.job_description.company if analysis.job_description else None,
        overall_score=analysis.overall_score,
        technical_skills_score=analysis.technical_skills_score,
        experience_score=analysis.experience_score,
        education_score=analysis.education_score,
        responsibilities_score=analysis.responsibilities_score,
        keywords_score=analysis.keywords_score,
        weights_used=analysis.weights_used or {},
        score_breakdown=analysis.score_breakdown or {},
        ai_summary=analysis.ai_summary,
        roadmap=analysis.roadmap or {},
        matching_engine_version=analysis.matching_engine_version,
        skill_matches=[SkillMatchRead.model_validate(m) for m in analysis.skill_matches],
        resume_suggestions=[ResumeSuggestionRead.model_validate(s) for s in analysis.resume_suggestions],
        interview_questions=questions_out,
        created_at=analysis.created_at,
    )


@router.post("", response_model=AnalysisDetailRead, status_code=status.HTTP_201_CREATED)
def create_analysis(
    payload: AnalysisCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run the full AI matching, skill gap, resume suggestion, and interview generation pipeline."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    jd = (
        db.query(JobDescription)
        .filter(JobDescription.id == payload.job_description_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not jd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    user_settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    llm_provider = user_settings.preferred_llm_provider if user_settings else None

    if payload.weights is not None:
        raw_weights = payload.weights.model_dump()
    elif user_settings is not None:
        raw_weights = {
            "technical_skills": user_settings.weight_technical_skills,
            "experience": user_settings.weight_experience,
            "education": user_settings.weight_education,
            "responsibilities": user_settings.weight_responsibilities,
            "keywords": user_settings.weight_keywords,
        }
    else:
        raw_weights = None

    resume_skills = _to_skill_items(resume.extracted_skills)
    jd_skills = _to_skill_items(jd.extracted_skills)

    match_result = run_matching_pipeline(
        resume_text=resume.cleaned_text,
        resume_structured=resume.structured_data or {},
        resume_skills=resume_skills,
        jd_text=jd.raw_text,
        jd_structured=jd.structured_data or {},
        jd_skills=jd_skills,
        raw_weights=raw_weights,
    )

    skill_evals: List[SkillEvaluation] = match_result["skill_evaluations"]
    roadmap = build_skill_gap_roadmap(skill_evals, jd.title)

    analysis = Analysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=jd.id,
        overall_score=match_result["overall_score"],
        technical_skills_score=match_result["technical_skills_score"],
        experience_score=match_result["experience_score"],
        education_score=match_result["education_score"],
        responsibilities_score=match_result["responsibilities_score"],
        keywords_score=match_result["keywords_score"],
        weights_used=match_result["weights_used"],
        score_breakdown=match_result["score_breakdown"],
        ai_summary=roadmap["summary_text"],
        roadmap=roadmap,
        matching_engine_version=match_result["matching_engine_version"],
    )
    db.add(analysis)
    db.flush()

    for ev in skill_evals:
        db.add(
            SkillMatch(
                analysis_id=analysis.id,
                skill_name=ev.skill_name,
                category=ev.category,
                importance=ev.importance,
                match_status=ev.match_status,
                similarity_score=ev.similarity_score,
                resume_evidence=ev.resume_evidence,
                job_requirement=ev.job_requirement,
                suggested_improvement=ev.suggested_improvement,
                priority=ev.priority,
            )
        )

    if payload.generate_suggestions:
        suggestions = generate_resume_suggestions(
            resume.structured_data or {},
            jd.structured_data or {},
            skill_evals,
            llm_provider=llm_provider,
        )
        for sug in suggestions:
            db.add(
                ResumeSuggestion(
                    analysis_id=analysis.id,
                    section=sug["section"],
                    original_text=sug.get("original_text"),
                    improved_text=sug["improved_text"],
                    rationale=sug["rationale"],
                    keywords_added=sug.get("keywords_added", []),
                )
            )

    if payload.generate_interview_questions:
        questions = generate_interview_questions(
            resume.structured_data or {},
            jd.structured_data or {},
            skill_evals,
            question_type="all",
            count=10,
            llm_provider=llm_provider,
        )
        for q in questions:
            db.add(
                InterviewQuestion(
                    analysis_id=analysis.id,
                    question_type=q["question_type"],
                    category=q["category"],
                    difficulty=q["difficulty"],
                    question=q["question"],
                    why_asked=q["why_asked"],
                    sample_answer=q["sample_answer"],
                    key_points=q.get("key_points", []),
                    common_mistakes=q.get("common_mistakes", []),
                    follow_up_questions=q.get("follow_up_questions", []),
                )
            )

    db.commit()
    db.refresh(analysis)
    return _serialize_analysis_detail(analysis, db, current_user.id)


@router.get("", response_model=List[AnalysisSummary])
def list_analyses(
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List analysis history belonging to the authenticated user."""
    analyses = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .all()
    )
    summaries: List[AnalysisSummary] = []
    q_lower = search.strip().lower() if search else None
    for a in analyses:
        job_title = a.job_description.title if a.job_description else ""
        company = a.job_description.company if a.job_description else None
        resume_name = a.resume.original_filename if a.resume else ""
        if q_lower:
            haystack = f"{job_title} {company or ''} {resume_name}".lower()
            if q_lower not in haystack:
                continue
        summaries.append(
            AnalysisSummary(
                id=a.id,
                resume_id=a.resume_id,
                job_description_id=a.job_description_id,
                resume_filename=resume_name,
                job_title=job_title,
                company=company,
                overall_score=a.overall_score,
                technical_skills_score=a.technical_skills_score,
                experience_score=a.experience_score,
                education_score=a.education_score,
                responsibilities_score=a.responsibilities_score,
                keywords_score=a.keywords_score,
                matched_count=sum(1 for m in a.skill_matches if m.match_status == "matched"),
                partial_count=sum(1 for m in a.skill_matches if m.match_status == "partial"),
                missing_count=sum(1 for m in a.skill_matches if m.match_status == "missing"),
                created_at=a.created_at,
            )
        )
    return summaries


@router.get("/compare", response_model=List[AnalysisSummary])
def compare_analyses(
    ids: str = Query(..., description="Comma-separated analysis IDs to compare"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Compare two or more analyses side-by-side."""
    try:
        id_list = [int(x.strip()) for x in ids.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid analysis IDs.") from exc

    analyses = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id, Analysis.id.in_(id_list))
        .all()
    )
    return [
        AnalysisSummary(
            id=a.id,
            resume_id=a.resume_id,
            job_description_id=a.job_description_id,
            resume_filename=a.resume.original_filename if a.resume else "",
            job_title=a.job_description.title if a.job_description else "",
            company=a.job_description.company if a.job_description else None,
            overall_score=a.overall_score,
            technical_skills_score=a.technical_skills_score,
            experience_score=a.experience_score,
            education_score=a.education_score,
            responsibilities_score=a.responsibilities_score,
            keywords_score=a.keywords_score,
            matched_count=sum(1 for m in a.skill_matches if m.match_status == "matched"),
            partial_count=sum(1 for m in a.skill_matches if m.match_status == "partial"),
            missing_count=sum(1 for m in a.skill_matches if m.match_status == "missing"),
            created_at=a.created_at,
        )
        for a in analyses
    ]


@router.get("/{analysis_id}", response_model=AnalysisDetailRead)
def get_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis)
        .filter(Analysis.id == analysis_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return _serialize_analysis_detail(analysis, db, current_user.id)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis)
        .filter(Analysis.id == analysis_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    db.delete(analysis)
    db.commit()
    return None


@router.post("/{analysis_id}/suggestions/regenerate", response_model=List[ResumeSuggestionRead])
def regenerate_suggestions(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Regenerate AI resume improvement suggestions for an existing analysis."""
    analysis = (
        db.query(Analysis)
        .filter(Analysis.id == analysis_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    user_settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    llm_provider = user_settings.preferred_llm_provider if user_settings else None

    skill_evals = [
        SkillEvaluation(
            skill_name=m.skill_name,
            category=m.category,
            importance=m.importance,
            match_status=m.match_status,
            similarity_score=m.similarity_score,
            resume_evidence=m.resume_evidence,
            job_requirement=m.job_requirement,
            suggested_improvement=m.suggested_improvement or "",
            priority=m.priority,
        )
        for m in analysis.skill_matches
    ]

    db.query(ResumeSuggestion).filter(ResumeSuggestion.analysis_id == analysis.id).delete()
    suggestions = generate_resume_suggestions(
        analysis.resume.structured_data or {},
        analysis.job_description.structured_data or {},
        skill_evals,
        llm_provider=llm_provider,
    )
    created: List[ResumeSuggestion] = []
    for sug in suggestions:
        obj = ResumeSuggestion(
            analysis_id=analysis.id,
            section=sug["section"],
            original_text=sug.get("original_text"),
            improved_text=sug["improved_text"],
            rationale=sug["rationale"],
            keywords_added=sug.get("keywords_added", []),
        )
        db.add(obj)
        created.append(obj)
    db.commit()
    for obj in created:
        db.refresh(obj)
    return created


@router.post("/improve-bullet")
def improve_bullet_endpoint(
    payload: ImproveBulletRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Improve a custom resume bullet point on demand."""
    user_settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    llm_provider = user_settings.preferred_llm_provider if user_settings else None
    return improve_single_bullet(
        bullet_text=payload.bullet_text,
        target_role=payload.target_role,
        llm_provider=llm_provider,
    )
