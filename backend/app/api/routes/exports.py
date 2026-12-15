"""Downloadable DOCX and PDF report export endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Analysis, User
from app.services.export_service import (
    generate_interview_bank_pdf,
    generate_skill_gap_pdf,
    generate_suggestions_docx,
    generate_suggestions_pdf,
)

router = APIRouter(prefix="/exports", tags=["Exports"])


def _get_user_analysis(analysis_id: int, user_id: int, db: Session) -> Analysis:
    analysis = (
        db.query(Analysis)
        .filter(Analysis.id == analysis_id, Analysis.user_id == user_id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return analysis


@router.get("/{analysis_id}/suggestions/docx")
def export_suggestions_docx(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_user_analysis(analysis_id, current_user.id, db)
    if not analysis.resume_suggestions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No resume suggestions available for this analysis.",
        )
    content = generate_suggestions_docx(analysis, analysis.resume_suggestions)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="careerforge-resume-improvements-{analysis_id}.docx"'},
    )


@router.get("/{analysis_id}/suggestions/pdf")
def export_suggestions_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_user_analysis(analysis_id, current_user.id, db)
    if not analysis.resume_suggestions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No resume suggestions available for this analysis.",
        )
    content = generate_suggestions_pdf(analysis, analysis.resume_suggestions)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="careerforge-resume-improvements-{analysis_id}.pdf"'},
    )


@router.get("/{analysis_id}/skill-gap/pdf")
def export_skill_gap_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_user_analysis(analysis_id, current_user.id, db)
    content = generate_skill_gap_pdf(analysis, analysis.skill_matches)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="careerforge-skill-gap-report-{analysis_id}.pdf"'},
    )


@router.get("/{analysis_id}/interview/pdf")
def export_interview_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = _get_user_analysis(analysis_id, current_user.id, db)
    if not analysis.interview_questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No interview questions available for this analysis.",
        )
    content = generate_interview_bank_pdf(analysis, analysis.interview_questions)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="careerforge-interview-bank-{analysis_id}.pdf"'},
    )
