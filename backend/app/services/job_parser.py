"""Job description extraction and parsing for pasted text, TXT, and PDF files."""

import re
from typing import Any, Dict, List, Optional, Tuple

import pymupdf as fitz

from app.services.skill_extractor import ExtractedSkillItem, extract_skills


def extract_jd_text_from_file(file_bytes: bytes, filename: str, max_bytes: int) -> Tuple[str, str]:
    """Extract text from an uploaded PDF or TXT job description file."""
    if not file_bytes:
        raise ValueError("Uploaded job description file is empty.")
    if len(file_bytes) > max_bytes:
        raise ValueError(f"File exceeds maximum size of {max_bytes // (1024 * 1024)} MB.")

    lower_name = filename.lower()
    if lower_name.endswith(".pdf"):
        if not file_bytes.lstrip()[:5].startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file.")
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = "\n".join(page.get_text("text") for page in doc)
        doc.close()
        return text.strip(), "pdf"

    if lower_name.endswith(".txt"):
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = file_bytes.decode("latin-1", errors="replace")
        return text.strip(), "txt"

    raise ValueError("Unsupported file type. Upload a .pdf or .txt job description file.")


def validate_job_description_text(raw_text: str) -> str:
    cleaned = raw_text.strip()
    words = [w for w in re.findall(r"\b\w+\b", cleaned) if len(w) > 1]
    if len(cleaned) < 50 or len(words) < 12:
        raise ValueError(
            "Job description is too short. Provide at least 50 characters and 12 meaningful words."
        )
    return cleaned


def _extract_section_lines(raw_text: str, headers: List[str]) -> List[str]:
    lines = [line.strip() for line in raw_text.replace("\r\n", "\n").split("\n")]
    captured: List[str] = []
    in_section = False
    stop_headers = [
        "responsibilities", "requirements", "qualifications", "required skills",
        "preferred skills", "nice to have", "benefits", "about us", "about the company",
        "compensation", "what you'll do", "what we're looking for",
    ]

    for line in lines:
        low = re.sub(r"[:\-]+$", "", line.lower()).strip()
        if any(h in low for h in headers) and len(low) <= 65:
            in_section = True
            continue
        if in_section and any(low == sh or low.startswith(sh) for sh in stop_headers) and len(low) <= 65:
            if not any(h in low for h in headers):
                in_section = False
                continue
        if in_section and line:
            cleaned = line.lstrip("-*• ").strip()
            if len(cleaned) >= 12:
                captured.append(cleaned)
    return captured[:20]


def _extract_experience_years_required(raw_text: str) -> Optional[float]:
    matches = re.findall(
        r"(\d+(?:\.\d+)?)\+?\s*(?:-\s*\d+\s*)?(?:years?|yrs?)(?:\s+of)?\s+(?:experience|work|relevant|software|engineering)",
        raw_text,
        re.IGNORECASE,
    )
    if not matches:
        matches = re.findall(r"minimum\s+(?:of\s+)?(\d+)\+?\s*(?:years?|yrs?)", raw_text, re.IGNORECASE)
    if not matches:
        return None
    return float(min(int(float(m)) for m in matches))


def _extract_education_requirements(raw_text: str) -> List[str]:
    edu_lines: List[str] = []
    for line in raw_text.split("\n"):
        if re.search(
            r"\b(?:bachelor|master|ph\.?d|b\.tech|m\.tech|b\.s\.|m\.s\.|degree in|computer science|engineering)\b",
            line,
            re.I,
        ):
            cleaned = line.strip().lstrip("-*• ")
            if len(cleaned) >= 10:
                edu_lines.append(cleaned)
    return edu_lines[:6]


def parse_job_description(title: str, company: Optional[str], raw_text: str) -> Tuple[Dict[str, Any], List[ExtractedSkillItem]]:
    """Parse structured fields and skills from a job description."""
    cleaned = validate_job_description_text(raw_text)
    skills = extract_skills(cleaned, is_job_description=True)

    required_skills = [s.skill_name for s in skills if s.importance == "required"]
    preferred_skills = [s.skill_name for s in skills if s.importance == "preferred"]

    responsibilities = _extract_section_lines(
        cleaned, ["responsibilities", "what you'll do", "what you will do", "key duties", "role overview"]
    )
    if not responsibilities:
        responsibilities = [
            line.strip().lstrip("-*• ")
            for line in cleaned.split("\n")
            if line.strip().startswith(("-", "*", "•")) and len(line.strip()) > 20
        ][:10]

    qualifications = _extract_education_requirements(cleaned)
    technical_requirements = _extract_section_lines(
        cleaned, ["requirements", "required skills", "technical skills", "what we're looking for", "qualifications"]
    )
    min_years = _extract_experience_years_required(cleaned)

    keywords = list(dict.fromkeys([s.skill_name for s in skills]))

    structured = {
        "title": title.strip(),
        "company": company.strip() if company else None,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "qualifications": qualifications,
        "min_years_experience": min_years,
        "technical_requirements": technical_requirements,
        "responsibilities": responsibilities,
        "keywords": keywords,
    }
    return structured, skills
