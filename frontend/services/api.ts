import { apiRequest, downloadProtectedFile } from "@/lib/api-client";
import type {
  AnalysisDetail,
  AnalysisSummary,
  DashboardStats,
  InterviewQuestion,
  JobDescription,
  PracticeSession,
  ResumeItem,
  ResumeSuggestion,
  User,
  UserSettings,
} from "@/types";

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export const authApi = {
  register: (body: { email: string; full_name: string; password: string; target_role?: string }) =>
    apiRequest<AuthResponse>("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body: { email: string; password: string }) =>
    apiRequest<AuthResponse>("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  logout: () => apiRequest<{ message: string }>("/auth/logout", { method: "POST" }),
  me: () => apiRequest<User>("/auth/me"),
  updateProfile: (body: Partial<User>) =>
    apiRequest<User>("/auth/me", { method: "PUT", body: JSON.stringify(body) }),
  getSettings: () => apiRequest<UserSettings>("/auth/settings"),
  updateSettings: (body: Partial<UserSettings>) =>
    apiRequest<UserSettings>("/auth/settings", { method: "PUT", body: JSON.stringify(body) }),
};

export const resumesApi = {
  list: () => apiRequest<ResumeItem[]>("/resumes"),
  get: (id: number) => apiRequest<ResumeItem>(`/resumes/${id}`),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return apiRequest<ResumeItem>("/resumes/upload", { method: "POST", body: form });
  },
  remove: (id: number) => apiRequest<void>(`/resumes/${id}`, { method: "DELETE" }),
};

export const jobsApi = {
  list: () => apiRequest<JobDescription[]>("/job-descriptions"),
  get: (id: number) => apiRequest<JobDescription>(`/job-descriptions/${id}`),
  create: (body: { title: string; company?: string; raw_text: string }) =>
    apiRequest<JobDescription>("/job-descriptions", { method: "POST", body: JSON.stringify(body) }),
  uploadFile: (title: string, company: string, file: File) => {
    const form = new FormData();
    form.append("title", title);
    if (company.trim()) form.append("company", company.trim());
    form.append("file", file);
    return apiRequest<JobDescription>("/job-descriptions/upload", { method: "POST", body: form });
  },
  update: (id: number, body: { title?: string; company?: string; raw_text?: string }) =>
    apiRequest<JobDescription>(`/job-descriptions/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  remove: (id: number) => apiRequest<void>(`/job-descriptions/${id}`, { method: "DELETE" }),
};

export const analysesApi = {
  create: (body: {
    resume_id: number;
    job_description_id: number;
    weights?: {
      technical_skills: number;
      experience: number;
      education: number;
      responsibilities: number;
      keywords: number;
    };
    generate_suggestions?: boolean;
    generate_interview_questions?: boolean;
  }) => apiRequest<AnalysisDetail>("/analyses", { method: "POST", body: JSON.stringify(body) }),
  list: (search?: string) =>
    apiRequest<AnalysisSummary[]>(search ? `/analyses?search=${encodeURIComponent(search)}` : "/analyses"),
  compare: (ids: number[]) => apiRequest<AnalysisSummary[]>(`/analyses/compare?ids=${ids.join(",")}`),
  get: (id: number) => apiRequest<AnalysisDetail>(`/analyses/${id}`),
  remove: (id: number) => apiRequest<void>(`/analyses/${id}`, { method: "DELETE" }),
  regenerateSuggestions: (analysisId: number) =>
    apiRequest<ResumeSuggestion[]>(`/analyses/${analysisId}/suggestions/regenerate`, { method: "POST" }),
  improveBullet: (bullet_text: string, target_role?: string) =>
    apiRequest<{
      original_text: string;
      improved_text: string;
      rationale: string;
      keywords_added: string[];
    }>("/analyses/improve-bullet", {
      method: "POST",
      body: JSON.stringify({ bullet_text, target_role }),
    }),
};

export const interviewApi = {
  generate: (analysis_id: number, question_type: "all" | "technical" | "behavioral" = "all", count = 10) =>
    apiRequest<InterviewQuestion[]>("/interview/generate", {
      method: "POST",
      body: JSON.stringify({ analysis_id, question_type, count }),
    }),
  regenerateQuestion: (questionId: number) =>
    apiRequest<InterviewQuestion>(`/interview/questions/${questionId}/regenerate`, { method: "POST" }),
  toggleBookmark: (questionId: number) =>
    apiRequest<{ question_id: number; is_bookmarked: boolean }>(
      `/interview/questions/${questionId}/bookmark`,
      { method: "POST" }
    ),
  bookmarks: () => apiRequest<InterviewQuestion[]>("/interview/bookmarks"),
  submitPractice: (body: { analysis_id: number; question_id: number; user_answer: string }) =>
    apiRequest<PracticeSession>("/interview/practice", { method: "POST", body: JSON.stringify(body) }),
  practiceHistory: () => apiRequest<PracticeSession[]>("/interview/practice/history"),
};

export const exportsApi = {
  suggestionsDocx: (analysisId: number) =>
    downloadProtectedFile(
      `/exports/${analysisId}/suggestions/docx`,
      `careerforge-resume-improvements-${analysisId}.docx`
    ),
  suggestionsPdf: (analysisId: number) =>
    downloadProtectedFile(
      `/exports/${analysisId}/suggestions/pdf`,
      `careerforge-resume-improvements-${analysisId}.pdf`
    ),
  skillGapPdf: (analysisId: number) =>
    downloadProtectedFile(
      `/exports/${analysisId}/skill-gap/pdf`,
      `careerforge-skill-gap-report-${analysisId}.pdf`
    ),
  interviewPdf: (analysisId: number) =>
    downloadProtectedFile(
      `/exports/${analysisId}/interview/pdf`,
      `careerforge-interview-bank-${analysisId}.pdf`
    ),
};

export const dashboardApi = {
  stats: () => apiRequest<DashboardStats>("/dashboard/stats"),
};
