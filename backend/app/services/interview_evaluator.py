"""AI Interview Practice Answer Evaluator with structured quality scoring and guidance."""

import re
from typing import Any, Dict, List, Optional

from app.services.embedding_service import embedding_service
from app.services.llm_client import LLMClient

DISCLAIMER = (
    "AI-generated guidance for interview practice only — not an official employer assessment or hiring prediction."
)


def evaluate_practice_answer(
    question_text: str,
    question_type: str,
    key_points: List[str],
    sample_answer: str,
    user_answer: str,
    llm_provider: Optional[str] = None,
) -> Dict[str, Any]:
    """Evaluate a candidate's practice answer and return structured scores, strengths, and improvements."""
    client = LLMClient(llm_provider)
    if client.resolve_provider() != "heuristic":
        system_prompt = (
            "You are a constructive senior interview coach for CareerForge AI. "
            "Evaluate the candidate's practice answer honestly against the question and key points. "
            "Return JSON with keys: quality_score (0-100), relevance_score (0-100), clarity_score (0-100), "
            "depth_score (0-100), strengths (list of 2-4 strings), improvements (list of 2-4 strings), "
            "suggested_revision (string)."
        )
        user_prompt = (
            f"Question ({question_type}): {question_text}\n"
            f"Expected Key Points: {key_points}\n"
            f"Reference Sample Answer: {sample_answer}\n"
            f"Candidate's Answer:\n{user_answer}"
        )
        llm_out = client.generate_json(system_prompt, user_prompt)
        if llm_out and "quality_score" in llm_out:
            return {
                "quality_score": round(min(100.0, max(0.0, float(llm_out["quality_score"]))), 1),
                "relevance_score": round(min(100.0, max(0.0, float(llm_out.get("relevance_score", llm_out["quality_score"])))), 1),
                "clarity_score": round(min(100.0, max(0.0, float(llm_out.get("clarity_score", llm_out["quality_score"])))), 1),
                "depth_score": round(min(100.0, max(0.0, float(llm_out.get("depth_score", llm_out["quality_score"])))), 1),
                "strengths": [str(s) for s in (llm_out.get("strengths") or [])][:5] or ["Clear attempt addressing the prompt."],
                "improvements": [str(s) for s in (llm_out.get("improvements") or [])][:5] or ["Add more concrete examples and outcomes."],
                "suggested_revision": str(llm_out.get("suggested_revision", sample_answer)),
                "disclaimer": DISCLAIMER,
            }

    # Deterministic semantic + structural evaluation fallback
    words = re.findall(r"\b\w+\b", user_answer)
    word_count = len(words)
    sentences = [s.strip() for s in re.split(r"[.!?]+", user_answer) if len(s.strip()) > 3]

    sem_to_sample = embedding_service.similarity(user_answer, sample_answer + " " + " ".join(key_points))
    sem_to_question = embedding_service.similarity(user_answer, question_text)

    relevance_score = round(min(100.0, max(25.0, (0.55 * sem_to_sample + 0.45 * sem_to_question) * 145.0)), 1)

    # Clarity: structure, sentence count, length balance
    if 60 <= word_count <= 260 and len(sentences) >= 3:
        clarity_score = 84.0
    elif 30 <= word_count < 60:
        clarity_score = 68.0
    elif word_count < 30:
        clarity_score = 45.0
    else:
        clarity_score = 74.0

    # Depth: key point coverage, technical/STAR markers, numbers/outcomes
    kp_hits = 0
    for kp in key_points:
        if embedding_service.similarity(user_answer, kp) >= 0.30:
            kp_hits += 1
    kp_ratio = (kp_hits / len(key_points)) if key_points else 0.5

    has_outcome = bool(re.search(r"\b(result|impact|improved|reduced|increased|shipped|learned|outcome|%|\d+)\b", user_answer, re.I))
    has_action = bool(re.search(r"\b(i built|i designed|i led|i implemented|i debugged|i tested|because|trade-?off)\b", user_answer, re.I))
    depth_raw = 35.0 + kp_ratio * 40.0 + (12.0 if has_outcome else 0.0) + (13.0 if has_action else 0.0)
    depth_score = round(min(100.0, max(20.0, depth_raw)), 1)

    quality_score = round(0.40 * relevance_score + 0.30 * clarity_score + 0.30 * depth_score, 1)

    strengths: List[str] = []
    improvements: List[str] = []

    if relevance_score >= 65:
        strengths.append("Directly addresses the core intent of the interview question.")
    else:
        improvements.append("Align your explanation more closely with the specific question and role requirements.")

    if word_count >= 50:
        strengths.append(f"Provides substantive detail ({word_count} words across {max(1, len(sentences))} statements).")
    else:
        improvements.append("Expand your answer (aim for 75–180 words) with concrete architecture or project specifics.")

    if has_action:
        strengths.append("Uses clear first-person ownership and concrete engineering actions.")
    else:
        improvements.append("Highlight your individual ownership ('I designed/implemented/resolved...') rather than passive phrasing.")

    if has_outcome:
        strengths.append("Includes outcomes or measurable impact indicators.")
    else:
        improvements.append("Close with a clear result or measurable impact (e.g., latency, reliability, or delivery outcome).")

    if question_type == "behavioral":
        star_signals = sum(
            1
            for kw in ["situation", "task", "action", "result", "when", "decided", "outcome"]
            if kw in user_answer.lower()
        )
        if star_signals < 2:
            improvements.append("Structure behavioral responses explicitly with the STAR framework (Situation, Task, Action, Result).")
    elif key_points and kp_hits < len(key_points):
        improvements.append(
            f"Cover additional technical checkpoints such as: {key_points[min(kp_hits, len(key_points) - 1)]}."
        )

    if not strengths:
        strengths.append("Demonstrates willingness to tackle the prompt concisely.")

    suggested_revision = (
        f"Recommended Refinement Structure:\n"
        f"- Context / Framing: State the exact scenario or technical constraint in 1–2 sentences.\n"
        f"- Core Action / Architecture: Detail the specific engineering steps or trade-offs you chose.\n"
        f"- Verified Outcome: Conclude with the measurable result and a brief takeaway.\n\n"
        f"Reference Guide:\n{sample_answer}"
    )

    return {
        "quality_score": quality_score,
        "relevance_score": relevance_score,
        "clarity_score": clarity_score,
        "depth_score": depth_score,
        "strengths": strengths,
        "improvements": improvements,
        "suggested_revision": suggested_revision,
        "disclaimer": DISCLAIMER,
    }
