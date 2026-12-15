"""AI Resume Improvement Engine with strict truthfulness and zero-fabrication guardrails."""

import re
from typing import Any, Dict, List, Optional

from app.services.llm_client import LLMClient
from app.services.matching_engine import SkillEvaluation

WEAK_OPENERS = {
    "worked on": "Engineered",
    "helped with": "Collaborated to deliver",
    "responsible for": "Owned and executed",
    "did": "Executed",
    "made": "Architected and built",
    "assisted": "Supported and streamlined",
    "handled": "Managed and optimized",
    "used": "Leveraged",
    "built": "Architected and built",
    "created": "Designed and implemented",
    "developed": "Developed and shipped",
}


def _strengthen_bullet(bullet: str, matched_keywords: List[str]) -> tuple[str, str, List[str]]:
    """Deterministically upgrade action verb, clarity, and metric placeholders without inventing facts."""
    original = bullet.strip()
    improved = original
    lower = original.lower()

    replaced_verb = False
    for weak, strong in WEAK_OPENERS.items():
        if lower.startswith(weak + " "):
            improved = strong + original[len(weak) :]
            replaced_verb = True
            break

    if not replaced_verb and improved:
        improved = improved[0].upper() + improved[1:]

    has_number = bool(re.search(r"\d+%|\d+\+?x|\$\d+|\d+\s*(?:ms|s|users|requests|hours|days)", improved, re.I))
    if not has_number:
        improved = improved.rstrip(".") + ", achieving [insert measurable impact, e.g., X% latency reduction or Y users served]."

    relevant_kw = [kw for kw in matched_keywords if kw.lower() in original.lower()][:4]
    rationale_parts = []
    if replaced_verb:
        rationale_parts.append("Replaces passive phrasing with a stronger, ATS-recognized action verb.")
    else:
        rationale_parts.append("Tightens phrasing for ATS readability and impact-first framing.")
    if not has_number:
        rationale_parts.append(
            "Adds an explicit metric placeholder so you can supply verified numbers without fabricating results."
        )
    else:
        rationale_parts.append("Preserves your verified quantitative metrics while improving executive clarity.")

    return improved, " ".join(rationale_parts), relevant_kw


def improve_single_bullet(
    bullet_text: str,
    target_role: Optional[str] = None,
    llm_provider: Optional[str] = None,
) -> Dict[str, Any]:
    """Improve a standalone bullet point via LLM (if configured) or deterministic engine."""
    client = LLMClient(llm_provider)
    if client.resolve_provider() != "heuristic":
        system_prompt = (
            "You are an ethical, ATS-savvy career coach. Improve the resume bullet point. "
            "STRICT RULES: Never invent companies, tools, certifications, or fake numbers. "
            "If metrics are missing, use [Insert metric, e.g. X%] placeholders. "
            "Return JSON with keys: improved_text, rationale, keywords_added (list of strings)."
        )
        user_prompt = f"Target role: {target_role or 'Software Engineer'}\nOriginal bullet:\n{bullet_text}"
        result = client.generate_json(system_prompt, user_prompt)
        if result and result.get("improved_text"):
            return {
                "original_text": bullet_text,
                "improved_text": str(result["improved_text"]),
                "rationale": str(result.get("rationale", "Improved action verb and ATS clarity.")),
                "keywords_added": list(result.get("keywords_added", [])),
            }

    improved, rationale, kw = _strengthen_bullet(bullet_text, [])
    return {
        "original_text": bullet_text,
        "improved_text": improved,
        "rationale": rationale,
        "keywords_added": kw,
    }


def generate_resume_suggestions(
    resume_structured: Dict[str, Any],
    jd_structured: Dict[str, Any],
    skill_evaluations: List[SkillEvaluation],
    llm_provider: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Generate tailored resume improvement suggestions grounded strictly in verified user data."""
    job_title = jd_structured.get("title") or "Target Role"
    company = jd_structured.get("company")
    matched_skills = [e.skill_name for e in skill_evaluations if e.match_status == "matched"]
    partial_skills = [e.skill_name for e in skill_evaluations if e.match_status == "partial"]
    missing_skills = [e.skill_name for e in skill_evaluations if e.match_status == "missing"]

    exp_bullets: List[str] = list(resume_structured.get("experience_bullets") or [])[:5]
    proj_bullets: List[str] = list(resume_structured.get("project_bullets") or [])[:3]
    summary_orig: str = resume_structured.get("summary") or ""
    years = resume_structured.get("estimated_years_experience") or 0

    client = LLMClient(llm_provider)
    if client.resolve_provider() != "heuristic":
        system_prompt = (
            "You are an expert ATS Resume Improver for CareerForge AI. "
            "CRITICAL ACCURACY RULES:\n"
            "1. NEVER invent employment history, companies, titles, certifications, or achievements.\n"
            "2. NEVER fabricate numerical metrics. Use '[insert verified metric]' placeholders when metrics are absent.\n"
            "3. NEVER claim the candidate has missing skills that are not in verified_skills.\n"
            "Return valid JSON: {\"suggestions\": [{\"section\": \"summary|experience|project|skills|draft\", "
            "\"original_text\": \"...\", \"improved_text\": \"...\", \"rationale\": \"...\", \"keywords_added\": [...]}]}"
        )
        user_prompt = (
            f"Target Job: {job_title} at {company or 'Target Company'}\n"
            f"Verified Resume Skills: {matched_skills}\n"
            f"Partially Matched Skills: {partial_skills}\n"
            f"Missing Skills (DO NOT CLAIM ON RESUME): {missing_skills}\n"
            f"Original Summary: {summary_orig}\n"
            f"Experience Bullets: {exp_bullets}\n"
            f"Project Bullets: {proj_bullets}\n"
            f"Education: {resume_structured.get('education_raw', '')}\n"
            f"Certifications: {resume_structured.get('certifications', [])}\n"
            "Produce 1 improved summary, improvements for each experience/project bullet, "
            "1 skills organization suggestion, and 1 complete verified improved resume draft."
        )
        llm_out = client.generate_json(system_prompt, user_prompt)
        if llm_out and isinstance(llm_out.get("suggestions"), list) and len(llm_out["suggestions"]) >= 2:
            cleaned: List[Dict[str, Any]] = []
            for item in llm_out["suggestions"]:
                if isinstance(item, dict) and item.get("improved_text"):
                    cleaned.append(
                        {
                            "section": str(item.get("section", "experience"))[:50],
                            "original_text": item.get("original_text"),
                            "improved_text": str(item["improved_text"]),
                            "rationale": str(item.get("rationale", "Tailored for ATS alignment.")),
                            "keywords_added": [str(k) for k in (item.get("keywords_added") or [])][:8],
                        }
                    )
            if cleaned:
                return cleaned

    # Deterministic, truthful NLP enhancement fallback
    suggestions: List[Dict[str, Any]] = []
    top_matched = matched_skills[:6]
    years_phrase = f"with {years}+ years of hands-on experience " if years and years > 0 else ""

    improved_summary = (
        f"Results-driven professional {years_phrase}applying {', '.join(top_matched[:4]) or 'modern engineering practices'} "
        f"to build reliable, scalable solutions aligned with {job_title} objectives. "
        f"Proven track record across verified projects and engineering deliverables, focused on clean architecture, "
        f"cross-functional collaboration, and [insert verified domain/impact focus]."
    )
    suggestions.append(
        {
            "section": "summary",
            "original_text": summary_orig or "(No professional summary section detected in uploaded resume)",
            "improved_text": improved_summary,
            "rationale": (
                f"Positions your verified strengths ({', '.join(top_matched[:4]) or 'core skills'}) upfront "
                f"for {job_title} recruiters and ATS parsers without inventing unverified claims."
            ),
            "keywords_added": top_matched[:4],
        }
    )

    for bullet in exp_bullets:
        imp, rat, kws = _strengthen_bullet(bullet, matched_skills)
        suggestions.append(
            {
                "section": "experience",
                "original_text": bullet,
                "improved_text": imp,
                "rationale": rat,
                "keywords_added": kws,
            }
        )

    for p_bullet in proj_bullets:
        imp, rat, kws = _strengthen_bullet(p_bullet, matched_skills)
        suggestions.append(
            {
                "section": "project",
                "original_text": p_bullet,
                "improved_text": imp,
                "rationale": f"Project bullet enhancement: {rat}",
                "keywords_added": kws,
            }
        )

    verified_all = list(dict.fromkeys(resume_structured.get("skills") or matched_skills))
    skills_rec = (
        f"Verified Skills to Highlight Prominently: {', '.join(matched_skills) or ', '.join(verified_all[:8])}.\n"
        + (
            f"Transferable / Adjacent Skills (clarify context only where truthful): {', '.join(partial_skills)}.\n"
            if partial_skills
            else ""
        )
        + (
            f"Note — Do NOT add unverified missing skills ({', '.join(missing_skills[:5])}) until you have practical experience."
            if missing_skills
            else ""
        )
    ).strip()
    suggestions.append(
        {
            "section": "skills",
            "original_text": ", ".join(verified_all) if verified_all else "(Skills extracted from full text)",
            "improved_text": skills_rec,
            "rationale": "Groups your verified skills by relevance to the target job description for rapid ATS scanning.",
            "keywords_added": top_matched,
        }
    )

    # Complete Verified Improved Resume Draft
    p_info = resume_structured.get("personal_info") or {}
    name_line = p_info.get("name") or "[Your Full Name]"
    contact_parts = [p for p in [p_info.get("email"), p_info.get("phone"), p_info.get("linkedin"), p_info.get("github")] if p]
    contact_line = " | ".join(contact_parts) if contact_parts else "[Email | Phone | LinkedIn | GitHub]"

    improved_exp_lines = [
        f"- {s['improved_text']}" for s in suggestions if s["section"] == "experience"
    ] or ["- [Keep your verified role titles/companies and enhance bullets with measurable metrics]"]

    improved_proj_lines = [
        f"- {s['improved_text']}" for s in suggestions if s["section"] == "project"
    ]

    draft_sections = [
        f"{name_line}\n{contact_line}",
        f"PROFESSIONAL SUMMARY\n{improved_summary}",
        f"VERIFIED CORE SKILLS\n{', '.join(verified_all) if verified_all else '[List your verified technical and soft skills]'}",
        "EXPERIENCE (Verified History + Suggested Phrasing)\n"
        + (resume_structured.get("experience_raw", "").split("\n")[0] + "\n" if resume_structured.get("experience_raw") else "")
        + "\n".join(improved_exp_lines),
    ]
    if improved_proj_lines or resume_structured.get("projects_raw"):
        draft_sections.append(
            "PROJECTS\n" + ("\n".join(improved_proj_lines) if improved_proj_lines else resume_structured.get("projects_raw", ""))
        )
    if resume_structured.get("education_raw"):
        draft_sections.append(f"EDUCATION\n{resume_structured['education_raw']}")
    if resume_structured.get("certifications"):
        draft_sections.append("CERTIFICATIONS\n" + "\n".join(f"- {c}" for c in resume_structured["certifications"]))

    suggestions.append(
        {
            "section": "draft",
            "original_text": "Verified Resume Baseline",
            "improved_text": "\n\n".join(draft_sections),
            "rationale": (
                "Complete ATS-friendly improved resume draft built strictly from your verified contact info, "
                "skills, education, certifications, and enhanced bullets with explicit metric placeholders."
            ),
            "keywords_added": top_matched,
        }
    )

    return suggestions
