"""Job description input, PDF/TXT upload, editing, and retrieval endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import ExtractedSkill, JobDescription, User
from app.schemas.schemas import JobDescriptionCreate, JobDescriptionRead, JobDescriptionUpdate
from app.services.job_parser import extract_jd_text_from_file, parse_job_description

router = APIRouter(prefix="/job-descriptions", tags=["Job Descriptions"])


def _save_jd_skills(db: Session, jd: JobDescription, skills) -> None:
    db.query(ExtractedSkill).filter(ExtractedSkill.job_description_id == jd.id).delete()
    for s in skills:
        db.add(
            ExtractedSkill(
                job_description_id=jd.id,
                skill_name=s.skill_name,
                normalized_name=s.normalized_name,
                category=s.category,
                importance=s.importance,
                evidence=s.evidence,
            )
        )


@router.post("", response_model=JobDescriptionRead, status_code=status.HTTP_201_CREATED)
def create_job_description(
    payload: JobDescriptionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create and parse a job description from pasted text."""
    try:
        structured, skills = parse_job_description(payload.title, payload.company, payload.raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    jd = JobDescription(
        user_id=current_user.id,
        title=payload.title.strip(),
        company=payload.company.strip() if payload.company else None,
        raw_text=payload.raw_text.strip(),
        source_type="text",
        structured_data=structured,
    )
    db.add(jd)
    db.flush()
    _save_jd_skills(db, jd, skills)
    db.commit()
    db.refresh(jd)
    return jd


@router.post("/upload", response_model=JobDescriptionRead, status_code=status.HTTP_201_CREATED)
async def upload_job_description_file(
    title: str = Form(..., min_length=2, max_length=200),
    company: Optional[str] = Form(default=None, max_length=150),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a PDF or TXT job description file and extract requirements."""
    file_bytes = await file.read()
    try:
        raw_text, source_type = extract_jd_text_from_file(
            file_bytes, file.filename or "job.txt", settings.max_upload_bytes
        )
        structured, skills = parse_job_description(title, company, raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    jd = JobDescription(
        user_id=current_user.id,
        title=title.strip(),
        company=company.strip() if company else None,
        raw_text=raw_text,
        source_type=source_type,
        structured_data=structured,
    )
    db.add(jd)
    db.flush()
    _save_jd_skills(db, jd, skills)
    db.commit()
    db.refresh(jd)
    return jd


@router.get("", response_model=List[JobDescriptionRead])
def list_job_descriptions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List saved job descriptions owned by the current user."""
    return (
        db.query(JobDescription)
        .filter(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.updated_at.desc())
        .all()
    )


@router.get("/{jd_id}", response_model=JobDescriptionRead)
def get_job_description(
    jd_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jd = (
        db.query(JobDescription)
        .filter(JobDescription.id == jd_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not jd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    return jd


@router.put("/{jd_id}", response_model=JobDescriptionRead)
def update_job_description(
    jd_id: int,
    payload: JobDescriptionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jd = (
        db.query(JobDescription)
        .filter(JobDescription.id == jd_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not jd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    if payload.title is not None:
        jd.title = payload.title.strip()
    if payload.company is not None:
        jd.company = payload.company.strip() or None
    if payload.raw_text is not None:
        jd.raw_text = payload.raw_text.strip()

    try:
        structured, skills = parse_job_description(jd.title, jd.company, jd.raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    jd.structured_data = structured
    _save_jd_skills(db, jd, skills)
    db.add(jd)
    db.commit()
    db.refresh(jd)
    return jd


@router.delete("/{jd_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_description(
    jd_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jd = (
        db.query(JobDescription)
        .filter(JobDescription.id == jd_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not jd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    db.delete(jd)
    db.commit()
    return None
