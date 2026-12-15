"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { GitCompare, History, Search, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, getScoreTier } from "@/lib/utils";
import { analysesApi } from "@/services/api";
import type { AnalysisSummary } from "@/types";

export default function AnalysisHistoryPage() {
  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [compareIds, setCompareIds] = useState<number[]>([]);
  const [compared, setCompared] = useState<AnalysisSummary[] | null>(null);
  const [deleteId, setDeleteId] = useState<number | null>(null);

  const loadHistory = async (q?: string) => {
    setLoading(true);
    try {
      const list = await analysesApi.list(q);
      setAnalyses(list);
    } catch {
      toast.error("Could not load analysis history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const toggleCompare = (id: number) => {
    setCompareIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleCompare = async () => {
    if (compareIds.length < 2) {
      toast.error("Select at least 2 analyses to compare.");
      return;
    }
    try {
      const rows = await analysesApi.compare(compareIds);
      setCompared(rows);
    } catch {
      toast.error("Failed to compare selected analyses.");
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await analysesApi.remove(deleteId);
      setAnalyses((prev) => prev.filter((a) => a.id !== deleteId));
      setCompareIds((prev) => prev.filter((x) => x !== deleteId));
      toast.success("Analysis deleted.");
    } catch {
      toast.error("Failed to delete analysis.");
    } finally {
      setDeleteId(null);
    }
  };

  return (
    <AppShell
      title="Analysis History & Comparison"
      description="Review past resume-to-job compatibility runs, compare roles side by side, or reopen reports."
      actions={
        compareIds.length >= 2 && (
          <Button size="sm" variant="emerald" onClick={handleCompare}>
            <GitCompare className="h-4 w-4" /> Compare ({compareIds.length})
          </Button>
        )
      }
    >
      <div className="space-y-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <Input
              placeholder="Search by job title, company, or resume filename..."
              className="pl-9"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                loadHistory(e.target.value);
              }}
            />
          </div>
          {compared && (
            <Button size="sm" variant="outline" onClick={() => setCompared(null)}>
              Close Comparison
            </Button>
          )}
        </div>

        {compared && compared.length >= 2 && (
          <Card className="border-emerald-300 dark:border-emerald-800">
            <CardHeader>
              <CardTitle>Side-by-Side Match Comparison</CardTitle>
              <CardDescription>Comparing {compared.length} saved job compatibility runs.</CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2 pr-4">Role</th>
                    <th className="py-2 pr-4">Overall</th>
                    <th className="py-2 pr-4">Technical</th>
                    <th className="py-2 pr-4">Experience</th>
                    <th className="py-2 pr-4">Education</th>
                    <th className="py-2 pr-4">Responsibilities</th>
                    <th className="py-2">Matched / Missing</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {compared.map((c) => (
                    <tr key={c.id}>
                      <td className="py-2.5 pr-4 font-semibold">
                        {c.job_title} {c.company ? `(${c.company})` : ""}
                      </td>
                      <td className="py-2.5 pr-4 font-bold">{c.overall_score.toFixed(1)}%</td>
                      <td className="py-2.5 pr-4">{c.technical_skills_score.toFixed(1)}%</td>
                      <td className="py-2.5 pr-4">{c.experience_score.toFixed(1)}%</td>
                      <td className="py-2.5 pr-4">{c.education_score.toFixed(1)}%</td>
                      <td className="py-2.5 pr-4">{c.responsibilities_score.toFixed(1)}%</td>
                      <td className="py-2.5">
                        {c.matched_count} matched / {c.missing_count} missing
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        )}

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
        ) : analyses.length === 0 ? (
          <EmptyState
            icon={History}
            title="No analysis history found"
            description="Run your first semantic resume analysis to persist scores, skill gaps, and interview prep here."
            actionLabel="Go to Resume Analyzer"
            actionHref="/analyzer"
          />
        ) : (
          <div className="space-y-3">
            {analyses.map((a) => {
              const tier = getScoreTier(a.overall_score);
              const checked = compareIds.includes(a.id);
              return (
                <Card key={a.id}>
                  <CardContent className="flex flex-wrap items-center justify-between gap-4 p-4">
                    <div className="flex items-center gap-3.5">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleCompare(a.id)}
                        aria-label={`Select ${a.job_title} for comparison`}
                        className="h-4 w-4 accent-blue-600"
                      />
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <Link
                            href={`/results/${a.id}`}
                            className="text-sm font-semibold hover:text-blue-600 dark:hover:text-blue-400"
                          >
                            {a.job_title}
                          </Link>
                          {a.company && <Badge>{a.company}</Badge>}
                        </div>
                        <p className="mt-0.5 text-xs text-slate-500">
                          Resume: {a.resume_filename} • {formatDate(a.created_at)}
                        </p>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-3">
                      <div className="text-right">
                        <p className={`text-base font-bold ${tier.color}`}>{a.overall_score.toFixed(1)}%</p>
                        <p className="text-[11px] text-slate-500">
                          {a.matched_count}M / {a.partial_count}P / {a.missing_count}X
                        </p>
                      </div>
                      <Link href={`/results/${a.id}`}>
                        <Button size="sm" variant="outline">
                          Open Report
                        </Button>
                      </Link>
                      <Button
                        size="icon"
                        variant="ghost"
                        aria-label="Delete analysis"
                        onClick={() => setDeleteId(a.id)}
                      >
                        <Trash2 className="h-4 w-4 text-rose-500" />
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </div>

      <ConfirmDialog
        open={deleteId !== null}
        title="Delete Analysis Record"
        description="This permanently deletes this analysis, skill match breakdown, suggestions, and generated interview questions."
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </AppShell>
  );
}
