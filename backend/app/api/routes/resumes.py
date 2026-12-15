"""Resume upload, PDF parsing, listing, and deletion endpoints."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import ExtractedSkill, Resume, User
from app.schemas.schemas import ResumeListItem, ResumeRead
from app.services.resume_parser import parse_resume_pdf
from app.utils.file_utils import generate_storage_path, sanitize_filename

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeRead, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a PDF resume, validate it, extract structured data via PyMuPDF, and persist."""
    safe_orig_name = sanitize_filename(file.filename or "resume.pdf")
    if not safe_orig_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files (.pdf) are supported for resume upload.",
        )

    file_bytes = await file.read()
    try:
        raw_text, cleaned_text, page_count, structured_data, extracted_skills = parse_resume_pdf(
            file_bytes, settings.max_upload_bytes
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    stored_name, storage_path = generate_storage_path(
        settings.upload_path, current_user.id, safe_orig_name, ext=".pdf"
    )
    storage_path.write_bytes(file_bytes)

    resume = Resume(
        user_id=current_user.id,
        original_filename=safe_orig_name,
        stored_filename=stored_name,
        file_path=str(storage_path),
        file_size_bytes=len(file_bytes),
        page_count=page_count,
        raw_text=raw_text,
        cleaned_text=cleaned_text,
        structured_data=structured_data,
    )
    db.add(resume)
    db.flush()

    for skill in extracted_skills:
        db.add(
            ExtractedSkill(
                resume_id=resume.id,
                skill_name=skill.skill_name,
                normalized_name=skill.normalized_name,
                category=skill.category,
                importance=skill.importance,
                evidence=skill.evidence,
            )
        )

    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=List[ResumeListItem])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List resumes belonging to the authenticated user."""
    return (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )


@router.get("/{resume_id}", response_model=ResumeRead)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch a single resume owned by the authenticated user."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return resume


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a resume and its stored PDF file."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    file_path = Path(resume.file_path)
    db.delete(resume)
    db.commit()
    if file_path.exists():
        file_path.unlink(missing_ok=True)
    return None
