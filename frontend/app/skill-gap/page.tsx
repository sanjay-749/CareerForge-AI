"use client";

import React, { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { toast } from "sonner";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  Search,
  Target,
  XCircle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { analysesApi, exportsApi } from "@/services/api";
import type { AnalysisDetail, AnalysisSummary } from "@/types";

function SkillGapContent() {
  const searchParams = useSearchParams();
  const initialId = Number(searchParams.get("analysisId") || 0);

  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(initialId || null);
  const [detail, setDetail] = useState<AnalysisDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<"all" | "matched" | "partial" | "missing">("all");
  const [search, setSearch] = useState("");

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
      .catch(() => toast.error("Failed to load skill gap details."))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const filteredSkills = useMemo(() => {
    if (!detail) return [];
    return detail.skill_matches.filter((m) => {
      if (statusFilter !== "all" && m.match_status !== statusFilter) return false;
      if (search.trim()) {
        const q = search.toLowerCase();
        return (
          m.skill_name.toLowerCase().includes(q) ||
          m.category.toLowerCase().includes(q) ||
          (m.resume_evidence || "").toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [detail, statusFilter, search]);

  const chartData = useMemo(() => {
    if (!detail) return [];
    const cats = ["technical", "tool", "soft", "qualification"];
    return cats
      .map((cat) => {
        const items = detail.skill_matches.filter((m) => m.category === cat);
        return {
          category: cat.charAt(0).toUpperCase() + cat.slice(1),
          Matched: items.filter((i) => i.match_status === "matched").length,
          Partial: items.filter((i) => i.match_status === "partial").length,
          Missing: items.filter((i) => i.match_status === "missing").length,
        };
      })
      .filter((row) => row.Matched + row.Partial + row.Missing > 0);
  }, [detail]);

  const counts = detail?.roadmap?.counts;

  return (
    <AppShell
      title="Detailed Skill Gap Analysis"
      description="Evidence-backed comparison of matched, partially matched, and missing job requirements."
      actions={
        detail && (
          <Button size="sm" variant="outline" onClick={() => exportsApi.skillGapPdf(detail.id)}>
            <Download className="h-4 w-4" /> Download Report PDF
          </Button>
        )
      }
    >
      {loading ? (
        <div className="space-y-4">
          <Skeleton className="h-28" />
          <Skeleton className="h-80" />
        </div>
      ) : analyses.length === 0 || !detail ? (
        <EmptyState
          icon={Target}
          title="No skill gap analysis available"
          description="Run a resume analysis first to compare your verified skills against a target role."
          actionLabel="Go to Resume Analyzer"
          actionHref="/analyzer"
        />
      ) : (
        <div className="space-y-6">
          {/* Selector */}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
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
            <p className="text-xs text-slate-500">
              Skills are only marked matched when backed by verified resume evidence.
            </p>
          </div>

          {/* Summary KPIs */}
          <div className="grid gap-4 sm:grid-cols-4">
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Matched Skills</p>
                <p className="mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                  {counts?.matched ?? 0}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Partially Matched</p>
                <p className="mt-1 text-2xl font-bold text-amber-600 dark:text-amber-400">
                  {counts?.partial ?? 0}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Missing Skills</p>
                <p className="mt-1 text-2xl font-bold text-rose-600 dark:text-rose-400">
                  {counts?.missing ?? 0}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-slate-500">Weighted Skill Coverage</p>
                <p className="mt-1 text-2xl font-bold text-blue-600 dark:text-blue-400">
                  {counts?.coverage_percentage?.toFixed(1) ?? "0.0"}%
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Comparison Chart */}
          {chartData.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Skill Category Comparison</CardTitle>
                <CardDescription>Breakdown across technical, tool, soft, and qualification skills.</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                      <XAxis dataKey="category" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="Matched" fill="#10b981" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Partial" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Missing" fill="#e11d48" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Filterable Skill Matrix */}
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <CardTitle>Skill-by-Skill Evidence Matrix</CardTitle>
                  <CardDescription>Inspect exact resume evidence and targeted improvement guidance.</CardDescription>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <div className="relative w-52">
                    <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
                    <Input
                      placeholder="Filter skills..."
                      className="h-9 pl-8"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                  </div>
                  {(["all", "matched", "partial", "missing"] as const).map((st) => (
                    <Button
                      key={st}
                      size="sm"
                      variant={statusFilter === st ? "default" : "outline"}
                      onClick={() => setStatusFilter(st)}
                    >
                      {st.charAt(0).toUpperCase() + st.slice(1)}
                    </Button>
                  ))}
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {filteredSkills.map((m) => (
                <div
                  key={m.id}
                  className="rounded-xl border border-slate-200 p-4 dark:border-slate-800"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      {m.match_status === "matched" ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                      ) : m.match_status === "partial" ? (
                        <AlertTriangle className="h-4 w-4 text-amber-500" />
                      ) : (
                        <XCircle className="h-4 w-4 text-rose-500" />
                      )}
                      <span className="font-semibold">{m.skill_name}</span>
                      <Badge>{m.category}</Badge>
                      <Badge variant={m.importance === "required" ? "blue" : "default"}>
                        {m.importance}
                      </Badge>
                    </div>
                    <Badge
                      variant={
                        m.match_status === "matched"
                          ? "emerald"
                          : m.match_status === "partial"
                          ? "amber"
                          : "rose"
                      }
                    >
                      {m.match_status.toUpperCase()} ({Math.round(m.similarity_score * 100)}%)
                    </Badge>
                  </div>

                  <div className="mt-3 grid gap-3 text-xs md:grid-cols-3">
                    <div className="rounded-lg bg-slate-50 p-2.5 dark:bg-slate-800/50">
                      <p className="font-semibold text-slate-600 dark:text-slate-300">Resume Evidence</p>
                      <p className="mt-1 text-slate-500 dark:text-slate-400">
                        {m.resume_evidence || "No evidence found in uploaded resume."}
                      </p>
                    </div>
                    <div className="rounded-lg bg-slate-50 p-2.5 dark:bg-slate-800/50">
                      <p className="font-semibold text-slate-600 dark:text-slate-300">Job Requirement</p>
                      <p className="mt-1 text-slate-500 dark:text-slate-400">
                        {m.job_requirement || "Mentioned in target job description."}
                      </p>
                    </div>
                    <div className="rounded-lg bg-blue-50/50 p-2.5 dark:bg-blue-950/30">
                      <p className="font-semibold text-blue-800 dark:text-blue-300">Suggested Action</p>
                      <p className="mt-1 text-slate-600 dark:text-slate-300">{m.suggested_improvement}</p>
                    </div>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          {/* Priority Improvement Roadmap */}
          <Card>
            <CardHeader>
              <CardTitle>Priority-Based Improvement Roadmap</CardTitle>
              <CardDescription>Focused upskilling plan ordered by impact on target role fit.</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 md:grid-cols-3">
              {[
                {
                  title: "1. High-Priority Missing",
                  items: detail.roadmap?.high_priority || [],
                  badge: "rose" as const,
                },
                {
                  title: "2. Medium-Priority Gaps",
                  items: detail.roadmap?.medium_priority || [],
                  badge: "amber" as const,
                },
                {
                  title: "3. Additional Desirable",
                  items: detail.roadmap?.desirable_skills || [],
                  badge: "blue" as const,
                },
              ].map((tier) => (
                <div
                  key={tier.title}
                  className="rounded-xl border border-slate-200 p-4 dark:border-slate-800"
                >
                  <p className="text-sm font-semibold">{tier.title}</p>
                  <div className="mt-3 space-y-2.5">
                    {tier.items.length === 0 ? (
                      <p className="text-xs text-slate-500">No gaps in this tier.</p>
                    ) : (
                      tier.items.map((item, idx) => (
                        <div key={idx} className="rounded-lg bg-slate-50 p-2.5 text-xs dark:bg-slate-800/50">
                          <Badge variant={tier.badge}>{item.skill}</Badge>
                          <p className="mt-1.5 text-slate-600 dark:text-slate-300">{item.recommendation}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
}

export default function SkillGapPage() {
  return (
    <Suspense fallback={<div className="p-8"><Skeleton className="h-64" /></div>}>
      <SkillGapContent />
    </Suspense>
  );
}
