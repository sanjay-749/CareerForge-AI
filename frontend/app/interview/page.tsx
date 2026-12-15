"use client";

import React, { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { toast } from "sonner";
import {
  Bookmark,
  Check,
  ChevronDown,
  ChevronUp,
  Copy,
  Download,
  Info,
  MessageSquareCode,
  Play,
  RefreshCw,
  Send,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { getScoreTier } from "@/lib/utils";
import { analysesApi, exportsApi, interviewApi } from "@/services/api";
import type { AnalysisSummary, InterviewQuestion, PracticeSession } from "@/types";

function InterviewPrepContent() {
  const searchParams = useSearchParams();
  const initialId = Number(searchParams.get("analysisId") || 0);

  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(initialId || null);
  const [questions, setQuestions] = useState<InterviewQuestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const [tab, setTab] = useState<"technical" | "behavioral" | "bookmarked" | "practice">("technical");
  const [difficulty, setDifficulty] = useState<"All" | "Easy" | "Medium" | "Hard">("All");
  const [expandedIds, setExpandedIds] = useState<Record<number, boolean>>({});
  const [copiedId, setCopiedId] = useState<number | null>(null);

  // Practice mode
  const [practiceQuestion, setPracticeQuestion] = useState<InterviewQuestion | null>(null);
  const [userAnswer, setUserAnswer] = useState("");
  const [submittingPractice, setSubmittingPractice] = useState(false);
  const [latestPractice, setLatestPractice] = useState<PracticeSession | null>(null);
  const [practiceHistory, setPracticeHistory] = useState<PracticeSession[]>([]);

  useEffect(() => {
    analysesApi
      .list()
      .then((list) => {
        setAnalyses(list);
        if (!selectedId && list.length > 0) setSelectedId(list[0].id);
        if (list.length === 0) setLoading(false);
      })
      .catch(() => setLoading(false));

    interviewApi.practiceHistory().then(setPracticeHistory).catch(() => {});
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    analysesApi
      .get(selectedId)
      .then((detail) => {
        setQuestions(detail.interview_questions || []);
        if (detail.interview_questions?.length && !practiceQuestion) {
          setPracticeQuestion(detail.interview_questions[0]);
        }
      })
      .catch(() => toast.error("Failed to load interview questions."))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const filteredQuestions = useMemo(() => {
    return questions.filter((q) => {
      if (tab === "technical" && q.question_type !== "technical") return false;
      if (tab === "behavioral" && q.question_type !== "behavioral") return false;
      if (tab === "bookmarked" && !q.is_bookmarked) return false;
      if (difficulty !== "All" && q.difficulty !== difficulty) return false;
      return true;
    });
  }, [questions, tab, difficulty]);

  const handleGenerateSet = async () => {
    if (!selectedId) return;
    setGenerating(true);
    try {
      const updated = await interviewApi.generate(selectedId, "all", 10);
      setQuestions(updated);
      toast.success("Generated fresh personalized interview questions.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not generate questions.");
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleBookmark = async (qId: number) => {
    try {
      const res = await interviewApi.toggleBookmark(qId);
      setQuestions((prev) =>
        prev.map((q) => (q.id === qId ? { ...q, is_bookmarked: res.is_bookmarked } : q))
      );
      toast.success(res.is_bookmarked ? "Question bookmarked." : "Bookmark removed.");
    } catch {
      toast.error("Failed to update bookmark.");
    }
  };

  const handleRegenerateOne = async (qId: number) => {
    try {
      const updated = await interviewApi.regenerateQuestion(qId);
      setQuestions((prev) => prev.map((q) => (q.id === qId ? updated : q)));
      toast.success("Question regenerated.");
    } catch {
      toast.error("Could not regenerate question.");
    }
  };

  const handleCopyAnswer = async (q: InterviewQuestion) => {
    await navigator.clipboard.writeText(`${q.question}\n\nSample Answer:\n${q.sample_answer}`);
    setCopiedId(q.id);
    toast.success("Copied question and sample answer.");
    setTimeout(() => setCopiedId(null), 1500);
  };

  const handleSubmitPractice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedId || !practiceQuestion) return;
    if (userAnswer.trim().length < 15) {
      toast.error("Please write at least 15 characters for meaningful feedback.");
      return;
    }
    setSubmittingPractice(true);
    try {
      const session = await interviewApi.submitPractice({
        analysis_id: selectedId,
        question_id: practiceQuestion.id,
        user_answer: userAnswer.trim(),
      });
      setLatestPractice(session);
      setPracticeHistory((prev) => [session, ...prev]);
      toast.success("Practice answer evaluated!");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Evaluation failed.");
    } finally {
      setSubmittingPractice(false);
    }
  };

  return (
    <AppShell
      title="AI Interview Preparation & Practice"
      description="Personalized technical & STAR behavioral questions with guided answers and interactive practice feedback."
      actions={
        selectedId && (
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="outline" onClick={handleGenerateSet} disabled={generating}>
              <Sparkles className="h-4 w-4" /> {generating ? "Generating..." : "Refresh Set"}
            </Button>
            <Button size="sm" variant="outline" onClick={() => exportsApi.interviewPdf(selectedId)}>
              <Download className="h-4 w-4" /> Export PDF
            </Button>
          </div>
        )
      }
    >
      {loading ? (
        <div className="space-y-4">
          <Skeleton className="h-16" />
          <Skeleton className="h-64" />
        </div>
      ) : analyses.length === 0 ? (
        <EmptyState
          icon={MessageSquareCode}
          title="No interview question bank yet"
          description="Run an analysis on your resume and target job description to generate personalized interview questions."
          actionLabel="Analyze a Resume"
          actionHref="/analyzer"
        />
      ) : (
        <div className="space-y-6">
          {/* Selector & Tabs */}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center gap-3">
              <span className="text-xs font-semibold uppercase text-slate-500">Target Role:</span>
              <select
                value={selectedId ?? ""}
                onChange={(e) => setSelectedId(Number(e.target.value))}
                className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
              >
                {analyses.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.job_title} — {a.resume_filename}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  ["technical", "Technical Questions"],
                  ["behavioral", "Behavioral Questions"],
                  ["bookmarked", "Bookmarked"],
                  ["practice", "Practice Mode"],
                ] as const
              ).map(([key, label]) => (
                <Button
                  key={key}
                  size="sm"
                  variant={tab === key ? "default" : "outline"}
                  onClick={() => setTab(key)}
                >
                  {label}
                </Button>
              ))}
            </div>
          </div>

          {tab === "practice" ? (
            <div className="grid gap-6 lg:grid-cols-12">
              <Card className="lg:col-span-7">
                <CardHeader>
                  <CardTitle>Interactive Interview Practice Mode</CardTitle>
                  <CardDescription>
                    Select a question, write your response, and receive structured AI coaching.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <label className="mb-1.5 block text-xs font-medium">Choose Practice Question</label>
                    <select
                      value={practiceQuestion?.id ?? ""}
                      onChange={(e) => {
                        const found = questions.find((q) => q.id === Number(e.target.value)) || null;
                        setPracticeQuestion(found);
                        setLatestPractice(null);
                      }}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
                    >
                      {questions.map((q) => (
                        <option key={q.id} value={q.id}>
                          [{q.question_type.toUpperCase()} • {q.difficulty}] {q.question}
                        </option>
                      ))}
                    </select>
                  </div>

                  {practiceQuestion && (
                    <div className="rounded-xl bg-slate-50 p-4 text-sm dark:bg-slate-800/60">
                      <div className="mb-2 flex gap-2">
                        <Badge variant="blue">{practiceQuestion.question_type}</Badge>
                        <Badge>{practiceQuestion.difficulty}</Badge>
                      </div>
                      <p className="font-semibold text-slate-900 dark:text-white">
                        {practiceQuestion.question}
                      </p>
                      <p className="mt-1.5 text-xs text-slate-500">{practiceQuestion.why_asked}</p>
                    </div>
                  )}

                  <form onSubmit={handleSubmitPractice} className="space-y-3">
                    <Textarea
                      rows={7}
                      placeholder="Write your answer here (for behavioral questions, try Situation → Task → Action → Result)..."
                      value={userAnswer}
                      onChange={(e) => setUserAnswer(e.target.value)}
                    />
                    <Button type="submit" disabled={submittingPractice || !practiceQuestion}>
                      <Send className="h-4 w-4" />
                      {submittingPractice ? "Evaluating Answer..." : "Submit for AI Feedback"}
                    </Button>
                  </form>
                </CardContent>
              </Card>

              <div className="space-y-6 lg:col-span-5">
                {latestPractice?.feedback ? (
                  <Card className="border-blue-200 dark:border-blue-900">
                    <CardHeader>
                      <CardTitle>AI Practice Evaluation</CardTitle>
                      <CardDescription>
                        Quality Score:{" "}
                        <span className={`font-bold ${getScoreTier(latestPractice.feedback.quality_score).color}`}>
                          {latestPractice.feedback.quality_score.toFixed(1)}%
                        </span>
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4 text-xs">
                      <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50/70 p-2.5 text-amber-900 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
                        <Info className="mt-0.5 h-4 w-4 shrink-0" />
                        <span>{latestPractice.feedback.disclaimer}</span>
                      </div>

                      <div className="grid grid-cols-3 gap-2 text-center">
                        <div className="rounded-lg bg-slate-50 p-2 dark:bg-slate-800/60">
                          <p className="text-slate-500">Relevance</p>
                          <p className="mt-0.5 text-sm font-bold">{latestPractice.feedback.relevance_score}%</p>
                        </div>
                        <div className="rounded-lg bg-slate-50 p-2 dark:bg-slate-800/60">
                          <p className="text-slate-500">Clarity</p>
                          <p className="mt-0.5 text-sm font-bold">{latestPractice.feedback.clarity_score}%</p>
                        </div>
                        <div className="rounded-lg bg-slate-50 p-2 dark:bg-slate-800/60">
                          <p className="text-slate-500">Depth</p>
                          <p className="mt-0.5 text-sm font-bold">{latestPractice.feedback.depth_score}%</p>
                        </div>
                      </div>

                      <div>
                        <p className="font-semibold text-emerald-700 dark:text-emerald-400">Strengths</p>
                        <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600 dark:text-slate-300">
                          {latestPractice.feedback.strengths.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>

                      <div>
                        <p className="font-semibold text-amber-700 dark:text-amber-400">
                          Improvement Suggestions
                        </p>
                        <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600 dark:text-slate-300">
                          {latestPractice.feedback.improvements.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
                        <p className="font-semibold">Guided Revision</p>
                        <p className="mt-1 whitespace-pre-wrap text-slate-600 dark:text-slate-300">
                          {latestPractice.feedback.suggested_revision}
                        </p>
                      </div>
                    </CardContent>
                  </Card>
                ) : (
                  <Card>
                    <CardHeader>
                      <CardTitle>Recent Practice Sessions ({practiceHistory.length})</CardTitle>
                      <CardDescription>Your latest practice attempts and scores.</CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      {practiceHistory.length === 0 ? (
                        <p className="text-xs text-slate-500">
                          Submit an answer on the left to get instant structured feedback.
                        </p>
                      ) : (
                        practiceHistory.slice(0, 5).map((ps) => (
                          <div
                            key={ps.id}
                            className="rounded-lg border border-slate-200 p-3 text-xs dark:border-slate-800"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="line-clamp-1 font-semibold">{ps.question_text}</span>
                              {ps.feedback && (
                                <Badge variant="emerald">{ps.feedback.quality_score.toFixed(0)}%</Badge>
                              )}
                            </div>
                          </div>
                        ))
                      )}
                    </CardContent>
                  </Card>
                )}
              </div>
            </div>
          ) : (
            <>
              {/* Difficulty filter */}
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-medium text-slate-500">Difficulty:</span>
                {(["All", "Easy", "Medium", "Hard"] as const).map((d) => (
                  <Button
                    key={d}
                    size="sm"
                    variant={difficulty === d ? "navy" : "outline"}
                    onClick={() => setDifficulty(d)}
                  >
                    {d}
                  </Button>
                ))}
              </div>

              {filteredQuestions.length === 0 ? (
                <Card>
                  <CardContent className="p-8 text-center text-sm text-slate-500">
                    No questions match the current filter.
                  </CardContent>
                </Card>
              ) : (
                <div className="space-y-4">
                  {filteredQuestions.map((q) => {
                    const expanded = !!expandedIds[q.id];
                    return (
                      <Card key={q.id}>
                        <CardContent className="p-5">
                          <div className="flex flex-wrap items-start justify-between gap-3">
                            <div className="space-y-1.5 flex-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <Badge variant={q.question_type === "technical" ? "blue" : "emerald"}>
                                  {q.question_type.toUpperCase()}
                                </Badge>
                                <Badge
                                  variant={
                                    q.difficulty === "Hard"
                                      ? "rose"
                                      : q.difficulty === "Medium"
                                      ? "amber"
                                      : "default"
                                  }
                                >
                                  {q.difficulty}
                                </Badge>
                                <span className="text-xs font-medium text-slate-500">{q.category}</span>
                              </div>
                              <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                                {q.question}
                              </h3>
                            </div>

                            <div className="flex items-center gap-1.5">
                              <Button
                                size="icon"
                                variant="ghost"
                                aria-label="Bookmark question"
                                onClick={() => handleToggleBookmark(q.id)}
                              >
                                <Bookmark
                                  className={`h-4 w-4 ${
                                    q.is_bookmarked ? "fill-amber-400 text-amber-500" : "text-slate-400"
                                  }`}
                                />
                              </Button>
                              <Button
                                size="icon"
                                variant="ghost"
                                aria-label="Copy answer"
                                onClick={() => handleCopyAnswer(q)}
                              >
                                {copiedId === q.id ? (
                                  <Check className="h-4 w-4 text-emerald-500" />
                                ) : (
                                  <Copy className="h-4 w-4 text-slate-400" />
                                )}
                              </Button>
                              <Button
                                size="icon"
                                variant="ghost"
                                aria-label="Regenerate question"
                                onClick={() => handleRegenerateOne(q.id)}
                              >
                                <RefreshCw className="h-4 w-4 text-slate-400" />
                              </Button>
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => {
                                  setPracticeQuestion(q);
                                  setTab("practice");
                                }}
                              >
                                <Play className="h-3.5 w-3.5" /> Practice
                              </Button>
                            </div>
                          </div>

                          <button
                            type="button"
                            onClick={() =>
                              setExpandedIds((prev) => ({ ...prev, [q.id]: !prev[q.id] }))
                            }
                            className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline dark:text-blue-400"
                          >
                            {expanded ? (
                              <>
                                Hide Answer Guide <ChevronUp className="h-3.5 w-3.5" />
                              </>
                            ) : (
                              <>
                                View Sample Answer & Key Points <ChevronDown className="h-3.5 w-3.5" />
                              </>
                            )}
                          </button>

                          {expanded && (
                            <div className="mt-4 space-y-3 border-t border-slate-200 pt-4 text-xs dark:border-slate-800">
                              <div>
                                <p className="font-semibold text-slate-700 dark:text-slate-200">
                                  Why Interviewers Ask This
                                </p>
                                <p className="mt-1 text-slate-600 dark:text-slate-400">{q.why_asked}</p>
                              </div>
                              <div className="rounded-lg bg-emerald-50/60 p-3 dark:bg-emerald-950/30">
                                <p className="font-semibold text-emerald-800 dark:text-emerald-300">
                                  Sample Answer {q.question_type === "behavioral" ? "(STAR Method)" : ""}
                                </p>
                                <p className="mt-1 leading-relaxed text-slate-700 dark:text-slate-200">
                                  {q.sample_answer}
                                </p>
                              </div>
                              <div className="grid gap-3 md:grid-cols-2">
                                <div>
                                  <p className="font-semibold text-slate-700 dark:text-slate-200">
                                    Key Points to Include
                                  </p>
                                  <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600 dark:text-slate-400">
                                    {q.key_points.map((kp, i) => (
                                      <li key={i}>{kp}</li>
                                    ))}
                                  </ul>
                                </div>
                                <div>
                                  <p className="font-semibold text-rose-700 dark:text-rose-400">
                                    Common Mistakes to Avoid
                                  </p>
                                  <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600 dark:text-slate-400">
                                    {q.common_mistakes.map((cm, i) => (
                                      <li key={i}>{cm}</li>
                                    ))}
                                  </ul>
                                </div>
                              </div>
                              {q.follow_up_questions.length > 0 && (
                                <div>
                                  <p className="font-semibold text-slate-700 dark:text-slate-200">
                                    Likely Follow-Up Questions
                                  </p>
                                  <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600 dark:text-slate-400">
                                    {q.follow_up_questions.map((fq, i) => (
                                      <li key={i}>{fq}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                            </div>
                          )}
                        </CardContent>
                      </Card>
                    );
                  })}
                </div>
              )}
            </>
          )}
        </div>
      )}
    </AppShell>
  );
}

export default function InterviewPage() {
  return (
    <Suspense fallback={<div className="p-8"><Skeleton className="h-64" /></div>}>
      <InterviewPrepContent />
    </Suspense>
  );
}
