"""NLP & taxonomy-based skill extraction with canonicalization and evidence capture."""

from dataclasses import dataclass
import re
from typing import Dict, List, Optional, Tuple


@dataclass
class ExtractedSkillItem:
    skill_name: str
    normalized_name: str
    category: str  # technical | tool | soft | qualification
    importance: str  # required | preferred | mentioned
    evidence: str


# Curated skill catalog: canonical_name -> (category, [aliases/patterns])
SKILL_CATALOG: Dict[str, Tuple[str, List[str]]] = {
    # Programming Languages
    "Python": ("technical", ["python", "py3", "python3"]),
    "TypeScript": ("technical", ["typescript", "ts"]),
    "JavaScript": ("technical", ["javascript", "js", "es6", "ecmascript"]),
    "Java": ("technical", ["java"]),
    "C++": ("technical", ["c++", "cpp"]),
    "C#": ("technical", ["c#", "csharp", ".net core", "dotnet"]),
    "Go": ("technical", ["golang", "go language"]),
    "Rust": ("technical", ["rust", "rustlang"]),
    "SQL": ("technical", ["sql", "tsql", "pl/sql", "plsql"]),
    "R": ("technical", ["r programming", "rstudio"]),
    "PHP": ("technical", ["php", "laravel"]),
    "Ruby": ("technical", ["ruby", "ruby on rails", "rails"]),
    "Swift": ("technical", ["swift", "swiftui"]),
    "Kotlin": ("technical", ["kotlin"]),
    "Scala": ("technical", ["scala"]),
    "Bash": ("technical", ["bash", "shell scripting", "zsh", "powershell"]),

    # Frontend & UI
    "React": ("technical", ["react", "react.js", "reactjs"]),
    "Next.js": ("technical", ["next.js", "nextjs"]),
    "Angular": ("technical", ["angular", "angularjs"]),
    "Vue.js": ("technical", ["vue", "vue.js", "vuejs"]),
    "HTML5": ("technical", ["html", "html5"]),
    "CSS3": ("technical", ["css", "css3", "scss", "sass"]),
    "Tailwind CSS": ("technical", ["tailwind", "tailwindcss", "tailwind css"]),
    "Redux": ("technical", ["redux", "redux toolkit"]),
    "GraphQL": ("technical", ["graphql", "apollo"]),

    # Backend & APIs
    "FastAPI": ("technical", ["fastapi"]),
    "Django": ("technical", ["django", "django rest framework", "drf"]),
    "Flask": ("technical", ["flask"]),
    "Node.js": ("technical", ["node.js", "nodejs", "node js"]),
    "Express.js": ("technical", ["express", "express.js", "expressjs"]),
    "Spring Boot": ("technical", ["spring boot", "spring framework", "spring"]),
    "REST APIs": ("technical", ["rest", "restful", "rest api", "rest apis"]),
    "Microservices": ("technical", ["microservices", "microservice architecture"]),
    "gRPC": ("technical", ["grpc"]),
    "WebSockets": ("technical", ["websockets", "websocket", "socket.io"]),
    "System Design": ("technical", ["system design", "distributed systems", "scalability"]),
    "Data Structures & Algorithms": ("technical", ["data structures", "algorithms", "dsa"]),
    "Object-Oriented Programming": ("technical", ["oop", "object-oriented", "object oriented"]),
    "Authentication & JWT": ("technical", ["jwt", "oauth", "oauth2", "oidc", "rbac"]),

    # Databases & Storage
    "PostgreSQL": ("technical", ["postgresql", "postgres"]),
    "MySQL": ("technical", ["mysql", "mariadb"]),
    "MongoDB": ("technical", ["mongodb", "mongo"]),
    "Redis": ("technical", ["redis"]),
    "SQLite": ("technical", ["sqlite"]),
    "Elasticsearch": ("technical", ["elasticsearch", "opensearch"]),
    "DynamoDB": ("technical", ["dynamodb"]),
    "SQLAlchemy": ("technical", ["sqlalchemy"]),
    "Prisma": ("technical", ["prisma"]),
    "Apache Kafka": ("technical", ["kafka", "apache kafka"]),

    # AI, ML & Data Science
    "Machine Learning": ("technical", ["machine learning", "ml"]),
    "Deep Learning": ("technical", ["deep learning", "neural networks", "cnn", "rnn"]),
    "Natural Language Processing": ("technical", ["natural language processing", "nlp"]),
    "Large Language Models": ("technical", ["llm", "llms", "large language models", "generative ai", "genai"]),
    "RAG": ("technical", ["rag", "retrieval-augmented generation", "retrieval augmented generation"]),
    "Prompt Engineering": ("technical", ["prompt engineering"]),
    "PyTorch": ("technical", ["pytorch"]),
    "TensorFlow": ("technical", ["tensorflow", "keras"]),
    "Scikit-learn": ("technical", ["scikit-learn", "sklearn"]),
    "Sentence Transformers": ("technical", ["sentence transformers", "sentence-transformers", "embeddings", "semantic search"]),
    "Hugging Face": ("technical", ["hugging face", "huggingface", "transformers"]),
    "LangChain": ("technical", ["langchain", "langgraph"]),
    "Pandas": ("technical", ["pandas"]),
    "NumPy": ("technical", ["numpy"]),
    "Computer Vision": ("technical", ["computer vision", "opencv", "yolo"]),
    "Data Analysis": ("technical", ["data analysis", "data analytics", "exploratory data analysis"]),
    "Data Visualization": ("technical", ["data visualization", "matplotlib", "seaborn", "plotly", "recharts", "tableau", "power bi"]),

    # Cloud, DevOps & Tools
    "Docker": ("tool", ["docker", "containerization", "dockerfile"]),
    "Kubernetes": ("tool", ["kubernetes", "k8s"]),
    "AWS": ("tool", ["aws", "amazon web services", "ec2", "s3", "lambda"]),
    "Google Cloud Platform": ("tool", ["gcp", "google cloud", "google cloud platform"]),
    "Microsoft Azure": ("tool", ["azure", "microsoft azure"]),
    "CI/CD": ("tool", ["ci/cd", "cicd", "github actions", "gitlab ci", "jenkins", "circleci"]),
    "Terraform": ("tool", ["terraform", "infrastructure as code", "iac"]),
    "Git": ("tool", ["git", "github", "gitlab", "bitbucket"]),
    "Linux": ("tool", ["linux", "ubuntu", "unix"]),
    "Nginx": ("tool", ["nginx"]),
    "Pytest": ("tool", ["pytest", "unittest", "unit testing"]),
    "Jest": ("tool", ["jest", "vitest", "playwright", "cypress"]),
    "Postman": ("tool", ["postman", "swagger", "openapi"]),
    "Jira": ("tool", ["jira", "confluence", "linear"]),
    "Figma": ("tool", ["figma"]),
    "PyMuPDF": ("tool", ["pymupdf", "fitz", "pdf parsing"]),
    "Alembic": ("tool", ["alembic"]),

    # Soft Skills & Methodologies
    "Agile / Scrum": ("soft", ["agile", "scrum", "kanban", "sprint planning"]),
    "Communication": ("soft", ["communication", "written communication", "verbal communication", "presentations"]),
    "Teamwork & Collaboration": ("soft", ["teamwork", "collaboration", "cross-functional", "collaborated"]),
    "Leadership": ("soft", ["leadership", "led a team", "mentoring", "mentored", "tech lead"]),
    "Problem Solving": ("soft", ["problem solving", "problem-solving", "troubleshooting", "debugging"]),
    "Project Management": ("soft", ["project management", "ownership", "stakeholder management", "roadmap"]),
    "Adaptability": ("soft", ["adaptability", "fast learner", "self-starter"]),
    "Code Review": ("soft", ["code review", "code reviews", "peer review"]),

    # Qualifications
    "Bachelor's Degree": ("qualification", ["bachelor", "b.tech", "b.e.", "b.sc", "b.s.", "bs in", "ba in", "undergraduate"]),
    "Master's Degree": ("qualification", ["master", "m.tech", "m.sc", "m.s.", "ms in", "mba"]),
    "Ph.D.": ("qualification", ["ph.d", "phd", "doctorate"]),
    "Cloud Certification": ("qualification", ["aws certified", "azure certified", "google cloud certified", "certified kubernetes"]),
}

# Skills whose short aliases could collide if matched loosely without exact casing or word boundaries
CASE_SENSITIVE_OR_STRICT = {"ts", "js", "ml", "r", "go", "c#", "c++"}


def normalize_skill_name(raw_name: str) -> str:
    lowered = raw_name.strip().lower()
    for canonical, (_, aliases) in SKILL_CATALOG.items():
        if lowered == canonical.lower() or lowered in aliases:
            return canonical
    return raw_name.strip()


def _find_evidence_sentence(text: str, start_idx: int, end_idx: int) -> str:
    """Return the surrounding sentence/line containing the matched skill."""
    line_start = text.rfind("\n", 0, start_idx) + 1
    line_end = text.find("\n", end_idx)
    if line_end == -1:
        line_end = len(text)
    snippet = text[line_start:line_end].strip()
    if len(snippet) > 220:
        left = max(line_start, start_idx - 80)
        right = min(line_end, end_idx + 120)
        snippet = text[left:right].strip()
    return snippet


def _infer_importance(text: str, start_idx: int, is_job_description: bool) -> str:
    if not is_job_description:
        return "mentioned"
    window_start = max(0, start_idx - 350)
    prefix = text[window_start:start_idx].lower()
    preferred_markers = ["preferred", "nice to have", "bonus", "plus", "desirable", "optional"]
    required_markers = ["required", "must have", "essential", "minimum", "qualifications", "requirements"]

    last_pref = max((prefix.rfind(m) for m in preferred_markers), default=-1)
    last_req = max((prefix.rfind(m) for m in required_markers), default=-1)
    if last_pref > last_req and last_pref != -1:
        return "preferred"
    return "required"


def extract_skills(text: str, is_job_description: bool = False) -> List[ExtractedSkillItem]:
    """Extract canonicalized skills from text along with category, importance, and evidence."""
    if not text or not text.strip():
        return []

    found: Dict[str, ExtractedSkillItem] = {}
    lower_text = text.lower()

    for canonical, (category, aliases) in SKILL_CATALOG.items():
        best_match: Optional[re.Match[str]] = None
        for alias in aliases:
            if alias in {"c++", "c#"}:
                pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"
            elif alias in {"ts", "js", "ml"}:
                # Require boundaries and avoid matching inside words
                pattern = r"\b" + re.escape(alias) + r"\b"
            else:
                pattern = r"\b" + re.escape(alias) + r"\b"

            match = re.search(pattern, lower_text, flags=re.IGNORECASE)
            if match:
                best_match = match
                break

        if best_match:
            evidence = _find_evidence_sentence(text, best_match.start(), best_match.end())
            importance = _infer_importance(text, best_match.start(), is_job_description)
            found[canonical.lower()] = ExtractedSkillItem(
                skill_name=canonical,
                normalized_name=canonical.lower(),
                category=category,
                importance=importance,
                evidence=evidence,
            )

    return list(found.values())
