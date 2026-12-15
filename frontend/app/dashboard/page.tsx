"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Award,
  BarChart3,
  CheckCircle2,
  Clock,
  FileSearch,
  MessageSquareCode,
  Sparkles,
  Target,
  TrendingUp,
  Wand2,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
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
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, getScoreTier } from "@/lib/utils";
import { dashboardApi } from "@/services/api";
import type { DashboardStats } from "@/types";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashboardApi
      .stats()
      .then(setStats)
      .catch(() => setStats(null))
      .finally(() => setLoading(false));
  }, []);

  const quickActions = [
    {
      title: "Analyze a Resume",
      desc: "Upload PDF & match against a job description",
      href: "/analyzer",
      icon: FileSearch,
      color: "bg-blue-50 text-blue-600 dark:bg-blue-950/70 dark:text-blue-400",
    },
    {
      title: "Find Skill Gaps",
      desc: "Inspect missing & partially matched skills",
      href: "/skill-gap",
      icon: Target,
      color: "bg-emerald-50 text-emerald-600 dark:bg-emerald-950/70 dark:text-emerald-400",
    },
    {
      title: "Improve My Resume",
      desc: "Upgrade bullets with ATS-friendly wording",
      href: "/resume-improver",
      icon: Wand2,
      color: "bg-indigo-50 text-indigo-600 dark:bg-indigo-950/70 dark:text-indigo-400",
    },
    {
      title: "Prepare for Interview",
      desc: "Practice technical & STAR behavioral answers",
      href: "/interview",
      icon: MessageSquareCode,
      color: "bg-amber-50 text-amber-600 dark:bg-amber-950/70 dark:text-amber-400",
    },
  ];

  return (
    <AppShell
      title="Career Intelligence Dashboard"
      description="Real-time metrics across your resume analyses, skill coverage, and interview practice."
      actions={
        <Link href="/analyzer">
          <Button size="sm">
            <Sparkles className="h-4 w-4" /> New Analysis
          </Button>
        </Link>
      }
    >
      {loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((i) => (
              <Skeleton key={i} className="h-28" />
            ))}
          </div>
          <Skeleton className="h-80" />
        </div>
      ) : !stats ? (
        <EmptyState
          icon={BarChart3}
          title="Could not load dashboard metrics"
          description="Ensure the CareerForge AI backend is running and try refreshing."
        />
      ) : (
        <div className="space-y-6">
          {/* KPI Grid */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardContent className="p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Total Analyses
                  </p>
                  <BarChart3 className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                </div>
                <p className="mt-2 text-3xl font-bold">{stats.total_analyses}</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {stats.total_resumes} resumes • {stats.total_job_descriptions} target JDs
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Average Match Score
                  </p>
                  <TrendingUp className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                </div>
                <p className="mt-2 text-3xl font-bold">{stats.average_match_score.toFixed(1)}%</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  Best match: <span className="font-semibold text-emerald-600 dark:text-emerald-400">{stats.best_match_score.toFixed(1)}%</span>
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Skills & Suggestions
                  </p>
                  <Award className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                </div>
                <p className="mt-2 text-3xl font-bold">{stats.skills_identified}</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {stats.improvement_suggestions_count} resume improvements generated
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Interview Prep
                  </p>
                  <MessageSquareCode className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                </div>
                <p className="mt-2 text-3xl font-bold">{stats.practice_sessions_count}</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {stats.interview_questions_count} Qs • Avg practice {stats.average_practice_score.toFixed(1)}%
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Quick-Start Section */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {quickActions.map((qa) => {
              const Icon = qa.icon;
              return (
                <Link key={qa.href} href={qa.href}>
                  <Card className="h-full transition-all hover:-translate-y-0.5 hover:border-blue-300 dark:hover:border-blue-700">
                    <CardContent className="flex items-start gap-3.5 p-4">
                      <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${qa.color}`}>
                        <Icon className="h-5 w-5" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-slate-900 dark:text-white">{qa.title}</p>
                        <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{qa.desc}</p>
                      </div>
                    </CardContent>
                  </Card>
                </Link>
              );
            })}
          </div>

          {/* Chart & Activity */}
          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Compatibility Score Trend</CardTitle>
                <CardDescription>
                  Weighted overall compatibility and technical alignment across recent analyses.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {stats.score_trend.length === 0 ? (
                  <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-slate-200 text-sm text-slate-500 dark:border-slate-800">
                    Run your first resume analysis to see compatibility trends.
                  </div>
                ) : (
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={stats.score_trend}>
                        <defs>
                          <linearGradient id="overallGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#2563eb" stopOpacity={0.35} />
                            <stop offset="95%" stopColor="#2563eb" stopOpacity={0} />
                          </linearGradient>
                          <linearGradient id="techGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#10b981" stopOpacity={0.28} />
                            <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" strokeOpacity={0.2} />
                        <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Area
                          type="monotone"
                          dataKey="overall"
                          name="Overall %"
                          stroke="#2563eb"
                          strokeWidth={2.5}
                          fillOpacity={1}
                          fill="url(#overallGrad)"
                        />
                        <Area
                          type="monotone"
                          dataKey="technical"
                          name="Technical %"
                          stroke="#10b981"
                          strokeWidth={2}
                          fillOpacity={1}
                          fill="url(#techGrad)"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Recent Activity</CardTitle>
                <CardDescription>Latest uploads, analyses, and practice sessions.</CardDescription>
              </CardHeader>
              <CardContent>
                {stats.recent_activity.length === 0 ? (
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    No activity recorded yet. Start by uploading a resume.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {stats.recent_activity.map((act) => (
                      <Link
                        key={act.id}
                        href={act.link || "/dashboard"}
                        className="flex items-start gap-3 rounded-lg p-2 transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60"
                      >
                        <Clock className="mt-0.5 h-4 w-4 shrink-0 text-blue-500" />
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-xs font-semibold text-slate-800 dark:text-slate-100">
                            {act.title}
                          </p>
                          <p className="truncate text-xs text-slate-500 dark:text-slate-400">{act.subtitle}</p>
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Recent Analyses */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Recent Analyses</CardTitle>
                <CardDescription>Jump directly into match breakdowns and improvement plans.</CardDescription>
              </div>
              <Link href="/history">
                <Button variant="outline" size="sm">
                  View All <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </CardHeader>
            <CardContent>
              {stats.recent_analyses.length === 0 ? (
                <EmptyState
                  icon={FileSearch}
                  title="No analyses yet"
                  description="Upload your PDF resume and match it against a job description to unlock detailed analytics."
                  actionLabel="Analyze a Resume"
                  actionHref="/analyzer"
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-slate-200 text-xs uppercase text-slate-500 dark:border-slate-800">
                      <tr>
                        <th className="py-3 pr-4">Target Role</th>
                        <th className="py-3 pr-4">Resume</th>
                        <th className="py-3 pr-4">Compatibility</th>
                        <th className="py-3 pr-4">Skills (M / P / X)</th>
                        <th className="py-3 pr-4">Date</th>
                        <th className="py-3 text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                      {stats.recent_analyses.map((a) => {
                        const tier = getScoreTier(a.overall_score);
                        return (
                          <tr key={a.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                            <td className="py-3 pr-4 font-medium">
                              <div>{a.job_title}</div>
                              {a.company && <div className="text-xs text-slate-500">{a.company}</div>}
                            </td>
                            <td className="py-3 pr-4 text-xs text-slate-600 dark:text-slate-400">
                              {a.resume_filename}
                            </td>
                            <td className="py-3 pr-4">
                              <span className={`font-semibold ${tier.color}`}>
                                {a.overall_score.toFixed(1)}%
                              </span>
                            </td>
                            <td className="py-3 pr-4">
                              <div className="flex gap-1.5">
                                <Badge variant="emerald">{a.matched_count}</Badge>
                                <Badge variant="amber">{a.partial_count}</Badge>
                                <Badge variant="rose">{a.missing_count}</Badge>
                              </div>
                            </td>
                            <td className="py-3 pr-4 text-xs text-slate-500">{formatDate(a.created_at)}</td>
                            <td className="py-3 text-right">
                              <Link href={`/results/${a.id}`}>
                                <Button size="sm" variant="outline">
                                  Open
                                </Button>
                              </Link>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
