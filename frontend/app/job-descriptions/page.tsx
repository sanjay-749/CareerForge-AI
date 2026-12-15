"use client";

import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { BriefcaseBusiness, Edit3, FileUp, Plus, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { formatDate } from "@/lib/utils";
import { jobsApi } from "@/services/api";
import type { JobDescription } from "@/types";

export default function JobDescriptionsPage() {
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [selected, setSelected] = useState<JobDescription | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [rawText, setRawText] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [deleteId, setDeleteId] = useState<number | null>(null);

  const loadJobs = async () => {
    try {
      const list = await jobsApi.list();
      setJobs(list);
      if (list.length > 0 && !selected) setSelected(list[0]);
    } catch {
      toast.error("Failed to fetch job descriptions.");
    }
  };

  useEffect(() => {
    loadJobs();
  }, []);

  const resetForm = () => {
    setEditingId(null);
    setTitle("");
    setCompany("");
    setRawText("");
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (editingId) {
        const updated = await jobsApi.update(editingId, { title, company, raw_text: rawText });
        setJobs((prev) => prev.map((j) => (j.id === editingId ? updated : j)));
        setSelected(updated);
        toast.success("Job description updated and re-parsed.");
      } else {
        const created = await jobsApi.create({ title, company, raw_text: rawText });
        setJobs((prev) => [created, ...prev]);
        setSelected(created);
        toast.success("Job description saved and skills extracted.");
      }
      resetForm();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleFileUpload = async (file: File) => {
    if (!title.trim()) {
      toast.error("Enter a Job Title before uploading a JD file.");
      return;
    }
    setSubmitting(true);
    try {
      const created = await jobsApi.uploadFile(title.trim(), company, file);
      setJobs((prev) => [created, ...prev]);
      setSelected(created);
      resetForm();
      toast.success("Job description file imported and parsed.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not import file.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await jobsApi.remove(deleteId);
      setJobs((prev) => prev.filter((j) => j.id !== deleteId));
      if (selected?.id === deleteId) setSelected(null);
      toast.success("Job description deleted.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Delete failed.");
    } finally {
      setDeleteId(null);
    }
  };

  return (
    <AppShell
      title="Job Description Manager"
      description="Paste or upload target job descriptions (PDF or TXT) to extract requirements and skills."
    >
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Form */}
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle>{editingId ? "Edit Job Description" : "Add Target Job Description"}</CardTitle>
            <CardDescription>Minimum 50 characters and 12 meaningful words required.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSave} className="space-y-4">
              <div>
                <label className="mb-1 block text-xs font-medium">Job Title *</label>
                <Input
                  required
                  placeholder="e.g. Senior Backend Python Engineer"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Company Name</label>
                <Input
                  placeholder="e.g. Stripe"
                  value={company}
                  onChange={(e) => setCompany(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Job Description Text *</label>
                <Textarea
                  required
                  rows={8}
                  placeholder="Paste responsibilities, required skills, preferred qualifications..."
                  value={rawText}
                  onChange={(e) => setRawText(e.target.value)}
                />
              </div>
              <div className="flex flex-wrap gap-2">
                <Button type="submit" disabled={submitting}>
                  <Plus className="h-4 w-4" /> {editingId ? "Save Changes" : "Save Job Description"}
                </Button>
                {editingId && (
                  <Button type="button" variant="outline" onClick={resetForm}>
                    Cancel Edit
                  </Button>
                )}
              </div>
            </form>

            {!editingId && (
              <div className="mt-5 border-t border-slate-200 pt-4 dark:border-slate-800">
                <p className="mb-2 text-xs font-medium text-slate-600 dark:text-slate-400">
                  Or upload a JD file (.pdf or .txt) after entering Job Title above:
                </p>
                <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800">
                  <FileUp className="h-4 w-4 text-blue-600" />
                  Upload PDF / TXT
                  <input
                    type="file"
                    accept=".pdf,.txt"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) handleFileUpload(f);
                      e.target.value = "";
                    }}
                  />
                </label>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Saved List + Extracted Details */}
        <div className="space-y-6 lg:col-span-7">
          {jobs.length === 0 ? (
            <EmptyState
              icon={BriefcaseBusiness}
              title="No saved job descriptions"
              description="Add a target role on the left to extract technical requirements, responsibilities, and keywords."
            />
          ) : (
            <>
              <Card>
                <CardHeader>
                  <CardTitle>Saved Job Descriptions ({jobs.length})</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {jobs.map((jd) => (
                    <div
                      key={jd.id}
                      onClick={() => setSelected(jd)}
                      className={`flex cursor-pointer items-center justify-between rounded-lg border p-3 ${
                        selected?.id === jd.id
                          ? "border-blue-500 bg-blue-50/60 dark:bg-blue-950/30"
                          : "border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/40"
                      }`}
                    >
                      <div>
                        <p className="text-sm font-semibold">{jd.title}</p>
                        <p className="text-xs text-slate-500">
                          {jd.company || "No company"} • Updated {formatDate(jd.updated_at)}
                        </p>
                      </div>
                      <div className="flex gap-1">
                        <Button
                          size="icon"
                          variant="ghost"
                          aria-label="Edit JD"
                          onClick={(e) => {
                            e.stopPropagation();
                            setEditingId(jd.id);
                            setTitle(jd.title);
                            setCompany(jd.company || "");
                            setRawText(jd.raw_text);
                          }}
                        >
                          <Edit3 className="h-4 w-4" />
                        </Button>
                        <Button
                          size="icon"
                          variant="ghost"
                          aria-label="Delete JD"
                          onClick={(e) => {
                            e.stopPropagation();
                            setDeleteId(jd.id);
                          }}
                        >
                          <Trash2 className="h-4 w-4 text-rose-500" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>

              {selected && (
                <Card>
                  <CardHeader>
                    <CardTitle>{selected.title}</CardTitle>
                    <CardDescription>
                      {selected.company || "Target Role"} • Min Experience:{" "}
                      {selected.structured_data?.min_years_experience != null
                        ? `${selected.structured_data.min_years_experience}+ yrs`
                        : "Not specified"}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 text-sm">
                    <div>
                      <p className="mb-1.5 text-xs font-semibold uppercase text-slate-500">
                        Required Skills ({selected.structured_data?.required_skills?.length || 0})
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {(selected.structured_data?.required_skills || []).map((s) => (
                          <Badge key={s} variant="emerald">
                            {s}
                          </Badge>
                        ))}
                      </div>
                    </div>

                    {(selected.structured_data?.preferred_skills?.length || 0) > 0 && (
                      <div>
                        <p className="mb-1.5 text-xs font-semibold uppercase text-slate-500">
                          Preferred Skills
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                          {selected.structured_data.preferred_skills?.map((s) => (
                            <Badge key={s} variant="blue">
                              {s}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}

                    {(selected.structured_data?.responsibilities?.length || 0) > 0 && (
                      <div>
                        <p className="mb-1.5 text-xs font-semibold uppercase text-slate-500">
                          Extracted Responsibilities
                        </p>
                        <ul className="list-disc space-y-1 pl-5 text-xs text-slate-600 dark:text-slate-300">
                          {selected.structured_data.responsibilities?.slice(0, 6).map((r, idx) => (
                            <li key={idx}>{r}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </CardContent>
                </Card>
              )}
            </>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={deleteId !== null}
        title="Delete Job Description"
        description="Are you sure you want to delete this job description and its associated analyses?"
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </AppShell>
  );
}
