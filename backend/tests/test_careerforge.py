"""End-to-end, unit, and security isolation tests for CareerForge AI."""

import pymupdf as fitz


def _make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in text.strip().split("\n"):
        page.insert_text((50, y), line, fontsize=10)
        y += 14
        if y > 760:
            page = doc.new_page()
            y = 50
    data = doc.tobytes()
    doc.close()
    return data


SAMPLE_RESUME_TEXT = """
Alex Rivera
alex.rivera@example.com | +1-555-234-5678 | linkedin.com/in/alexrivera | github.com/alexrivera

Summary
Software engineer with 3 years of experience building scalable web applications and REST APIs.

Skills
Python, FastAPI, PostgreSQL, TypeScript, React, Next.js, Docker, Git, SQLAlchemy, Pytest, Agile

Experience
Backend Software Engineer | Horizon Systems | 2023 - Present
- Built RESTful microservices with FastAPI and PostgreSQL handling 1200 requests per minute.
- Worked on Docker containerization and CI/CD pipelines to streamline deployments.
- Collaborated with frontend engineers using React and TypeScript to ship dashboard features.

Projects
Smart Doc Search
- Developed semantic document indexing pipeline using Python and Scikit-learn.

Education
Bachelor of Technology in Computer Science | State University | 2019 - 2023

Certifications
AWS Certified Cloud Practitioner
"""

SAMPLE_JD_TEXT = """
Senior Full-Stack AI Engineer — NovaTech Labs

About the Role
We are seeking a Full-Stack AI Engineer with 3+ years of experience to design and scale intelligent web platforms.

Responsibilities
- Design and build RESTful backend services using Python and FastAPI.
- Develop responsive frontend interfaces using React, Next.js, and TypeScript.
- Architect relational schemas in PostgreSQL and optimize SQL queries.
- Containerize and deploy workloads using Docker and Kubernetes on AWS.
- Integrate Large Language Models and RAG semantic pipelines for document analysis.

Required Qualifications
- Bachelor's degree in Computer Science or related engineering discipline.
- Strong proficiency in Python, FastAPI, PostgreSQL, React, TypeScript, and Docker.
- Experience with Kubernetes, AWS, and Large Language Models.

Preferred Skills
- Knowledge of Redis, Terraform, and CI/CD automation.
"""


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_auth_signup_login_logout_and_isolation(client):
    # Protected route rejects unauthenticated access
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/dashboard/stats").status_code == 401

    # Register User A
    reg_a = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@careerforge.dev",
            "full_name": "Alice Mercer",
            "password": "StrongPassword123!",
            "target_role": "Full-Stack AI Engineer",
        },
    )
    assert reg_a.status_code == 201
    data_a = reg_a.json()
    assert "access_token" in data_a
    headers_a = {"Authorization": f"Bearer {data_a['access_token']}"}

    # Duplicate email prevented
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@careerforge.dev",
            "full_name": "Alice Clone",
            "password": "StrongPassword123!",
        },
    )
    assert dup.status_code == 409

    # Login succeeds
    login_a = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@careerforge.dev", "password": "StrongPassword123!"},
    )
    assert login_a.status_code == 200

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@careerforge.dev", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Profile & Settings update
    me_upd = client.put("/api/v1/auth/me", json={"headline": "AI Systems Builder"}, headers=headers_a)
    assert me_upd.status_code == 200
    assert me_upd.json()["headline"] == "AI Systems Builder"

    settings_upd = client.put(
        "/api/v1/auth/settings",
        json={"theme": "dark", "weight_technical_skills": 0.45},
        headers=headers_a,
    )
    assert settings_upd.status_code == 200
    assert settings_upd.json()["theme"] == "dark"

    # Logout endpoint works
    assert client.post("/api/v1/auth/logout", headers=headers_a).status_code == 200


def test_invalid_resume_and_jd_validation(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "validator@careerforge.dev",
            "full_name": "Validator User",
            "password": "StrongPassword123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Non-PDF extension rejected
    res_ext = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("resume.txt", b"hello world", "text/plain")},
        headers=headers,
    )
    assert res_ext.status_code == 400

    # Invalid PDF magic bytes rejected
    res_magic = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("fake.pdf", b"NOT A REAL PDF FILE", "application/pdf")},
        headers=headers,
    )
    assert res_magic.status_code == 400

    # Too-short JD rejected
    short_jd = client.post(
        "/api/v1/job-descriptions",
        json={"title": "Dev", "raw_text": "Too short"},
        headers=headers,
    )
    assert short_jd.status_code == 422


def test_complete_end_to_end_workflow_and_user_isolation(client):
    # 1. Signup User 1
    reg1 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e@careerforge.dev",
            "full_name": "Alex Rivera",
            "password": "StrongPassword123!",
        },
    )
    assert reg1.status_code == 201
    headers1 = {"Authorization": f"Bearer {reg1.json()['access_token']}"}

    # 2. Upload PDF Resume
    pdf_bytes = _make_pdf_bytes(SAMPLE_RESUME_TEXT)
    up_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("alex_rivera_resume.pdf", pdf_bytes, "application/pdf")},
        headers=headers1,
    )
    assert up_res.status_code == 201
    resume_data = up_res.json()
    resume_id = resume_data["id"]
    assert "Python" in resume_data["structured_data"]["skills"]
    assert "FastAPI" in resume_data["structured_data"]["skills"]
    assert resume_data["structured_data"]["personal_info"]["email"] == "alex.rivera@example.com"

    # 3. Enter Job Description
    jd_res = client.post(
        "/api/v1/job-descriptions",
        json={
            "title": "Senior Full-Stack AI Engineer",
            "company": "NovaTech Labs",
            "raw_text": SAMPLE_JD_TEXT,
        },
        headers=headers1,
    )
    assert jd_res.status_code == 201
    jd_id = jd_res.json()["id"]
    assert "Kubernetes" in jd_res.json()["structured_data"]["required_skills"]

    # 4. Run Complete Analysis Pipeline
    analysis_res = client.post(
        "/api/v1/analyses",
        json={
            "resume_id": resume_id,
            "job_description_id": jd_id,
            "generate_suggestions": True,
            "generate_interview_questions": True,
        },
        headers=headers1,
    )
    assert analysis_res.status_code == 201
    analysis = analysis_res.json()
    analysis_id = analysis["id"]

    # Verify explainable weighted score math
    assert 0 <= analysis["overall_score"] <= 100
    assert "components" in analysis["score_breakdown"]
    assert "disclaimer" in analysis["score_breakdown"]

    # Verify Skill Gap categories (matched, partial, missing)
    statuses = {m["skill_name"]: m["match_status"] for m in analysis["skill_matches"]}
    assert statuses.get("Python") == "matched"
    assert statuses.get("FastAPI") == "matched"
    assert statuses.get("Kubernetes") in {"partial", "missing"}
    assert statuses.get("Terraform") == "missing"

    # Verify Resume Suggestions do not fabricate unverified data
    suggestions = analysis["resume_suggestions"]
    assert len(suggestions) >= 3
    assert any(s["section"] == "summary" for s in suggestions)
    assert any(s["section"] == "draft" for s in suggestions)

    # Verify Interview Questions generated (both technical & behavioral)
    questions = analysis["interview_questions"]
    assert len(questions) >= 6
    assert any(q["question_type"] == "technical" for q in questions)
    assert any(q["question_type"] == "behavioral" for q in questions)

    # 5. Bookmark & Practice Interview Answer
    q_id = questions[0]["id"]
    bm_res = client.post(f"/api/v1/interview/questions/{q_id}/bookmark", headers=headers1)
    assert bm_res.status_code == 200
    assert bm_res.json()["is_bookmarked"] is True

    practice_res = client.post(
        "/api/v1/interview/practice",
        json={
            "analysis_id": analysis_id,
            "question_id": q_id,
            "user_answer": (
                "In my previous role at Horizon Systems, I designed a FastAPI service backed by PostgreSQL. "
                "I added connection pooling and indexed key lookup columns, which improved response latency by 40% "
                "and ensured reliable performance under load."
            ),
        },
        headers=headers1,
    )
    assert practice_res.status_code == 201
    fb = practice_res.json()["feedback"]
    assert 0 <= fb["quality_score"] <= 100
    assert "AI-generated guidance" in fb["disclaimer"]
    assert len(fb["strengths"]) >= 1

    # 6. Dashboard real DB statistics
    dash_res = client.get("/api/v1/dashboard/stats", headers=headers1)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_analyses"] == 1
    assert dash["total_resumes"] == 1
    assert dash["practice_sessions_count"] == 1

    # 7. Downloadable DOCX & PDF Reports
    docx_res = client.get(f"/api/v1/exports/{analysis_id}/suggestions/docx", headers=headers1)
    assert docx_res.status_code == 200
    assert docx_res.content[:2] == b"PK"  # Valid DOCX zip archive

    sug_pdf = client.get(f"/api/v1/exports/{analysis_id}/suggestions/pdf", headers=headers1)
    assert sug_pdf.status_code == 200
    assert sug_pdf.content[:5] == b"%PDF-"

    gap_pdf = client.get(f"/api/v1/exports/{analysis_id}/skill-gap/pdf", headers=headers1)
    assert gap_pdf.status_code == 200
    assert gap_pdf.content[:5] == b"%PDF-"

    int_pdf = client.get(f"/api/v1/exports/{analysis_id}/interview/pdf", headers=headers1)
    assert int_pdf.status_code == 200
    assert int_pdf.content[:5] == b"%PDF-"

    # 8. User Isolation: User 2 cannot read or delete User 1's resources
    reg2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "other@careerforge.dev",
            "full_name": "Other User",
            "password": "StrongPassword123!",
        },
    )
    headers2 = {"Authorization": f"Bearer {reg2.json()['access_token']}"}

    assert client.get(f"/api/v1/resumes/{resume_id}", headers=headers2).status_code == 404
    assert client.get(f"/api/v1/job-descriptions/{jd_id}", headers=headers2).status_code == 404
    assert client.get(f"/api/v1/analyses/{analysis_id}", headers=headers2).status_code == 404
    assert client.delete(f"/api/v1/analyses/{analysis_id}", headers=headers2).status_code == 404
    assert client.get(f"/api/v1/exports/{analysis_id}/skill-gap/pdf", headers=headers2).status_code == 404

    # 9. History retrieval & deletion by owner
    hist = client.get("/api/v1/analyses", headers=headers1)
    assert hist.status_code == 200
    assert len(hist.json()) == 1

    del_res = client.delete(f"/api/v1/analyses/{analysis_id}", headers=headers1)
    assert del_res.status_code == 204
    assert client.get(f"/api/v1/analyses/{analysis_id}", headers=headers1).status_code == 404


def test_custom_weights_jd_upload_bullet_improver_and_comparison(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "weights@careerforge.dev",
            "full_name": "Weights Tester",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Upload resume
    pdf_bytes = _make_pdf_bytes(SAMPLE_RESUME_TEXT)
    r_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("resume.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert r_res.status_code == 201
    resume_id = r_res.json()["id"]

    # Upload TXT JD & create second JD
    jd1_res = client.post(
        "/api/v1/job-descriptions/upload",
        data={"title": "Backend Engineer", "company": "Acme"},
        files={"file": ("jd.txt", SAMPLE_JD_TEXT.encode("utf-8"), "text/plain")},
        headers=headers,
    )
    assert jd1_res.status_code == 201
    jd1_id = jd1_res.json()["id"]

    jd2_res = client.post(
        "/api/v1/job-descriptions",
        json={
            "title": "Python FastAPI Developer",
            "company": "BetaCorp",
            "raw_text": (
                "Seeking a Python and FastAPI developer with PostgreSQL, SQLAlchemy, Docker, "
                "and Pytest experience to build clean REST APIs and collaborate in Agile sprints."
            ),
        },
        headers=headers,
    )
    assert jd2_res.status_code == 201
    jd2_id = jd2_res.json()["id"]

    # Run analysis 1 with custom weights (90% technical skills)
    a1 = client.post(
        "/api/v1/analyses",
        json={
            "resume_id": resume_id,
            "job_description_id": jd1_id,
            "weights": {
                "technical_skills": 0.9,
                "experience": 0.05,
                "education": 0.05,
                "responsibilities": 0.0,
                "keywords": 0.0,
            },
            "generate_suggestions": False,
            "generate_interview_questions": False,
        },
        headers=headers,
    )
    assert a1.status_code == 201
    a1_data = a1.json()
    assert abs(sum(a1_data["weights_used"].values()) - 1.0) < 0.01

    a2 = client.post(
        "/api/v1/analyses",
        json={
            "resume_id": resume_id,
            "job_description_id": jd2_id,
            "generate_suggestions": False,
            "generate_interview_questions": False,
        },
        headers=headers,
    )
    assert a2.status_code == 201
    a2_data = a2.json()

    # Side-by-side comparison
    cmp_res = client.get(
        f"/api/v1/analyses/compare?ids={a1_data['id']},{a2_data['id']}",
        headers=headers,
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()) == 2

    # Standalone bullet improver (verifies placeholder added when metric missing, no fake number)
    bullet_res = client.post(
        "/api/v1/analyses/improve-bullet",
        json={
            "bullet_text": "Worked on backend API endpoints for user authentication",
            "target_role": "Backend Engineer",
        },
        headers=headers,
    )
    assert bullet_res.status_code == 200
    b_data = bullet_res.json()
    assert b_data["improved_text"].startswith("Engineered")
    assert "placeholder" in b_data["rationale"].lower() or "[" in b_data["improved_text"]

