"""Interview question generation, bookmarking, regeneration, and practice evaluation endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Analysis,
    BookmarkedQuestion,
    InterviewFeedback,
    InterviewPracticeSession,
    InterviewQuestion,
    User,
    UserSettings,
)
from app.schemas.schemas import (
    BookmarkToggleRequest,
    InterviewFeedbackRead,
    InterviewGenerateRequest,
    InterviewQuestionRead,
    PracticeSessionRead,
    PracticeSubmitRequest,
)
from app.services.interview_evaluator import evaluate_practice_answer
from app.services.interview_generator import generate_interview_questions
from app.services.matching_engine import SkillEvaluation

router = APIRouter(prefix="/interview", tags=["Interview Preparation"])


def _serialize_question(q: InterviewQuestion, bookmarked_ids: set[int]) -> InterviewQuestionRead:
    return InterviewQuestionRead(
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


@router.post("/generate", response_model=List[InterviewQuestionRead])
def generate_questions_for_analysis(
    payload: InterviewGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate (or replace) personalized interview questions for an analysis."""
    analysis = (
        db.query(Analysis)
        .filter(Analysis.id == payload.analysis_id, Analysis.user_id == current_user.id)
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

    questions_data = generate_interview_questions(
        analysis.resume.structured_data or {},
        analysis.job_description.structured_data or {},
        skill_evals,
        question_type=payload.question_type,
        count=payload.count,
        llm_provider=llm_provider,
    )

    # Clear existing questions of matching type (or all if 'all')
    q_query = db.query(InterviewQuestion).filter(InterviewQuestion.analysis_id == analysis.id)
    if payload.question_type != "all":
        q_query = q_query.filter(InterviewQuestion.question_type == payload.question_type)
    q_query.delete()

    created: List[InterviewQuestion] = []
    for item in questions_data:
        q = InterviewQuestion(
            analysis_id=analysis.id,
            question_type=item["question_type"],
            category=item["category"],
            difficulty=item["difficulty"],
            question=item["question"],
            why_asked=item["why_asked"],
            sample_answer=item["sample_answer"],
            key_points=item.get("key_points", []),
            common_mistakes=item.get("common_mistakes", []),
            follow_up_questions=item.get("follow_up_questions", []),
        )
        db.add(q)
        created.append(q)

    db.commit()
    for q in created:
        db.refresh(q)

    all_questions = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.analysis_id == analysis.id)
        .order_by(InterviewQuestion.id.asc())
        .all()
    )
    bookmarked = {
        b.question_id
        for b in db.query(BookmarkedQuestion).filter(BookmarkedQuestion.user_id == current_user.id).all()
    }
    return [_serialize_question(q, bookmarked) for q in all_questions]


@router.post("/questions/{question_id}/regenerate", response_model=InterviewQuestionRead)
def regenerate_single_question(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Regenerate a single interview question in place."""
    question = (
        db.query(InterviewQuestion)
        .join(Analysis)
        .filter(InterviewQuestion.id == question_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    analysis = question.analysis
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

    candidates = generate_interview_questions(
        analysis.resume.structured_data or {},
        analysis.job_description.structured_data or {},
        skill_evals,
        question_type=question.question_type,
        count=6,
        llm_provider=llm_provider,
    )
    chosen = next((c for c in candidates if c["question"] != question.question), candidates[0])

    question.category = chosen["category"]
    question.difficulty = chosen["difficulty"]
    question.question = chosen["question"]
    question.why_asked = chosen["why_asked"]
    question.sample_answer = chosen["sample_answer"]
    question.key_points = chosen.get("key_points", [])
    question.common_mistakes = chosen.get("common_mistakes", [])
    question.follow_up_questions = chosen.get("follow_up_questions", [])
    db.add(question)
    db.commit()
    db.refresh(question)

    is_bm = (
        db.query(BookmarkedQuestion)
        .filter(BookmarkedQuestion.user_id == current_user.id, BookmarkedQuestion.question_id == question.id)
        .first()
        is not None
    )
    return _serialize_question(question, {question.id} if is_bm else set())


@router.post("/questions/{question_id}/bookmark")
def toggle_bookmark(
    question_id: int,
    payload: BookmarkToggleRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bookmark or unbookmark an interview question."""
    question = (
        db.query(InterviewQuestion)
        .join(Analysis)
        .filter(InterviewQuestion.id == question_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    existing = (
        db.query(BookmarkedQuestion)
        .filter(BookmarkedQuestion.user_id == current_user.id, BookmarkedQuestion.question_id == question_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"question_id": question_id, "is_bookmarked": False}

    bm = BookmarkedQuestion(
        user_id=current_user.id,
        question_id=question_id,
        notes=payload.notes if payload else None,
    )
    db.add(bm)
    db.commit()
    return {"question_id": question_id, "is_bookmarked": True}


@router.get("/bookmarks", response_model=List[InterviewQuestionRead])
def list_bookmarks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(BookmarkedQuestion)
        .filter(BookmarkedQuestion.user_id == current_user.id)
        .order_by(BookmarkedQuestion.created_at.desc())
        .all()
    )
    return [_serialize_question(b.question, {b.question_id}) for b in rows if b.question]


@router.post("/practice", response_model=PracticeSessionRead, status_code=status.HTTP_201_CREATED)
def submit_practice_answer(
    payload: PracticeSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a practice answer and receive structured AI-generated feedback."""
    question = (
        db.query(InterviewQuestion)
        .join(Analysis)
        .filter(
            InterviewQuestion.id == payload.question_id,
            InterviewQuestion.analysis_id == payload.analysis_id,
            Analysis.user_id == current_user.id,
        )
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview question not found.")

    user_settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    llm_provider = user_settings.preferred_llm_provider if user_settings else None

    eval_result = evaluate_practice_answer(
        question_text=question.question,
        question_type=question.question_type,
        key_points=question.key_points or [],
        sample_answer=question.sample_answer,
        user_answer=payload.user_answer.strip(),
        llm_provider=llm_provider,
    )

    session = InterviewPracticeSession(
        user_id=current_user.id,
        analysis_id=payload.analysis_id,
        question_id=payload.question_id,
        user_answer=payload.user_answer.strip(),
    )
    db.add(session)
    db.flush()

    feedback = InterviewFeedback(
        practice_session_id=session.id,
        quality_score=eval_result["quality_score"],
        relevance_score=eval_result["relevance_score"],
        clarity_score=eval_result["clarity_score"],
        depth_score=eval_result["depth_score"],
        strengths=eval_result["strengths"],
        improvements=eval_result["improvements"],
        suggested_revision=eval_result["suggested_revision"],
        disclaimer=eval_result["disclaimer"],
    )
    db.add(feedback)
    db.commit()
    db.refresh(session)
    db.refresh(feedback)

    return PracticeSessionRead(
        id=session.id,
        analysis_id=session.analysis_id,
        question_id=session.question_id,
        question_text=question.question,
        user_answer=session.user_answer,
        feedback=InterviewFeedbackRead.model_validate(feedback),
        created_at=session.created_at,
    )


@router.get("/practice/history", response_model=List[PracticeSessionRead])
def list_practice_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(InterviewPracticeSession)
        .filter(InterviewPracticeSession.user_id == current_user.id)
        .order_by(InterviewPracticeSession.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        PracticeSessionRead(
            id=s.id,
            analysis_id=s.analysis_id,
            question_id=s.question_id,
            question_text=s.question.question if s.question else "",
            user_answer=s.user_answer,
            feedback=InterviewFeedbackRead.model_validate(s.feedback) if s.feedback else None,
            created_at=s.created_at,
        )
        for s in sessions
    ]
