"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  CheckCircle2,
  FileText,
  Loader2,
  Plus,
  Sliders,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/hooks/use-auth";
import { formatBytes, formatDate } from "@/lib/utils";
import { analysesApi, jobsApi, resumesApi } from "@/services/api";
import type { JobDescription, ResumeItem } from "@/types";

export default function ResumeAnalyzerPage() {
  const router = useRouter();
  const { settings } = useAuth();

  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<number | null>(null);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [selectedResumeDetail, setSelectedResumeDetail] = useState<ResumeItem | null>(null);

  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [runningAnalysis, setRunningAnalysis] = useState(false);

  // Quick JD creation inline
  const [showNewJd, setShowNewJd] = useState(false);
  const [newJdTitle, setNewJdTitle] = useState("");
  const [newJdCompany, setNewJdCompany] = useState("");
  const [newJdText, setNewJdText] = useState("");
  const [savingJd, setSavingJd] = useState(false);

  // Weights
  const [showWeights, setShowWeights] = useState(false);
  const [weights, setWeights] = useState({
    technical_skills: 0.4,
    experience: 0.25,
    education: 0.1,
    responsibilities: 0.15,
    keywords: 0.1,
  });

  const [deleteResumeId, setDeleteResumeId] = useState<number | null>(null);

  useEffect(() => {
    if (settings) {
      setWeights({
        technical_skills: settings.weight_technical_skills,
        experience: settings.weight_experience,
        education: settings.weight_education,
        responsibilities: settings.weight_responsibilities,
        keywords: settings.weight_keywords,
      });
    }
  }, [settings]);

  const loadData = useCallback(async () => {
    try {
      const [rList, jList] = await Promise.all([resumesApi.list(), jobsApi.list()]);
      setResumes(rList);
      setJobs(jList);
      if (rList.length > 0 && !selectedResumeId) setSelectedResumeId(rList[0].id);
      if (jList.length > 0 && !selectedJobId) setSelectedJobId(jList[0].id);
    } catch {
      toast.error("Failed to load resumes or job descriptions.");
    }
  }, [selectedResumeId, selectedJobId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (selectedResumeId) {
      resumesApi.get(selectedResumeId).then(setSelectedResumeDetail).catch(() => {});
    } else {
      setSelectedResumeDetail(null);
    }
  }, [selectedResumeId]);

  const handleFileUpload = async (file: File) => {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      toast.error("Please select a valid PDF (.pdf) resume file.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      toast.error("Resume PDF must be 10 MB or smaller.");
      return;
    }

    setUploading(true);
    setUploadProgress(25);
    const timer = setInterval(() => {
      setUploadProgress((p) => (p < 85 ? p + 15 : p));
    }, 180);

    try {
      const created = await resumesApi.upload(file);
      clearInterval(timer);
      setUploadProgress(100);
      toast.success(`Parsed ${created.original_filename} (${created.page_count} page(s))`);
      setResumes((prev) => [created, ...prev]);
      setSelectedResumeId(created.id);
    } catch (err) {
      clearInterval(timer);
      toast.error(err instanceof Error ? err.message : "Failed to process PDF resume.");
    } finally {
      setTimeout(() => {
        setUploading(false);
        setUploadProgress(0);
      }, 350);
    }
  };

  const handleQuickCreateJd = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingJd(true);
    try {
      const created = await jobsApi.create({
        title: newJdTitle,
        company: newJdCompany || undefined,
        raw_text: newJdText,
      });
      setJobs((prev) => [created, ...prev]);
      setSelectedJobId(created.id);
      setShowNewJd(false);
      setNewJdTitle("");
      setNewJdCompany("");
      setNewJdText("");
      toast.success("Job description parsed and saved.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Invalid job description.");
    } finally {
      setSavingJd(false);
    }
  };

  const handleRunAnalysis = async () => {
    if (!selectedResumeId || !selectedJobId) {
      toast.error("Select both a resume and a job description first.");
      return;
    }
    setRunningAnalysis(true);
    try {
      const analysis = await analysesApi.create({
        resume_id: selectedResumeId,
        job_description_id: selectedJobId,
        weights,
        generate_suggestions: true,
        generate_interview_questions: true,
      });
      toast.success(`Analysis complete! Compatibility score: ${analysis.overall_score.toFixed(1)}%`);
      router.push(`/results/${analysis.id}`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Analysis failed.");
    } finally {
      setRunningAnalysis(false);
    }
  };

  const handleDeleteResume = async () => {
    if (!deleteResumeId) return;
    try {
      await resumesApi.remove(deleteResumeId);
      setResumes((prev) => prev.filter((r) => r.id !== deleteResumeId));
      if (selectedResumeId === deleteResumeId) setSelectedResumeId(null);
      toast.success("Resume deleted.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Delete failed.");
    } finally {
      setDeleteResumeId(null);
    }
  };

  return (
    <AppShell
      title="Resume Analyzer"
      description="Upload your PDF resume, choose a target job description, and run semantic compatibility analysis."
    >
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Upload & Resume Selector */}
        <div className="space-y-6 lg:col-span-6">
          <Card>
            <CardHeader>
              <CardTitle>1. Upload PDF Resume</CardTitle>
              <CardDescription>
                Drag & drop or browse a PDF resume (max 10 MB). Extracted using PyMuPDF.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <label
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);
                  const file = e.dataTransfer.files?.[0];
                  if (file) handleFileUpload(file);
                }}
                className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
                  dragging
                    ? "border-blue-500 bg-blue-50/70 dark:bg-blue-950/30"
                    : "border-slate-300 hover:border-blue-400 dark:border-slate-700"
                }`}
              >
                <UploadCloud className="h-10 w-10 text-blue-600 dark:text-blue-400" />
                <p className="mt-3 text-sm font-semibold">
                  {uploading ? "Extracting resume sections..." : "Drop your PDF resume here, or click to browse"}
                </p>
                <p className="mt-1 text-xs text-slate-500">PDF only • Up to 10 MB • Private to your account</p>
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  className="hidden"
                  disabled={uploading}
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleFileUpload(file);
                    e.target.value = "";
                  }}
                />
              </label>

              {uploading && (
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs text-slate-600 dark:text-slate-400">
                    <span>Uploading & extracting NLP entities...</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                    <div
                      className="h-full bg-blue-600 transition-all duration-200"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              )}

              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Saved Resumes ({resumes.length})
                </p>
                {resumes.length === 0 ? (
                  <p className="text-xs text-slate-500">No resumes uploaded yet.</p>
                ) : (
                  <div className="max-h-56 space-y-2 overflow-y-auto pr-1">
                    {resumes.map((r) => {
                      const active = r.id === selectedResumeId;
                      return (
                        <div
                          key={r.id}
                          onClick={() => setSelectedResumeId(r.id)}
                          className={`flex cursor-pointer items-center justify-between rounded-lg border p-3 transition-colors ${
                            active
                              ? "border-blue-500 bg-blue-50/70 dark:border-blue-500 dark:bg-blue-950/40"
                              : "border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/40"
                          }`}
                        >
                          <div className="flex items-center gap-3 min-w-0">
                            <FileText className="h-4 w-4 shrink-0 text-blue-600" />
                            <div className="min-w-0">
                              <p className="truncate text-sm font-medium">{r.original_filename}</p>
                              <p className="text-xs text-slate-500">
                                {formatBytes(r.file_size_bytes)} • {r.page_count}p • {formatDate(r.created_at)}
                              </p>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            {active && <CheckCircle2 className="h-4 w-4 text-emerald-500" />}
                            <button
                              type="button"
                              aria-label="Delete resume"
                              onClick={(e) => {
                                e.stopPropagation();
                                setDeleteResumeId(r.id);
                              }}
                              className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/50"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Parsed Resume Preview */}
          {selectedResumeDetail && (
            <Card>
              <CardHeader>
                <CardTitle>Extracted Resume Preview</CardTitle>
                <CardDescription>
                  Verified facts parsed from {selectedResumeDetail.original_filename}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-800/50">
                  <div>
                    <span className="text-slate-500">Detected Name:</span>{" "}
                    <span className="font-semibold">
                      {selectedResumeDetail.structured_data?.personal_info?.name || "Not detected"}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500">Est. Experience:</span>{" "}
                    <span className="font-semibold">
                      {selectedResumeDetail.structured_data?.estimated_years_experience ?? 0} yrs
                    </span>
                  </div>
                </div>

                <div>
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Identified Skills ({selectedResumeDetail.structured_data?.skills?.length || 0})
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {(selectedResumeDetail.structured_data?.skills || []).map((skill) => (
                      <Badge key={skill} variant="blue">
                        {skill}
                      </Badge>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Right: Job Description & Analysis Trigger */}
        <div className="space-y-6 lg:col-span-6">
          <Card>
            <CardHeader className="flex flex-row items-start justify-between gap-2">
              <div>
                <CardTitle>2. Select Target Job Description</CardTitle>
                <CardDescription>Choose a saved JD or paste a new role description right here.</CardDescription>
              </div>
              <Button variant="outline" size="sm" onClick={() => setShowNewJd((v) => !v)}>
                <Plus className="h-4 w-4" /> {showNewJd ? "Cancel" : "Quick Add JD"}
              </Button>
            </CardHeader>
            <CardContent className="space-y-4">
              {showNewJd && (
                <form
                  onSubmit={handleQuickCreateJd}
                  className="space-y-3 rounded-xl border border-blue-200 bg-blue-50/40 p-4 dark:border-blue-900 dark:bg-blue-950/20"
                >
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Input
                      required
                      placeholder="Job Title (e.g. ML Engineer)"
                      value={newJdTitle}
                      onChange={(e) => setNewJdTitle(e.target.value)}
                    />
                    <Input
                      placeholder="Company (Optional)"
                      value={newJdCompany}
                      onChange={(e) => setNewJdCompany(e.target.value)}
                    />
                  </div>
                  <Textarea
                    required
                    rows={5}
                    placeholder="Paste full job description including responsibilities and required skills..."
                    value={newJdText}
                    onChange={(e) => setNewJdText(e.target.value)}
                  />
                  <Button type="submit" size="sm" disabled={savingJd}>
                    {savingJd ? "Parsing..." : "Save Job Description"}
                  </Button>
                </form>
              )}

              {jobs.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No saved job descriptions yet. Click &ldquo;Quick Add JD&rdquo; above or visit Job Descriptions.
                </p>
              ) : (
                <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
                  {jobs.map((jd) => {
                    const active = jd.id === selectedJobId;
                    return (
                      <div
                        key={jd.id}
                        onClick={() => setSelectedJobId(jd.id)}
                        className={`cursor-pointer rounded-lg border p-3.5 transition-colors ${
                          active
                            ? "border-emerald-500 bg-emerald-50/60 dark:border-emerald-500 dark:bg-emerald-950/30"
                            : "border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/40"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-sm font-semibold">{jd.title}</p>
                            <p className="text-xs text-slate-500">
                              {jd.company || "Company not specified"} •{" "}
                              {jd.structured_data?.required_skills?.length || 0} required skills
                            </p>
                          </div>
                          {active && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Weight Config & Run CTA */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>3. Scoring Weights & Run Engine</CardTitle>
                <CardDescription>Customize how each compatibility dimension contributes.</CardDescription>
              </div>
              <Button variant="ghost" size="sm" onClick={() => setShowWeights((s) => !s)}>
                <Sliders className="h-4 w-4" /> {showWeights ? "Hide Weights" : "Configure"}
              </Button>
            </CardHeader>
            <CardContent className="space-y-4">
              {showWeights && (
                <div className="space-y-3 rounded-lg bg-slate-50 p-4 dark:bg-slate-800/50">
                  {(
                    [
                      ["technical_skills", "Technical Skills"],
                      ["experience", "Relevant Experience"],
                      ["responsibilities", "Responsibilities Alignment"],
                      ["education", "Education & Qualifications"],
                      ["keywords", "Tools & Keywords"],
                    ] as const
                  ).map(([key, label]) => (
                    <div key={key} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span>{label}</span>
                        <span className="font-semibold">{Math.round(weights[key] * 100)}%</span>
                      </div>
                      <input
                        type="range"
                        min={0}
                        max={100}
                        value={Math.round(weights[key] * 100)}
                        onChange={(e) =>
                          setWeights((prev) => ({ ...prev, [key]: Number(e.target.value) / 100 }))
                        }
                        className="w-full accent-blue-600"
                      />
                    </div>
                  ))}
                  <p className="text-[11px] text-slate-500">
                    Note: Weights are automatically normalized to 100% during scoring.
                  </p>
                </div>
              )}

              <Button
                size="lg"
                variant="emerald"
                className="w-full"
                disabled={!selectedResumeId || !selectedJobId || runningAnalysis}
                onClick={handleRunAnalysis}
              >
                {runningAnalysis ? (
                  <>
                    <Loader2 className="h-5 w-5 animate-spin" /> Running Semantic Match & AI Pipeline...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-5 w-5" /> Run Complete AI Analysis
                  </>
                )}
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>

      <ConfirmDialog
        open={deleteResumeId !== null}
        title="Delete Resume"
        description="Deleting this resume also deletes any analyses linked to it. This cannot be undone."
        confirmLabel="Delete Resume"
        onConfirm={handleDeleteResume}
        onCancel={() => setDeleteResumeId(null)}
      />
    </AppShell>
  );
}
