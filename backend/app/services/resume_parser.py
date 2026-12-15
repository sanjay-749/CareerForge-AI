"""Resume PDF validation, PyMuPDF text extraction, cleaning, and structured section parsing."""

import re
from typing import Any, Dict, List, Optional, Tuple

import pymupdf as fitz  # PyMuPDF

from app.services.skill_extractor import ExtractedSkillItem, extract_skills

SECTION_PATTERNS: Dict[str, List[str]] = {
    "summary": [
        r"^(?:professional\s+)?summary$",
        r"^(?:career\s+)?objective$",
        r"^profile$",
        r"^about(?:\s+me)?$",
    ],
    "experience": [
        r"^(?:work\s+|professional\s+)?experience$",
        r"^employment(?:\s+history)?$",
        r"^career\s+history$",
        r"^internships?$",
    ],
    "education": [
        r"^education(?:al\s+background)?$",
        r"^academic\s+(?:background|qualifications)$",
    ],
    "skills": [
        r"^(?:technical\s+|core\s+|key\s+)?skills(?:\s*&\s*technologies)?$",
        r"^technologies$",
        r"^competencies$",
        r"^tech\s+stack$",
    ],
    "projects": [
        r"^(?:key\s+|academic\s+|personal\s+)?projects$",
    ],
    "certifications": [
        r"^certifications?(?:\s*&\s*licenses)?$",
        r"^licenses?(?:\s*&\s*certifications)?$",
        r"^awards(?:\s*&\s*certifications)?$",
    ],
}


def validate_pdf_bytes(file_bytes: bytes, max_bytes: int) -> None:
    """Validate uploaded PDF size and magic header."""
    if not file_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(file_bytes) > max_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.")
    if not file_bytes.lstrip()[:5].startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file. File header does not match PDF format.")


def extract_text_from_pdf(file_bytes: bytes) -> Tuple[str, int]:
    """Extract raw text and page count from PDF bytes using PyMuPDF."""
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Could not open PDF document: {exc}") from exc

    if doc.page_count == 0:
        doc.close()
        raise ValueError("PDF document has 0 pages.")

    pages_text: List[str] = []
    for page in doc:
        pages_text.append(page.get_text("text"))
    page_count = doc.page_count
    doc.close()

    raw_text = "\n".join(pages_text)
    if len(raw_text.strip()) < 40:
        raise ValueError(
            "Could not extract readable text from PDF. Scanned image-only PDFs without OCR text are not supported."
        )
    return raw_text, page_count


def clean_resume_text(raw_text: str) -> str:
    """Normalize whitespace, bullet symbols, and line breaks while preserving structure."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\u2022\u25cf\u25aa\u25e6\uf0b7]", "- ", text)
    text = re.sub(r"[ \t]+", " ", text)
    lines = [line.strip() for line in text.split("\n")]
    cleaned_lines: List[str] = []
    blank_count = 0
    for line in lines:
        if not line:
            blank_count += 1
            if blank_count <= 1:
                cleaned_lines.append("")
        else:
            blank_count = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def _match_section_header(line: str) -> Optional[str]:
    candidate = re.sub(r"[:\-_|]+$", "", line.strip()).strip().lower()
    if len(candidate) > 45 or not candidate:
        return None
    for section, patterns in SECTION_PATTERNS.items():
        for pat in patterns:
            if re.match(pat, candidate, flags=re.IGNORECASE):
                return section
    return None


def identify_sections(cleaned_text: str) -> Dict[str, str]:
    """Partition cleaned resume text into named sections."""
    sections: Dict[str, List[str]] = {
        "header": [],
        "summary": [],
        "experience": [],
        "education": [],
        "skills": [],
        "projects": [],
        "certifications": [],
    }
    current = "header"
    for line in cleaned_text.split("\n"):
        detected = _match_section_header(line)
        if detected:
            current = detected
            continue
        sections[current].append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items()}


def extract_personal_info(cleaned_text: str, header_text: str) -> Dict[str, Optional[str]]:
    """Extract only information genuinely present in the resume without fabricating."""
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", cleaned_text)
    phone_match = re.search(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}", cleaned_text)
    linkedin_match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+", cleaned_text, re.I)
    github_match = re.search(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_-]+", cleaned_text, re.I)

    name: Optional[str] = None
    for line in (header_text or cleaned_text).split("\n")[:5]:
        stripped = line.strip()
        if not stripped:
            continue
        if "@" in stripped or "http" in stripped.lower() or re.search(r"\d{4}", stripped):
            continue
        if 2 <= len(stripped.split()) <= 5 and len(stripped) <= 60:
            name = stripped
            break

    return {
        "name": name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "linkedin": linkedin_match.group(0) if linkedin_match else None,
        "github": github_match.group(0) if github_match else None,
    }


def extract_bullets(section_text: str) -> List[str]:
    """Extract bullet points or concise achievement lines from a resume section."""
    if not section_text:
        return []
    bullets: List[str] = []
    for line in section_text.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(("-", "*", "•")):
            content = stripped.lstrip("-*• ").strip()
            if len(content) >= 15:
                bullets.append(content)
        elif len(stripped) >= 35 and any(
            stripped.lower().startswith(verb)
            for verb in (
                "built", "developed", "designed", "implemented", "led", "created",
                "engineered", "optimized", "managed", "architected", "deployed",
                "automated", "improved", "reduced", "increased", "collaborated",
            )
        ):
            bullets.append(stripped)
    return bullets


def _extract_entries(section_text: str) -> List[str]:
    if not section_text:
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n", section_text) if b.strip()]
    if blocks:
        return blocks
    return [line.strip() for line in section_text.split("\n") if line.strip()]


def estimate_years_experience(experience_text: str, full_text: str) -> float:
    """Estimate years of experience from explicit mentions or year ranges in experience section."""
    explicit = re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience", full_text, re.I)
    if explicit:
        return max(float(val) for val in explicit)

    target = experience_text or ""
    year_ranges = re.findall(r"(20\d{2}|19\d{2})\s*[-–—to]+\s*(20\d{2}|19\d{2}|present|current)", target, re.I)
    total_years = 0.0
    for start_str, end_str in year_ranges:
        start_y = int(start_str)
        end_y = 2026 if end_str.lower() in {"present", "current"} else int(end_str)
        if 1970 <= start_y <= end_y <= 2027:
            total_years += max(0.5, float(end_y - start_y))
    return round(min(total_years, 40.0), 1)


def parse_resume_pdf(file_bytes: bytes, max_bytes: int) -> Tuple[str, str, int, Dict[str, Any], List[ExtractedSkillItem]]:
    """Run the full resume extraction & structuring pipeline."""
    validate_pdf_bytes(file_bytes, max_bytes)
    raw_text, page_count = extract_text_from_pdf(file_bytes)
    cleaned_text = clean_resume_text(raw_text)
    sections = identify_sections(cleaned_text)
    personal_info = extract_personal_info(cleaned_text, sections.get("header", ""))
    skills = extract_skills(cleaned_text, is_job_description=False)

    experience_bullets = extract_bullets(sections.get("experience", ""))
    project_bullets = extract_bullets(sections.get("projects", ""))
    if not experience_bullets and sections.get("experience"):
        experience_bullets = [
            line.strip()
            for line in sections["experience"].split("\n")
            if len(line.strip()) >= 25
        ][:12]

    estimated_years = estimate_years_experience(sections.get("experience", ""), cleaned_text)

    structured_data: Dict[str, Any] = {
        "personal_info": personal_info,
        "summary": sections.get("summary", ""),
        "experience_raw": sections.get("experience", ""),
        "experience_entries": _extract_entries(sections.get("experience", "")),
        "experience_bullets": experience_bullets,
        "education_raw": sections.get("education", ""),
        "education_entries": _extract_entries(sections.get("education", "")),
        "projects_raw": sections.get("projects", ""),
        "project_entries": _extract_entries(sections.get("projects", "")),
        "project_bullets": project_bullets,
        "certifications_raw": sections.get("certifications", ""),
        "certifications": [
            line.lstrip("-*• ").strip()
            for line in sections.get("certifications", "").split("\n")
            if line.strip()
        ],
        "skills": [s.skill_name for s in skills],
        "estimated_years_experience": estimated_years,
    }

    return raw_text, cleaned_text, page_count, structured_data, skills
