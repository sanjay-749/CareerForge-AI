"""Authentication, profile, and persistent user settings endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.models.models import User, UserSettings
from app.schemas.schemas import (
    TokenResponse,
    UserLogin,
    UserRead,
    UserRegister,
    UserSettingsRead,
    UserSettingsUpdate,
    UserUpdate,
)

router = APIRouter(prefix="/auth", tags=["Authentication & User"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegister, db: Session = Depends(get_db)):
    """Register a new user account, create default settings, and issue a JWT."""
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        target_role=payload.target_role.strip() if payload.target_role else None,
    )
    db.add(user)
    db.flush()

    default_settings = UserSettings(
        user_id=user.id,
        weight_technical_skills=settings.WEIGHT_TECHNICAL_SKILLS,
        weight_experience=settings.WEIGHT_EXPERIENCE,
        weight_education=settings.WEIGHT_EDUCATION,
        weight_responsibilities=settings.WEIGHT_RESPONSIBILITIES,
        weight_keywords=settings.WEIGHT_KEYWORDS,
    )
    db.add(default_settings)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login_user(payload: UserLogin, db: Session = Depends(get_db)):
    """Authenticate an existing user and return a JWT access token."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


@router.post("/logout")
def logout_user(current_user: User = Depends(get_current_user)):
    """Acknowledge client logout (stateless JWT cleared on client)."""
    return {"message": "Logged out successfully.", "user_id": current_user.id}


@router.get("/me", response_model=UserRead)
def get_profile(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return current_user


@router.put("/me", response_model=UserRead)
def update_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's profile fields."""
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(current_user, field, value.strip() if isinstance(value, str) else value)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/settings", response_model=UserSettingsRead)
def get_user_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch persistent user settings, creating defaults if absent."""
    user_settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    if not user_settings:
        user_settings = UserSettings(user_id=current_user.id)
        db.add(user_settings)
        db.commit()
        db.refresh(user_settings)
    return user_settings


@router.put("/settings", response_model=UserSettingsRead)
def update_user_settings(
    payload: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update persistent theme, notification, weight, or LLM preferences."""
    user_settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    if not user_settings:
        user_settings = UserSettings(user_id=current_user.id)
        db.add(user_settings)
        db.flush()

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user_settings, field, value)

    db.add(user_settings)
    db.commit()
    db.refresh(user_settings)
    return user_settings
