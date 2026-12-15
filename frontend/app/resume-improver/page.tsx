"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { toast } from "sonner";
import {
  Check,
  Copy,
  Download,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Wand2,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { analysesApi, exportsApi } from "@/services/api";
import type { AnalysisDetail, AnalysisSummary } from "@/types";

function ResumeImproverContent() {
  const searchParams = useSearchParams();
  const initialId = Number(searchParams.get("analysisId") || 0);

  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(initialId || null);
  const [detail, setDetail] = useState<AnalysisDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  // Custom bullet improver
  const [customBullet, setCustomBullet] = useState("");
  const [customRole, setCustomRole] = useState("");
  const [improvingBullet, setImprovingBullet] = useState(false);
  const [customResult, setCustomResult] = useState<{
    original_text: string;
    improved_text: string;
    rationale: string;
    keywords_added: string[];
  } | null>(null);

  useEffect(() => {
    analysesApi
      .list()
      .then((list) => {
        setAnalyses(list);
        if (!selectedId && list.length > 0) setSelectedId(list[0].id);
        if (list.length === 0) setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    analysesApi
      .get(selectedId)
      .then(setDetail)
      .catch(() => toast.error("Failed to load resume improvements."))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const copyText = async (text: string, id: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(id);
    toast.success("Copied suggestion to clipboard.");
    setTimeout(() => setCopiedId(null), 1500);
  };

  const handleRegenerate = async () => {
    if (!detail) return;
    setRegenerating(true);
    try {
      const updated = await analysesApi.regenerateSuggestions(detail.id);
      setDetail({ ...detail, resume_suggestions: updated });
      toast.success("Regenerated tailored resume suggestions.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not regenerate.");
    } finally {
      setRegenerating(false);
    }
  };

  const handleImproveCustomBullet = async (e: React.FormEvent) => {
    e.preventDefault();
    if (customBullet.trim().length < 10) {
      toast.error("Enter a bullet point with at least 10 characters.");
      return;
    }
    setImprovingBullet(true);
    try {
      const res = await analysesApi.improveBullet(customBullet.trim(), customRole.trim() || detail?.job_title);
      setCustomResult(res);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Bullet improvement failed.");
    } finally {
      setImprovingBullet(false);
    }
  };

  return (
    <AppShell
      title="AI Resume Improvement Engine"
      description="ATS-ready wording upgrades grounded strictly in your verified experience—zero fabricated metrics or roles."
      actions={
        detail && (
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="outline" onClick={() => exportsApi.suggestionsDocx(detail.id)}>
              <Download className="h-4 w-4" /> DOCX
            </Button>
            <Button size="sm" variant="outline" onClick={() => exportsApi.suggestionsPdf(detail.id)}>
              <Download className="h-4 w-4" /> PDF
            </Button>
          </div>
        )
      }
    >
      <div className="space-y-6">
        {/* Accuracy Banner */}
        <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-xs text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
          <p>
            <strong>Zero-Fabrication Guardrail:</strong> CareerForge AI preserves your true employment history, companies,
            and credentials. Where quantitative metrics are absent, explicit placeholders are added for you to fill in.
          </p>
        </div>

        {/* Standalone Bullet Improver */}
        <Card>
          <CardHeader>
            <CardTitle>Instant Bullet Point Optimizer</CardTitle>
            <CardDescription>Test and upgrade any individual experience or project bullet point.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleImproveCustomBullet} className="space-y-3">
              <div className="grid gap-3 md:grid-cols-3">
                <div className="md:col-span-2">
                  <Input
                    placeholder="e.g. Worked on backend APIs and database queries for the student portal"
                    value={customBullet}
                    onChange={(e) => setCustomBullet(e.target.value)}
                  />
                </div>
                <Input
                  placeholder="Target role (optional)"
                  value={customRole}
                  onChange={(e) => setCustomRole(e.target.value)}
                />
              </div>
              <Button type="submit" size="sm" disabled={improvingBullet}>
                <Sparkles className="h-4 w-4" /> {improvingBullet ? "Optimizing..." : "Optimize Bullet"}
              </Button>
            </form>

            {customResult && (
              <div className="rounded-xl border border-blue-200 bg-blue-50/40 p-4 text-sm dark:border-blue-900 dark:bg-blue-950/20">
                <div className="flex items-start justify-between gap-2">
                  <p className="font-semibold text-emerald-700 dark:text-emerald-300">
                    {customResult.improved_text}
                  </p>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => copyText(customResult.improved_text, "custom")}
                  >
                    {copiedId === "custom" ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                  </Button>
                </div>
                <p className="mt-2 text-xs text-slate-600 dark:text-slate-400">{customResult.rationale}</p>
              </div>
            )}
          </CardContent>
        </Card>

        {loading ? (
          <Skeleton className="h-72" />
        ) : analyses.length === 0 || !detail ? (
          <EmptyState
            icon={Wand2}
            title="No resume improvement suggestions yet"
            description="Analyze a resume against a job description to unlock tailored section rewrites and an improved resume draft."
            actionLabel="Analyze a Resume"
            actionHref="/analyzer"
          />
        ) : (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center gap-3">
                <span className="text-xs font-semibold uppercase text-slate-500">Analysis:</span>
                <select
                  value={selectedId ?? ""}
                  onChange={(e) => setSelectedId(Number(e.target.value))}
                  className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
                >
                  {analyses.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.job_title} ({a.overall_score.toFixed(1)}%) — {a.resume_filename}
                    </option>
                  ))}
                </select>
              </div>
              <Button size="sm" variant="outline" onClick={handleRegenerate} disabled={regenerating}>
                <RefreshCw className={`h-4 w-4 ${regenerating ? "animate-spin" : ""}`} />
                {regenerating ? "Regenerating..." : "Regenerate Suggestions"}
              </Button>
            </div>

            {detail.resume_suggestions.map((sug) => (
              <Card key={sug.id}>
                <CardHeader className="flex flex-row items-start justify-between gap-2 pb-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge variant="blue">{sug.section.toUpperCase()}</Badge>
                      <CardTitle className="text-base">
                        {sug.section === "draft"
                          ? "Complete Verified Improved Resume Draft"
                          : `${sug.section.charAt(0).toUpperCase() + sug.section.slice(1)} Optimization`}
                      </CardTitle>
                    </div>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => copyText(sug.improved_text, String(sug.id))}
                  >
                    {copiedId === String(sug.id) ? (
                      <>
                        <Check className="h-4 w-4 text-emerald-500" /> Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-4 w-4" /> Copy
                      </>
                    )}
                  </Button>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  {sug.original_text && sug.section !== "draft" && (
                    <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
                      <p className="text-xs font-semibold uppercase text-slate-500">Original</p>
                      <p className="mt-1 whitespace-pre-wrap text-slate-700 dark:text-slate-300">
                        {sug.original_text}
                      </p>
                    </div>
                  )}

                  <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3.5 dark:border-emerald-900 dark:bg-emerald-950/30">
                    <p className="text-xs font-semibold uppercase text-emerald-700 dark:text-emerald-400">
                      AI-Improved Suggestion
                    </p>
                    <p className="mt-1 whitespace-pre-wrap leading-relaxed text-slate-900 dark:text-slate-100">
                      {sug.improved_text}
                    </p>
                  </div>

                  <p className="text-xs text-slate-600 dark:text-slate-400">
                    <strong>Why it is better:</strong> {sug.rationale}
                  </p>

                  {sug.keywords_added.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="text-xs font-medium text-slate-500">Relevant Job Keywords:</span>
                      {sug.keywords_added.map((kw) => (
                        <Badge key={kw} variant="emerald">
                          {kw}
                        </Badge>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}

export default function ResumeImproverPage() {
  return (
    <Suspense fallback={<div className="p-8"><Skeleton className="h-64" /></div>}>
      <ResumeImproverContent />
    </Suspense>
  );
}
