"""Explainable semantic resume-to-job matching engine with configurable weights."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from app.core.config import settings
from app.services.embedding_service import embedding_service
from app.services.skill_extractor import ExtractedSkillItem

# Domain-level related skills for semantic partial credit when exact skill is absent
RELATED_SKILLS_MAP: Dict[str, List[str]] = {
    "PostgreSQL": ["MySQL", "SQLite", "SQL", "SQLAlchemy"],
    "MySQL": ["PostgreSQL", "SQLite", "SQL"],
    "FastAPI": ["Flask", "Django", "REST APIs", "Python"],
    "Django": ["FastAPI", "Flask", "Python", "REST APIs"],
    "Flask": ["FastAPI", "Django", "Python", "REST APIs"],
    "React": ["Next.js", "Vue.js", "Angular", "TypeScript", "JavaScript"],
    "Next.js": ["React", "TypeScript", "JavaScript"],
    "TypeScript": ["JavaScript"],
    "JavaScript": ["TypeScript"],
    "AWS": ["Google Cloud Platform", "Microsoft Azure", "Docker"],
    "Google Cloud Platform": ["AWS", "Microsoft Azure", "Docker"],
    "Microsoft Azure": ["AWS", "Google Cloud Platform", "Docker"],
    "Kubernetes": ["Docker", "CI/CD"],
    "Docker": ["Kubernetes", "Linux", "CI/CD"],
    "PyTorch": ["TensorFlow", "Scikit-learn", "Deep Learning", "Machine Learning"],
    "TensorFlow": ["PyTorch", "Scikit-learn", "Deep Learning", "Machine Learning"],
    "Large Language Models": ["Natural Language Processing", "RAG", "Prompt Engineering", "Hugging Face"],
    "RAG": ["Large Language Models", "Sentence Transformers", "Natural Language Processing"],
    "Sentence Transformers": ["Natural Language Processing", "Hugging Face", "RAG"],
    "CI/CD": ["Git", "Docker", "Kubernetes"],
    "Tailwind CSS": ["CSS3", "HTML5"],
    "MongoDB": ["PostgreSQL", "DynamoDB", "Elasticsearch"],
    "Master's Degree": ["Bachelor's Degree"],
}


@dataclass
class SkillEvaluation:
    skill_name: str
    category: str
    importance: str
    match_status: str  # matched | partial | missing
    similarity_score: float
    resume_evidence: Optional[str]
    job_requirement: Optional[str]
    suggested_improvement: str
    priority: str  # high | medium | low


def normalize_weights(raw_weights: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    base = dict(settings.default_weights)
    if raw_weights:
        for key in base:
            if key in raw_weights and raw_weights[key] is not None:
                base[key] = max(0.0, float(raw_weights[key]))
    total = sum(base.values())
    if total <= 0:
        return dict(settings.default_weights)
    return {k: round(v / total, 4) for k, v in base.items()}


def _evaluate_skills(
    resume_skills: List[ExtractedSkillItem],
    jd_skills: List[ExtractedSkillItem],
    resume_chunks: List[str],
) -> List[SkillEvaluation]:
    """Evaluate every JD skill against extracted resume skills and semantic resume chunks."""
    if not jd_skills:
        return []

    resume_skill_map = {s.normalized_name: s for s in resume_skills}
    resume_skill_names = [s.skill_name for s in resume_skills]
    jd_skill_names = [s.skill_name for s in jd_skills]

    # Precompute semantic similarity matrices
    skill_sim_matrix = (
        embedding_service.pairwise_similarity(jd_skill_names, resume_skill_names)
        if resume_skill_names
        else np.zeros((len(jd_skill_names), 0), dtype=np.float32)
    )
    chunk_sim_matrix = (
        embedding_service.pairwise_similarity(jd_skill_names, resume_chunks)
        if resume_chunks
        else np.zeros((len(jd_skill_names), 0), dtype=np.float32)
    )

    evaluations: List[SkillEvaluation] = []
    for idx, jd_skill in enumerate(jd_skills):
        norm = jd_skill.normalized_name
        exact = resume_skill_map.get(norm)
        if exact:
            priority = "low"
            evaluations.append(
                SkillEvaluation(
                    skill_name=jd_skill.skill_name,
                    category=jd_skill.category,
                    importance=jd_skill.importance,
                    match_status="matched",
                    similarity_score=1.0,
                    resume_evidence=exact.evidence,
                    job_requirement=jd_skill.evidence,
                    suggested_improvement=f"Demonstrated in resume; emphasize measurable impact using {jd_skill.skill_name}.",
                    priority=priority,
                )
            )
            continue

        # Check related skill equivalence + semantic embedding similarity
        related_candidates = [r.lower() for r in RELATED_SKILLS_MAP.get(jd_skill.skill_name, [])]
        best_related: Optional[ExtractedSkillItem] = None
        for rel_norm in related_candidates:
            if rel_norm in resume_skill_map:
                best_related = resume_skill_map[rel_norm]
                break

        best_sem_skill_score = 0.0
        best_sem_skill: Optional[ExtractedSkillItem] = None
        if skill_sim_matrix.shape[1] > 0:
            best_col = int(np.argmax(skill_sim_matrix[idx]))
            best_sem_skill_score = float(skill_sim_matrix[idx, best_col])
            best_sem_skill = resume_skills[best_col]

        best_chunk_score = 0.0
        best_chunk_text: Optional[str] = None
        if chunk_sim_matrix.shape[1] > 0:
            best_c = int(np.argmax(chunk_sim_matrix[idx]))
            best_chunk_score = float(chunk_sim_matrix[idx, best_c])
            best_chunk_text = resume_chunks[best_c]

        if best_related is not None:
            sim_score = max(0.68, round(min(0.85, best_sem_skill_score + 0.35), 2))
            evaluations.append(
                SkillEvaluation(
                    skill_name=jd_skill.skill_name,
                    category=jd_skill.category,
                    importance=jd_skill.importance,
                    match_status="partial",
                    similarity_score=sim_score,
                    resume_evidence=f"Related skill '{best_related.skill_name}': {best_related.evidence}",
                    job_requirement=jd_skill.evidence,
                    suggested_improvement=(
                        f"You have experience with related technology {best_related.skill_name}. "
                        f"Bridge this gap by building a focused project or highlighting transferable patterns for {jd_skill.skill_name}."
                    ),
                    priority="medium" if jd_skill.importance == "required" else "low",
                )
            )
        elif best_sem_skill is not None and best_sem_skill_score >= 0.62:
            evaluations.append(
                SkillEvaluation(
                    skill_name=jd_skill.skill_name,
                    category=jd_skill.category,
                    importance=jd_skill.importance,
                    match_status="partial",
                    similarity_score=round(best_sem_skill_score, 2),
                    resume_evidence=f"Semantically close to '{best_sem_skill.skill_name}': {best_sem_skill.evidence}",
                    job_requirement=jd_skill.evidence,
                    suggested_improvement=(
                        f"Clarify any hands-on exposure to {jd_skill.skill_name} alongside {best_sem_skill.skill_name}, "
                        f"or complete targeted hands-on practice."
                    ),
                    priority="medium" if jd_skill.importance == "required" else "low",
                )
            )
        elif best_chunk_text is not None and best_chunk_score >= 0.48:
            evaluations.append(
                SkillEvaluation(
                    skill_name=jd_skill.skill_name,
                    category=jd_skill.category,
                    importance=jd_skill.importance,
                    match_status="partial",
                    similarity_score=round(best_chunk_score, 2),
                    resume_evidence=f"Contextually related experience: {best_chunk_text[:180]}",
                    job_requirement=jd_skill.evidence,
                    suggested_improvement=(
                        f"Your resume mentions adjacent work, but lacks explicit evidence of {jd_skill.skill_name}. "
                        f"Only add {jd_skill.skill_name} if you have genuinely used it; otherwise upskill via documentation and a sample build."
                    ),
                    priority="high" if jd_skill.importance == "required" else "medium",
                )
            )
        else:
            priority = "high" if jd_skill.importance == "required" else "medium"
            evaluations.append(
                SkillEvaluation(
                    skill_name=jd_skill.skill_name,
                    category=jd_skill.category,
                    importance=jd_skill.importance,
                    match_status="missing",
                    similarity_score=round(max(best_sem_skill_score, best_chunk_score), 2),
                    resume_evidence=None,
                    job_requirement=jd_skill.evidence,
                    suggested_improvement=(
                        f"Not found in resume. Gain practical experience in {jd_skill.skill_name} before claiming it on your resume."
                    ),
                    priority=priority,
                )
            )

    return evaluations


def _score_skill_subset(evals: List[SkillEvaluation], default_sem: float) -> float:
    if not evals:
        return round(default_sem * 100.0, 1)
    total_weight = 0.0
    earned = 0.0
    for ev in evals:
        imp_w = 1.5 if ev.importance == "required" else 0.85
        total_weight += imp_w
        if ev.match_status == "matched":
            earned += imp_w * 1.0
        elif ev.match_status == "partial":
            earned += imp_w * max(0.45, min(0.80, ev.similarity_score))
    return round((earned / total_weight) * 100.0, 1) if total_weight > 0 else 0.0


def _score_experience(
    resume_structured: Dict[str, Any],
    jd_structured: Dict[str, Any],
    resume_text: str,
    jd_text: str,
) -> Tuple[float, str]:
    cand_years = float(resume_structured.get("estimated_years_experience") or 0.0)
    req_years = jd_structured.get("min_years_experience")

    exp_bullets = resume_structured.get("experience_bullets") or []
    proj_bullets = resume_structured.get("project_bullets") or []
    exp_text = "\n".join(exp_bullets + proj_bullets) or resume_structured.get("experience_raw") or resume_text
    req_lines = jd_structured.get("technical_requirements") or jd_structured.get("responsibilities") or [jd_text]

    sim_mat = embedding_service.pairwise_similarity([exp_text], req_lines)
    sem_exp = float(np.mean(sim_mat)) if sim_mat.size > 0 else 0.0
    # Calibrate cosine similarity (typically 0.15-0.75) to 0-100 scale cleanly
    sem_score = min(100.0, max(10.0, sem_exp * 135.0))

    if req_years and req_years > 0:
        ratio = min(1.0, cand_years / float(req_years))
        years_score = ratio * 100.0
        combined = 0.45 * years_score + 0.55 * sem_score
        detail = (
            f"Estimated {cand_years:.1f} yrs resume experience vs {float(req_years):.1f}+ yrs requested "
            f"(years alignment {years_score:.0f}%, semantic relevance {sem_score:.0f}%)."
        )
    else:
        combined = sem_score
        detail = (
            f"JD does not specify minimum years; scored via semantic similarity of experience & projects "
            f"({sem_score:.0f}%)."
        )
    return round(min(100.0, max(0.0, combined)), 1), detail


def _score_education(
    resume_structured: Dict[str, Any],
    jd_structured: Dict[str, Any],
    skill_evals: List[SkillEvaluation],
) -> Tuple[float, str]:
    qual_evals = [e for e in skill_evals if e.category == "qualification"]
    edu_text = (
        (resume_structured.get("education_raw") or "")
        + "\n"
        + (resume_structured.get("certifications_raw") or "")
    ).strip()
    jd_quals = jd_structured.get("qualifications") or []

    if qual_evals:
        score = _score_skill_subset(qual_evals, 0.5)
        detail = f"Matched {sum(1 for e in qual_evals if e.match_status == 'matched')}/{len(qual_evals)} extracted qualifications."
        return score, detail

    if jd_quals and edu_text:
        sim = float(np.max(embedding_service.pairwise_similarity([edu_text], jd_quals)))
        score = round(min(100.0, max(35.0, sim * 145.0)), 1)
        detail = f"Education & certifications semantic alignment with JD qualifications: {score:.0f}%."
        return score, detail

    if edu_text:
        return 80.0, "Resume includes structured education details; JD lists no strict degree barrier."
    return 40.0, "No explicit education section detected in resume."


def _score_responsibilities(
    resume_structured: Dict[str, Any],
    jd_structured: Dict[str, Any],
    resume_text: str,
) -> Tuple[float, str]:
    responsibilities = jd_structured.get("responsibilities") or []
    resume_items = (
        (resume_structured.get("experience_bullets") or [])
        + (resume_structured.get("project_bullets") or [])
    )
    if not resume_items:
        resume_items = [line.strip() for line in resume_text.split("\n") if len(line.strip()) > 30][:15]

    if not responsibilities or not resume_items:
        doc_sim = embedding_service.similarity(resume_text, " ".join(responsibilities) or resume_text)
        score = round(min(100.0, max(15.0, doc_sim * 130.0)), 1)
        return score, "Evaluated holistic document alignment against role expectations."

    sim_matrix = embedding_service.pairwise_similarity(responsibilities, resume_items)
    best_per_resp = np.max(sim_matrix, axis=1)
    avg_best = float(np.mean(best_per_resp))
    calibrated = round(min(100.0, max(10.0, avg_best * 140.0)), 1)
    strong_count = int(np.sum(best_per_resp >= 0.45))
    detail = (
        f"{strong_count}/{len(responsibilities)} job responsibilities show strong semantic alignment "
        f"with your experience/project bullet points."
    )
    return calibrated, detail


def run_matching_pipeline(
    resume_text: str,
    resume_structured: Dict[str, Any],
    resume_skills: List[ExtractedSkillItem],
    jd_text: str,
    jd_structured: Dict[str, Any],
    jd_skills: List[ExtractedSkillItem],
    raw_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Execute the full weighted semantic matching pipeline and return explainable results."""
    weights = normalize_weights(raw_weights)

    resume_chunks = (
        (resume_structured.get("experience_bullets") or [])
        + (resume_structured.get("project_bullets") or [])
        + [s for s in [resume_structured.get("summary", "")] if s]
    )
    if not resume_chunks:
        resume_chunks = [line.strip() for line in resume_text.split("\n") if len(line.strip()) > 20][:25]

    skill_evals = _evaluate_skills(resume_skills, jd_skills, resume_chunks)

    doc_sim = embedding_service.similarity(resume_text, jd_text)

    tech_evals = [e for e in skill_evals if e.category == "technical"]
    tech_score = _score_skill_subset(tech_evals, doc_sim)

    exp_score, exp_detail = _score_experience(resume_structured, jd_structured, resume_text, jd_text)
    edu_score, edu_detail = _score_education(resume_structured, jd_structured, skill_evals)
    resp_score, resp_detail = _score_responsibilities(resume_structured, jd_structured, resume_text)

    keyword_evals = [e for e in skill_evals if e.category in {"tool", "soft"}]
    if keyword_evals:
        kw_skill_score = _score_skill_subset(keyword_evals, doc_sim)
        keywords_score = round(0.70 * kw_skill_score + 0.30 * min(100.0, doc_sim * 135.0), 1)
    else:
        keywords_score = round(min(100.0, max(15.0, doc_sim * 135.0)), 1)

    overall_score = round(
        tech_score * weights["technical_skills"]
        + exp_score * weights["experience"]
        + edu_score * weights["education"]
        + resp_score * weights["responsibilities"]
        + keywords_score * weights["keywords"],
        1,
    )

    matched_tech = sum(1 for e in tech_evals if e.match_status == "matched")
    partial_tech = sum(1 for e in tech_evals if e.match_status == "partial")

    score_breakdown = {
        "disclaimer": (
            "This score is an estimated resume-to-job compatibility measure derived from semantic and "
            "structured skill matching, not a prediction or probability of hiring."
        ),
        "embedding_engine": embedding_service.provider_name,
        "document_semantic_similarity": round(doc_sim * 100.0, 1),
        "components": {
            "technical_skills": {
                "score": tech_score,
                "weight": weights["technical_skills"],
                "weighted_contribution": round(tech_score * weights["technical_skills"], 2),
                "explanation": (
                    f"{matched_tech} exact and {partial_tech} partial matches out of "
                    f"{len(tech_evals)} technical requirements."
                    if tech_evals
                    else "Scored via overall technical semantic similarity."
                ),
            },
            "experience": {
                "score": exp_score,
                "weight": weights["experience"],
                "weighted_contribution": round(exp_score * weights["experience"], 2),
                "explanation": exp_detail,
            },
            "education": {
                "score": edu_score,
                "weight": weights["education"],
                "weighted_contribution": round(edu_score * weights["education"], 2),
                "explanation": edu_detail,
            },
            "responsibilities": {
                "score": resp_score,
                "weight": weights["responsibilities"],
                "weighted_contribution": round(resp_score * weights["responsibilities"], 2),
                "explanation": resp_detail,
            },
            "keywords": {
                "score": keywords_score,
                "weight": weights["keywords"],
                "weighted_contribution": round(keywords_score * weights["keywords"], 2),
                "explanation": (
                    f"Evaluated {len(keyword_evals)} tool/soft-skill keywords and overall JD terminology coverage."
                ),
            },
        },
    }

    return {
        "overall_score": overall_score,
        "technical_skills_score": tech_score,
        "experience_score": exp_score,
        "education_score": edu_score,
        "responsibilities_score": resp_score,
        "keywords_score": keywords_score,
        "weights_used": weights,
        "score_breakdown": score_breakdown,
        "skill_evaluations": skill_evals,
        "matching_engine_version": f"semantic-v1 ({embedding_service.provider_name})",
    }
