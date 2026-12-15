export interface User {
  id: number;
  email: string;
  full_name: string;
  headline?: string | null;
  target_role?: string | null;
  experience_level?: string | null;
  location?: string | null;
  bio?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface UserSettings {
  theme: "light" | "dark" | "system";
  email_notifications: boolean;
  weight_technical_skills: number;
  weight_experience: number;
  weight_education: number;
  weight_responsibilities: number;
  weight_keywords: number;
  preferred_llm_provider: "auto" | "gemini" | "openai" | "heuristic";
}

export interface ExtractedSkill {
  id: number;
  skill_name: string;
  normalized_name: string;
  category: string;
  importance: string;
  evidence?: string | null;
}

export interface ResumeItem {
  id: number;
  original_filename: string;
  file_size_bytes: number;
  page_count: number;
  cleaned_text?: string;
  structured_data: {
    personal_info?: Record<string, string | null>;
    summary?: string;
    skills?: string[];
    experience_bullets?: string[];
    project_bullets?: string[];
    education_raw?: string;
    certifications?: string[];
    estimated_years_experience?: number;
  };
  extracted_skills?: ExtractedSkill[];
  created_at: string;
}

export interface JobDescription {
  id: number;
  title: string;
  company?: string | null;
  raw_text: string;
  source_type: string;
  structured_data: {
    required_skills?: string[];
    preferred_skills?: string[];
    qualifications?: string[];
    min_years_experience?: number | null;
    technical_requirements?: string[];
    responsibilities?: string[];
    keywords?: string[];
  };
  extracted_skills?: ExtractedSkill[];
  created_at: string;
  updated_at: string;
}

export interface SkillMatch {
  id: number;
  skill_name: string;
  category: string;
  importance: string;
  match_status: "matched" | "partial" | "missing";
  similarity_score: number;
  resume_evidence?: string | null;
  job_requirement?: string | null;
  suggested_improvement?: string | null;
  priority: "high" | "medium" | "low";
}

export interface ResumeSuggestion {
  id: number;
  section: string;
  original_text?: string | null;
  improved_text: string;
  rationale: string;
  keywords_added: string[];
  created_at: string;
}

export interface InterviewQuestion {
  id: number;
  analysis_id: number;
  question_type: "technical" | "behavioral";
  category: string;
  difficulty: "Easy" | "Medium" | "Hard";
  question: string;
  why_asked: string;
  sample_answer: string;
  key_points: string[];
  common_mistakes: string[];
  follow_up_questions: string[];
  is_bookmarked: boolean;
  created_at: string;
}

export interface AnalysisSummary {
  id: number;
  resume_id: number;
  job_description_id: number;
  resume_filename: string;
  job_title: string;
  company?: string | null;
  overall_score: number;
  technical_skills_score: number;
  experience_score: number;
  education_score: number;
  responsibilities_score: number;
  keywords_score: number;
  matched_count: number;
  partial_count: number;
  missing_count: number;
  created_at: string;
}

export interface ScoreComponentDetail {
  score: number;
  weight: number;
  weighted_contribution: number;
  explanation: string;
}

export interface RoadmapItem {
  skill: string;
  category: string;
  status: string;
  recommendation: string;
}

export interface AnalysisDetail {
  id: number;
  resume_id: number;
  job_description_id: number;
  resume_filename: string;
  job_title: string;
  company?: string | null;
  overall_score: number;
  technical_skills_score: number;
  experience_score: number;
  education_score: number;
  responsibilities_score: number;
  keywords_score: number;
  weights_used: Record<string, number>;
  score_breakdown: {
    disclaimer?: string;
    embedding_engine?: string;
    document_semantic_similarity?: number;
    components?: Record<string, ScoreComponentDetail>;
  };
  ai_summary: string;
  roadmap: {
    counts?: {
      total: number;
      matched: number;
      partial: number;
      missing: number;
      coverage_percentage: number;
    };
    high_priority?: RoadmapItem[];
    medium_priority?: RoadmapItem[];
    desirable_skills?: RoadmapItem[];
    summary_text?: string;
  };
  matching_engine_version: string;
  skill_matches: SkillMatch[];
  resume_suggestions: ResumeSuggestion[];
  interview_questions: InterviewQuestion[];
  created_at: string;
}

export interface InterviewFeedback {
  id: number;
  quality_score: number;
  relevance_score: number;
  clarity_score: number;
  depth_score: number;
  strengths: string[];
  improvements: string[];
  suggested_revision: string;
  disclaimer: string;
  created_at: string;
}

export interface PracticeSession {
  id: number;
  analysis_id: number;
  question_id: number;
  question_text: string;
  user_answer: string;
  feedback?: InterviewFeedback | null;
  created_at: string;
}

export interface DashboardStats {
  total_analyses: number;
  average_match_score: number;
  best_match_score: number;
  total_resumes: number;
  total_job_descriptions: number;
  skills_identified: number;
  improvement_suggestions_count: number;
  interview_questions_count: number;
  practice_sessions_count: number;
  average_practice_score: number;
  recent_analyses: AnalysisSummary[];
  recent_activity: {
    id: string;
    type: string;
    title: string;
    subtitle: string;
    timestamp: string;
    link?: string | null;
  }[];
  score_trend: {
    id: number;
    label: string;
    overall: number;
    technical: number;
    experience: number;
    date: string;
  }[];
}
