"""Skill gap categorization, priority roadmap builder, and learning recommendations."""

from typing import Any, Dict, List

from app.services.matching_engine import SkillEvaluation


def build_skill_gap_roadmap(
    skill_evaluations: List[SkillEvaluation],
    job_title: str,
) -> Dict[str, Any]:
    """Build a structured 3-tier priority roadmap and executive summary from verified matches."""
    matched = [e for e in skill_evaluations if e.match_status == "matched"]
    partial = [e for e in skill_evaluations if e.match_status == "partial"]
    missing = [e for e in skill_evaluations if e.match_status == "missing"]

    high_priority = [
        {
            "skill": e.skill_name,
            "category": e.category,
            "status": e.match_status,
            "recommendation": (
                f"Complete a hands-on mini-project or production module using {e.skill_name} "
                f"and document measurable outcomes before applying to {job_title}."
            ),
        }
        for e in (missing + partial)
        if e.priority == "high"
    ]

    medium_priority = [
        {
            "skill": e.skill_name,
            "category": e.category,
            "status": e.match_status,
            "recommendation": (
                e.suggested_improvement
                or f"Strengthen applied proficiency in {e.skill_name} and link concrete evidence in your resume."
            ),
        }
        for e in (missing + partial)
        if e.priority == "medium"
    ]

    desirable_priority = [
        {
            "skill": e.skill_name,
            "category": e.category,
            "status": e.match_status,
            "recommendation": (
                f"Optional bonus skill for {job_title}. Familiarize yourself with core {e.skill_name} concepts "
                f"to stand out during technical discussions."
            ),
        }
        for e in (missing + partial)
        if e.priority == "low"
    ]

    total = len(skill_evaluations)
    coverage = round(((len(matched) + 0.5 * len(partial)) / total) * 100.0, 1) if total > 0 else 0.0

    summary_parts = [
        f"Analyzed {total} target skills and requirements for {job_title}: "
        f"{len(matched)} matched, {len(partial)} partially matched, and {len(missing)} missing "
        f"({coverage}% weighted skill coverage)."
    ]
    if high_priority:
        top_missing = ", ".join(item["skill"] for item in high_priority[:4])
        summary_parts.append(f"Top high-priority gaps to address first: {top_missing}.")
    else:
        summary_parts.append("Strong core skill coverage with no critical required technical gaps detected.")

    return {
        "counts": {
            "total": total,
            "matched": len(matched),
            "partial": len(partial),
            "missing": len(missing),
            "coverage_percentage": coverage,
        },
        "high_priority": high_priority,
        "medium_priority": medium_priority,
        "desirable_skills": desirable_priority,
        "summary_text": " ".join(summary_parts),
    }
