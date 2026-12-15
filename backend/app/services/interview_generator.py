"""Personalized AI Interview Question Generator (Technical & Behavioral with STAR guidance)."""

from typing import Any, Dict, List, Optional

from app.services.llm_client import LLMClient
from app.services.matching_engine import SkillEvaluation


def _build_technical_template(skill: str, job_title: str, status: str, difficulty: str) -> Dict[str, Any]:
    if status == "missing":
        question = (
            f"This {job_title} role emphasizes {skill}. Even if it hasn't been your primary tool yet, "
            f"how would you design and validate a production-ready component using {skill}, and what trade-offs would you evaluate?"
        )
        why_asked = (
            f"Evaluates foundational conceptual readiness and learning agility around {skill}, "
            f"which is a key gap identified between your resume and the job description."
        )
    else:
        question = (
            f"Walk through a real project where you used {skill}. What architectural decisions, performance bottlenecks, "
            f"or edge cases did you handle, and how would you scale it for {job_title}?"
        )
        why_asked = (
            f"Verifies hands-on depth in {skill} beyond surface-level familiarity and tests production engineering judgment."
        )

    return {
        "question_type": "technical",
        "category": f"{skill} / Technical Depth",
        "difficulty": difficulty,
        "question": question,
        "why_asked": why_asked,
        "sample_answer": (
            f"Start by framing the exact problem context and why {skill} was selected over alternatives. "
            f"Detail the concrete architecture (data flow, state/storage boundaries, error handling, and validation), "
            f"explain one non-trivial bottleneck (e.g., query latency, concurrency, or memory usage) and how you resolved it, "
            f"and close with measurable reliability or performance outcomes plus how you tested it."
        ),
        "key_points": [
            f"Clear explanation of core {skill} concepts and trade-offs",
            "Concrete architecture, data flow, and failure-mode handling",
            "Testing, observability, and performance considerations",
            "Honest distinction between hands-on experience and conceptual knowledge",
        ],
        "common_mistakes": [
            "Giving textbook definitions without tying them to a practical scenario",
            "Ignoring edge cases, error handling, or security implications",
            f"Overclaiming production mastery of {skill} if experience is limited",
        ],
        "follow_up_questions": [
            f"How would you test and monitor this {skill} implementation in production?",
            f"What alternative to {skill} would you consider if requirements doubled in scale?",
        ],
    }


def _build_behavioral_templates(job_title: str, matched_skills: List[str]) -> List[Dict[str, Any]]:
    primary_skill = matched_skills[0] if matched_skills else "your primary technical stack"
    return [
        {
            "question_type": "behavioral",
            "category": "Problem-Solving & Ownership",
            "difficulty": "Medium",
            "question": (
                f"Tell me about a challenging technical blocker you encountered while delivering a project using {primary_skill}. "
                f"How did you diagnose it and ensure the team met its commitment?"
            ),
            "why_asked": "Assesses debugging rigor, ownership under pressure, and structured decision-making.",
            "sample_answer": (
                "Situation: During a release cycle, an integration bottleneck threatened our milestone. "
                "Task: I took ownership of isolating the root cause and proposing a safe fix. "
                "Action: I reproduced the issue locally, added targeted logging to narrow down the failing component, "
                "aligned with teammates on a backward-compatible patch, and wrote regression tests. "
                "Result: We shipped on schedule and prevented repeat regressions through automated checks."
            ),
            "key_points": [
                "Situation & Task concisely framed in 2-3 sentences",
                "Specific personal Actions you took (use 'I', not just 'we')",
                "Measurable or observable Result and lesson learned",
            ],
            "common_mistakes": [
                "Spending 80% of the answer on background context instead of your actions",
                "Blaming teammates without explaining constructive resolution",
            ],
            "follow_up_questions": [
                "What would you do differently if you faced that same situation today?",
                "How did you communicate the risk to stakeholders?",
            ],
        },
        {
            "question_type": "behavioral",
            "category": "Teamwork & Conflict Resolution",
            "difficulty": "Medium",
            "question": (
                f"Describe a time you disagreed with a teammate or stakeholder on a technical or product decision "
                f"relevant to a {job_title} workflow. How did you reach alignment?"
            ),
            "why_asked": "Tests emotional intelligence, evidence-based persuasion, and collaborative maturity.",
            "sample_answer": (
                "Situation: Our team debated between two implementation approaches with different maintenance trade-offs. "
                "Task: We needed an objective decision before sprint freeze. "
                "Action: I documented both options in a short comparison matrix covering latency, complexity, and delivery time, "
                "listened carefully to the other engineer's reliability concerns, and ran a quick prototype benchmark. "
                "Result: The team agreed on a hybrid approach that addressed reliability while keeping delivery lean."
            ),
            "key_points": [
                "Respectful listening and empathy for the opposing viewpoint",
                "Data- or prototype-driven resolution rather than ego",
                "Positive long-term relationship and team outcome",
            ],
            "common_mistakes": [
                "Framing the story as 'I proved them wrong'",
                "Giving a vague hypothetical instead of a real past example",
            ],
            "follow_up_questions": [
                "What if data had favored the other approach?",
                "How do you handle disagreements when time is severely constrained?",
            ],
        },
        {
            "question_type": "behavioral",
            "category": "Adaptability & Fast Learning",
            "difficulty": "Easy",
            "question": (
                "Tell me about a time you had to quickly learn a new technology or domain requirement with tight deadlines. "
                "What was your learning strategy?"
            ),
            "why_asked": "Measures self-directed learning speed and ability to ramp up on missing job skills.",
            "sample_answer": (
                "Situation: A project required integrating a tool I had not previously used in production. "
                "Task: Deliver a working, tested integration within one sprint. "
                "Action: I read the official quickstart, built a minimal isolated spike to verify assumptions, "
                "reviewed edge cases with a mentor/docs, and added integration tests before merging. "
                "Result: Delivered the feature cleanly and documented the setup for the rest of the team."
            ),
            "key_points": [
                "Structured ramp-up strategy (docs, spike/prototype, feedback)",
                "Verification through testing before productionizing",
                "Knowledge sharing with the broader team",
            ],
            "common_mistakes": [
                "Saying 'I just Googled it' without showing structured engineering verification",
                "Skipping how you ensured quality while moving fast",
            ],
            "follow_up_questions": [
                "How do you validate that what you learned quickly follows best practices?",
            ],
        },
        {
            "question_type": "behavioral",
            "category": "Leadership & Communication",
            "difficulty": "Hard",
            "question": (
                "Describe a project where you took initiative beyond your assigned tasks to improve system quality, "
                "team velocity, or user experience."
            ),
            "why_asked": "Identifies proactive ownership, leadership potential, and cross-functional communication.",
            "sample_answer": (
                "Situation: I noticed recurring manual setup friction and inconsistent error handling across modules. "
                "Task: Reduce onboarding friction and improve reliability without disrupting feature delivery. "
                "Action: I drafted a concise proposal, got buy-in during sprint planning, automated the setup script, "
                "and walked the team through it in a 15-minute demo. "
                "Result: New contributors onboarded significantly faster and recurring bugs dropped."
            ),
            "key_points": [
                "Proactive identification of an unaddressed pain point",
                "Stakeholder buy-in and clear communication",
                "Tangible team-wide impact",
            ],
            "common_mistakes": [
                "Making major unapproved changes in isolation without team alignment",
                "Failing to connect technical effort to user or team value",
            ],
            "follow_up_questions": [
                "How did you prioritize this initiative alongside your core deliverables?",
            ],
        },
    ]


def generate_interview_questions(
    resume_structured: Dict[str, Any],
    jd_structured: Dict[str, Any],
    skill_evaluations: List[SkillEvaluation],
    question_type: str = "all",
    count: int = 10,
    llm_provider: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Generate personalized technical & behavioral interview questions with STAR/technical answers."""
    job_title = jd_structured.get("title") or "Software Engineer"
    matched = [e.skill_name for e in skill_evaluations if e.match_status == "matched"]
    partial = [e.skill_name for e in skill_evaluations if e.match_status == "partial"]
    missing = [e.skill_name for e in skill_evaluations if e.match_status == "missing"]

    client = LLMClient(llm_provider)
    if client.resolve_provider() != "heuristic":
        system_prompt = (
            "You are a senior technical interviewer for CareerForge AI. "
            "Generate personalized interview questions tailored to the candidate's resume and target job. "
            "For behavioral questions, use the STAR method in sample_answer. "
            "Return JSON: {\"questions\": [{\"question_type\": \"technical|behavioral\", \"category\": \"...\", "
            "\"difficulty\": \"Easy|Medium|Hard\", \"question\": \"...\", \"why_asked\": \"...\", "
            "\"sample_answer\": \"...\", \"key_points\": [...], \"common_mistakes\": [...], \"follow_up_questions\": [...]}]}"
        )
        user_prompt = (
            f"Target Role: {job_title}\n"
            f"Requested type: {question_type}, Total count: {count}\n"
            f"Matched Skills: {matched}\n"
            f"Partial Skills: {partial}\n"
            f"Missing Skills: {missing}\n"
            f"Candidate Experience Bullets: {resume_structured.get('experience_bullets', [])[:5]}\n"
            f"Candidate Projects: {resume_structured.get('project_bullets', [])[:4]}\n"
            f"JD Responsibilities: {jd_structured.get('responsibilities', [])[:6]}"
        )
        llm_out = client.generate_json(system_prompt, user_prompt)
        if llm_out and isinstance(llm_out.get("questions"), list) and llm_out["questions"]:
            parsed: List[Dict[str, Any]] = []
            for q in llm_out["questions"][:count]:
                if isinstance(q, dict) and q.get("question"):
                    parsed.append(
                        {
                            "question_type": q.get("question_type", "technical") if q.get("question_type") in {"technical", "behavioral"} else "technical",
                            "category": str(q.get("category", "General"))[:75],
                            "difficulty": q.get("difficulty", "Medium") if q.get("difficulty") in {"Easy", "Medium", "Hard"} else "Medium",
                            "question": str(q["question"]),
                            "why_asked": str(q.get("why_asked", "Assesses role readiness.")),
                            "sample_answer": str(q.get("sample_answer", "")),
                            "key_points": [str(x) for x in (q.get("key_points") or [])][:6],
                            "common_mistakes": [str(x) for x in (q.get("common_mistakes") or [])][:5],
                            "follow_up_questions": [str(x) for x in (q.get("follow_up_questions") or [])][:4],
                        }
                    )
            if parsed:
                return parsed

    # Rich personalized deterministic fallback
    tech_questions: List[Dict[str, Any]] = []
    difficulties = ["Easy", "Medium", "Hard"]

    skill_pool: List[tuple[str, str]] = (
        [(s, "matched") for s in matched[:3]]
        + [(s, "partial") for s in partial[:2]]
        + [(s, "missing") for s in missing[:2]]
    )
    if not skill_pool:
        skill_pool = [("Core Software Architecture", "matched"), ("Database Design", "matched")]

    for idx, (skill, status) in enumerate(skill_pool):
        tech_questions.append(_build_technical_template(skill, job_title, status, difficulties[idx % 3]))

    # Add DSA + System Design questions tailored to target role
    tech_questions.append(
        {
            "question_type": "technical",
            "category": "Data Structures & Algorithms",
            "difficulty": "Medium",
            "question": (
                f"Suppose your {job_title} service needs to deduplicate and rank top-K matching records in real time. "
                f"Which data structures would you choose, and what are the time and space complexities?"
            ),
            "why_asked": "Tests practical algorithmic reasoning, complexity analysis, and memory-vs-speed trade-offs.",
            "sample_answer": (
                "Use a hash map for O(1) average-case deduplication/lookup combined with a min-heap of size K "
                "to maintain the top-K items in O(N log K) time and O(N) space for the map plus O(K) for the heap. "
                "Explain how you'd handle ties, streaming updates, and bounded memory via LRU eviction if needed."
            ),
            "key_points": [
                "Hash map + min-heap / priority queue combination",
                "Accurate O(N log K) time and O(N + K) space complexity",
                "Handling streaming data, tie-breaking, and memory limits",
            ],
            "common_mistakes": [
                "Sorting the entire dataset repeatedly in O(N log N) on every update",
                "Forgetting space complexity or collision/hash edge cases",
            ],
            "follow_up_questions": [
                "How would you distribute this top-K computation across multiple worker nodes?",
            ],
        }
    )

    tech_questions.append(
        {
            "question_type": "technical",
            "category": "System Design & Reliability",
            "difficulty": "Hard",
            "question": (
                f"Design the backend architecture for a high-traffic feature relevant to {job_title} "
                f"(including API layer, database schema, caching, and failure recovery)."
            ),
            "why_asked": "Evaluates end-to-end architecture thinking, bottleneck awareness, and operational maturity.",
            "sample_answer": (
                "Clarify scale requirements (QPS, latency SLA, read/write ratio). Propose stateless API services behind a load balancer, "
                "relational storage with proper indexes for transactional integrity, Redis caching for hot reads, "
                "async background queues for heavy processing, and structured health checks + retries with idempotency keys."
            ),
            "key_points": [
                "Clarifying functional & non-functional requirements first",
                "Database indexing, caching strategy, and async decoupling",
                "Rate limiting, observability, and graceful degradation",
            ],
            "common_mistakes": [
                "Jumping straight into microservices without justifying complexity",
                "Ignoring database bottlenecks, caching invalidation, or single points of failure",
            ],
            "follow_up_questions": [
                "How would you handle cache invalidation when underlying records change?",
            ],
        }
    )

    behavioral_questions = _build_behavioral_templates(job_title, matched)

    if question_type == "technical":
        return tech_questions[:count]
    if question_type == "behavioral":
        return behavioral_questions[:count]

    # Interleave technical and behavioral proportionally
    combined: List[Dict[str, Any]] = []
    tech_target = max(1, int(count * 0.6))
    combined.extend(tech_questions[:tech_target])
    combined.extend(behavioral_questions[: count - len(combined)])
    if len(combined) < count:
        combined.extend(tech_questions[tech_target : tech_target + (count - len(combined))])
    return combined[:count]
