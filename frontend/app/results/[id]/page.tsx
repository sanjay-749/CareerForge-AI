"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { toast } from "sonner";
import {
  ArrowRight,
  Download,
  Info,
  MessageSquareCode,
  Target,
  Wand2,
} from "lucide-react";
import { CircularScore } from "@/components/analyzer/circular-score";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, getScoreTier } from "@/lib/utils";
import { analysesApi, exportsApi } from "@/services/api";
import type { AnalysisDetail } from "@/types";

const DIMENSION_LABELS: Record<string, string> = {
  technical_skills: "Technical Skills Match",
  experience: "Relevant Experience Match",
  education: "Education & Qualifications",
  responsibilities: "Responsibilities Alignment",
  keywords: "Tools & Keywords Match",
};

export default function AnalysisResultsDetailPage() {
  const params = useParams<{ id: string }>();
  const analysisId = Number(params.id);
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    if (!analysisId) return;
    analysesApi
      .get(analysisId)
      .then(setAnalysis)
      .catch(() => toast.error("Could not load analysis results."))
      .finally(() => setLoading(false));
  }, [analysisId]);

  const handleExportPdf = async () => {
    if (!analysis) return;
    setExporting(true);
    try {
      await exportsApi.skillGapPdf(analysis.id);
      toast.success("Downloaded Skill Gap & Match Report PDF.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Export failed.");
    } finally {
      setExporting(false);
    }
  };

  return (
    <AppShell
      title={analysis ? `Match Results — ${analysis.job_title}` : "Match Score Results"}
      description={
        analysis
          ? `${analysis.company ? analysis.company + " • " : ""}Resume: ${analysis.resume_filename} • ${formatDate(analysis.created_at)}`
          : "Explainable compatibility breakdown across weighted career dimensions."
      }
      actions={
        analysis && (
          <Button size="sm" variant="outline" onClick={handleExportPdf} disabled={exporting}>
            <Download className="h-4 w-4" /> {exporting ? "Exporting..." : "Export Report PDF"}
          </Button>
        )
      }
    >
      {loading ? (
        <div className="space-y-6">
          <Skeleton className="h-60" />
          <Skeleton className="h-72" />
        </div>
      ) : !analysis ? (
        <Card>
          <CardContent className="p-8 text-center">
            <p className="text-sm text-slate-500">Analysis record not found.</p>
            <Link href="/analyzer" className="mt-4 inline-block">
              <Button>Run New Analysis</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {/* Disclaimer Banner */}
          <div className="flex items-start gap-3 rounded-xl border border-blue-200 bg-blue-50/70 p-4 text-xs text-blue-900 dark:border-blue-900/80 dark:bg-blue-950/40 dark:text-blue-200">
            <Info className="mt-0.5 h-4 w-4 shrink-0" />
            <p>
              <strong>Compatibility Estimate Notice:</strong>{" "}
              {analysis.score_breakdown?.disclaimer ||
                "This score is an estimated compatibility measure derived from semantic and skill matching, not a hiring probability."}
            </p>
          </div>

          {/* Hero Score + Subscores */}
          <div className="grid gap-6 lg:grid-cols-12">
            <Card className="lg:col-span-4">
              <CardHeader className="text-center">
                <CardTitle>Overall Compatibility</CardTitle>
                <CardDescription>Engine: {analysis.matching_engine_version}</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col items-center justify-center pb-8">
                <CircularScore score={analysis.overall_score} />
                <p className="mt-5 text-center text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                  {analysis.ai_summary}
                </p>
              </CardContent>
            </Card>

            <Card className="lg:col-span-8">
              <CardHeader>
                <CardTitle>Weighted Score Breakdown</CardTitle>
                <CardDescription>
                  Calculated transparently from actual semantic and skill-level matching — never fabricated.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {Object.entries(DIMENSION_LABELS).map(([key, label]) => {
                  const comp = analysis.score_breakdown?.components?.[key];
                  const fallbackScore =
                    key === "technical_skills"
                      ? analysis.technical_skills_score
                      : key === "experience"
                      ? analysis.experience_score
                      : key === "education"
                      ? analysis.education_score
                      : key === "responsibilities"
                      ? analysis.responsibilities_score
                      : analysis.keywords_score;
                  const val = comp?.score ?? fallbackScore;
                  const weightPct = Math.round((comp?.weight ?? analysis.weights_used?.[key] ?? 0) * 100);
                  const tier = getScoreTier(val);

                  return (
                    <div key={key} className="space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-slate-800 dark:text-slate-100">{label}</span>
                          <Badge>{weightPct}% weight</Badge>
                        </div>
                        <span className={`font-bold ${tier.color}`}>{val.toFixed(1)}%</span>
                      </div>
                      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className={`h-full rounded-full transition-all duration-700 ${tier.bar}`}
                          style={{ width: `${Math.min(100, Math.max(0, val))}%` }}
                        />
                      </div>
                      {comp?.explanation && (
                        <p className="text-xs text-slate-500 dark:text-slate-400">{comp.explanation}</p>
                      )}
                    </div>
                  );
                })}
              </CardContent>
            </Card>
          </div>

          {/* Navigation Cards to Deep Dives */}
          <div className="grid gap-4 md:grid-cols-3">
            <Link href={`/skill-gap?analysisId=${analysis.id}`}>
              <Card className="h-full transition-all hover:border-emerald-400">
                <CardContent className="flex items-center justify-between p-5">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400">
                      <Target className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="font-semibold">Skill Gap Analysis</p>
                      <p className="text-xs text-slate-500">
                        {analysis.roadmap?.counts?.matched ?? 0} matched • {analysis.roadmap?.counts?.missing ?? 0} missing
                      </p>
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-400" />
                </CardContent>
              </Card>
            </Link>

            <Link href={`/resume-improver?analysisId=${analysis.id}`}>
              <Card className="h-full transition-all hover:border-blue-400">
                <CardContent className="flex items-center justify-between p-5">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-600 dark:bg-blue-950/60 dark:text-blue-400">
                      <Wand2 className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="font-semibold">Resume Improvements</p>
                      <p className="text-xs text-slate-500">
                        {analysis.resume_suggestions.length} tailored suggestions
                      </p>
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-400" />
                </CardContent>
              </Card>
            </Link>

            <Link href={`/interview?analysisId=${analysis.id}`}>
              <Card className="h-full transition-all hover:border-amber-400">
                <CardContent className="flex items-center justify-between p-5">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400">
                      <MessageSquareCode className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="font-semibold">Interview Preparation</p>
                      <p className="text-xs text-slate-500">
                        {analysis.interview_questions.length} personalized questions
                      </p>
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-400" />
                </CardContent>
              </Card>
            </Link>
          </div>
        </div>
      )}
    </AppShell>
  );
}
