"""Dashboard real-time database statistics and activity feed endpoint."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Analysis,
    ExtractedSkill,
    InterviewFeedback,
    InterviewPracticeSession,
    InterviewQuestion,
    JobDescription,
    Resume,
    ResumeSuggestion,
    User,
)
from app.schemas.schemas import ActivityItem, AnalysisSummary, DashboardStatsRead

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStatsRead)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Compute real database metrics, recent analyses, trends, and activity for the current user."""
    analyses = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .all()
    )
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )
    jds = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc())
        .all()
    )

    total_analyses = len(analyses)
    avg_score = round(sum(a.overall_score for a in analyses) / total_analyses, 1) if total_analyses else 0.0
    best_score = round(max(a.overall_score for a in analyses), 1) if total_analyses else 0.0

    resume_ids = [r.id for r in resumes]
    skills_identified = 0
    if resume_ids:
        skills_identified = (
            db.query(ExtractedSkill.normalized_name)
            .filter(ExtractedSkill.resume_id.in_(resume_ids))
            .distinct()
            .count()
        )

    analysis_ids = [a.id for a in analyses]
    suggestions_count = (
        db.query(ResumeSuggestion).filter(ResumeSuggestion.analysis_id.in_(analysis_ids)).count()
        if analysis_ids
        else 0
    )
    questions_count = (
        db.query(InterviewQuestion).filter(InterviewQuestion.analysis_id.in_(analysis_ids)).count()
        if analysis_ids
        else 0
    )

    practice_sessions = (
        db.query(InterviewPracticeSession)
        .filter(InterviewPracticeSession.user_id == current_user.id)
        .order_by(InterviewPracticeSession.created_at.desc())
        .all()
    )
    practice_scores = [ps.feedback.quality_score for ps in practice_sessions if ps.feedback is not None]
    avg_practice = round(sum(practice_scores) / len(practice_scores), 1) if practice_scores else 0.0

    recent_analyses: List[AnalysisSummary] = []
    for a in analyses[:6]:
        matched_c = sum(1 for m in a.skill_matches if m.match_status == "matched")
        partial_c = sum(1 for m in a.skill_matches if m.match_status == "partial")
        missing_c = sum(1 for m in a.skill_matches if m.match_status == "missing")
        recent_analyses.append(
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
                matched_count=matched_c,
                partial_count=partial_c,
                missing_count=missing_c,
                created_at=a.created_at,
            )
        )

    activity: List[ActivityItem] = []
    for a in analyses[:4]:
        activity.append(
            ActivityItem(
                id=f"analysis-{a.id}",
                type="analysis",
                title=f"Analyzed match for {a.job_description.title if a.job_description else 'Role'}",
                subtitle=f"Overall compatibility: {a.overall_score:.1f}%",
                timestamp=a.created_at,
                link=f"/results/{a.id}",
            )
        )
    for r in resumes[:3]:
        activity.append(
            ActivityItem(
                id=f"resume-{r.id}",
                type="resume",
                title=f"Uploaded resume {r.original_filename}",
                subtitle=f"{r.page_count} page(s) • {len(r.structured_data.get('skills', []))} skills extracted",
                timestamp=r.created_at,
                link="/analyzer",
            )
        )
    for ps in practice_sessions[:3]:
        score_txt = f"Score: {ps.feedback.quality_score:.1f}%" if ps.feedback else "Submitted"
        activity.append(
            ActivityItem(
                id=f"practice-{ps.id}",
                type="practice",
                title="Completed interview practice response",
                subtitle=score_txt,
                timestamp=ps.created_at,
                link="/interview",
            )
        )
    activity.sort(key=lambda item: item.timestamp, reverse=True)

    score_trend = [
        {
            "id": a.id,
            "label": (a.job_description.title[:18] + "...") if a.job_description and len(a.job_description.title) > 18 else (a.job_description.title if a.job_description else f"#{a.id}"),
            "overall": a.overall_score,
            "technical": a.technical_skills_score,
            "experience": a.experience_score,
            "date": a.created_at.strftime("%b %d"),
        }
        for a in reversed(analyses[:8])
    ]

    return DashboardStatsRead(
        total_analyses=total_analyses,
        average_match_score=avg_score,
        best_match_score=best_score,
        total_resumes=len(resumes),
        total_job_descriptions=len(jds),
        skills_identified=skills_identified,
        improvement_suggestions_count=suggestions_count,
        interview_questions_count=questions_count,
        practice_sessions_count=len(practice_sessions),
        average_practice_score=avg_practice,
        recent_analyses=recent_analyses,
        recent_activity=activity[:8],
        score_trend=score_trend,
    )
