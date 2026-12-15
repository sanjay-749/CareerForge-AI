"""Filename sanitization and safe upload path utilities."""

import re
import uuid
from pathlib import Path


def sanitize_filename(filename: str) -> str:
    """Sanitize an uploaded filename to prevent path traversal and unsafe characters."""
    base = Path(filename or "upload.pdf").name
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base).strip("._")
    if not cleaned:
        cleaned = "document.pdf"
    return cleaned[:180]


def generate_storage_path(base_dir: Path, user_id: int, original_filename: str, ext: str = ".pdf") -> tuple[str, Path]:
    """Generate a unique, user-isolated storage filename and resolved path."""
    user_dir = base_dir / f"user_{user_id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    safe_stem = sanitize_filename(Path(original_filename).stem)[:60]
    stored_name = f"{uuid.uuid4().hex}_{safe_stem}{ext}"
    target = (user_dir / stored_name).resolve()
    if not str(target).startswith(str(user_dir.resolve())):
        raise ValueError("Invalid storage path resolved")
    return stored_name, target
