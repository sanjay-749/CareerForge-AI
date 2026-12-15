"use client";

import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { Save } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/hooks/use-auth";
import { authApi } from "@/services/api";

export default function UserProfilePage() {
  const { user, setUserState } = useAuth();
  const [fullName, setFullName] = useState("");
  const [headline, setHeadline] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("Mid-Level");
  const [location, setLocation] = useState("");
  const [bio, setBio] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || "");
      setHeadline(user.headline || "");
      setTargetRole(user.target_role || "");
      setExperienceLevel(user.experience_level || "Mid-Level");
      setLocation(user.location || "");
      setBio(user.bio || "");
    }
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await authApi.updateProfile({
        full_name: fullName,
        headline,
        target_role: targetRole,
        experience_level: experienceLevel,
        location,
        bio,
      });
      setUserState(updated);
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not update profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell
      title="User Profile"
      description="Manage your career identity, target role, and personal details."
    >
      <Card className="max-w-2xl">
        <CardHeader>
          <CardTitle>Career Profile</CardTitle>
          <CardDescription>Signed in as {user?.email}</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSave} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium">Full Name</label>
                <Input required value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Email</label>
                <Input disabled value={user?.email || ""} />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium">Headline</label>
                <Input
                  placeholder="e.g. Full-Stack & AI Systems Engineer"
                  value={headline}
                  onChange={(e) => setHeadline(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Target Role</label>
                <Input
                  placeholder="e.g. Machine Learning Engineer"
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium">Experience Level</label>
                <select
                  value={experienceLevel}
                  onChange={(e) => setExperienceLevel(e.target.value)}
                  className="flex h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-950"
                >
                  <option value="Student / Intern">Student / Intern</option>
                  <option value="Entry-Level">Entry-Level (0–2 yrs)</option>
                  <option value="Mid-Level">Mid-Level (2–5 yrs)</option>
                  <option value="Senior">Senior (5+ yrs)</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Location</label>
                <Input
                  placeholder="e.g. Bengaluru / Remote"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium">Career Summary / Notes</label>
              <Textarea
                rows={4}
                placeholder="Brief summary of your goals and focus areas..."
                value={bio}
                onChange={(e) => setBio(e.target.value)}
              />
            </div>

            <Button type="submit" disabled={saving}>
              <Save className="h-4 w-4" /> {saving ? "Saving..." : "Save Profile"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </AppShell>
  );
}
