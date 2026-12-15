"use client";

import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { Save } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { authApi } from "@/services/api";

export default function SettingsPage() {
  const { settings, setSettingsState, setThemeMode } = useAuth();
  const [theme, setTheme] = useState<"light" | "dark" | "system">("system");
  const [emailNotif, setEmailNotif] = useState(true);
  const [llmProvider, setLlmProvider] = useState<"auto" | "gemini" | "openai" | "heuristic">("auto");
  const [weights, setWeights] = useState({
    weight_technical_skills: 0.4,
    weight_experience: 0.25,
    weight_education: 0.1,
    weight_responsibilities: 0.15,
    weight_keywords: 0.1,
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (settings) {
      setTheme(settings.theme);
      setEmailNotif(settings.email_notifications);
      setLlmProvider(settings.preferred_llm_provider);
      setWeights({
        weight_technical_skills: settings.weight_technical_skills,
        weight_experience: settings.weight_experience,
        weight_education: settings.weight_education,
        weight_responsibilities: settings.weight_responsibilities,
        weight_keywords: settings.weight_keywords,
      });
    }
  }, [settings]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await authApi.updateSettings({
        theme,
        email_notifications: emailNotif,
        preferred_llm_provider: llmProvider,
        ...weights,
      });
      setSettingsState(updated);
      await setThemeMode(theme);
      toast.success("Settings saved to your account.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not save settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell
      title="Platform Settings"
      description="Configure appearance, default matching engine weights, and AI provider preferences."
    >
      <form onSubmit={handleSave} className="max-w-3xl space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Appearance & Notifications</CardTitle>
            <CardDescription>Customize your workspace theme across sessions.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium">Theme Mode</label>
              <div className="flex gap-2">
                {(["light", "dark", "system"] as const).map((mode) => (
                  <Button
                    key={mode}
                    type="button"
                    size="sm"
                    variant={theme === mode ? "default" : "outline"}
                    onClick={() => setTheme(mode)}
                  >
                    {mode.charAt(0).toUpperCase() + mode.slice(1)}
                  </Button>
                ))}
              </div>
            </div>

            <label className="flex items-center gap-2.5 text-sm">
              <input
                type="checkbox"
                checked={emailNotif}
                onChange={(e) => setEmailNotif(e.target.checked)}
                className="h-4 w-4 accent-blue-600"
              />
              Enable analysis & interview readiness reminders
            </label>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Default Weighted Match Scoring</CardTitle>
            <CardDescription>
              Adjust default weights used by the matching engine (automatically normalized to 100%).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {(
              [
                ["weight_technical_skills", "Technical Skills (default 40%)"],
                ["weight_experience", "Relevant Experience (default 25%)"],
                ["weight_responsibilities", "Job Responsibilities Alignment (default 15%)"],
                ["weight_education", "Education & Qualifications (default 10%)"],
                ["weight_keywords", "Keywords & Tools (default 10%)"],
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
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>AI Generation Provider</CardTitle>
            <CardDescription>
              Choose how resume suggestions and interview coaching are generated (API keys stay server-side).
            </CardDescription>
          </CardHeader>
          <CardContent>
            <select
              value={llmProvider}
              onChange={(e) => setLlmProvider(e.target.value as typeof llmProvider)}
              className="w-full max-w-xs rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="auto">Auto (Gemini / OpenAI if configured, else Deterministic)</option>
              <option value="gemini">Google Gemini API</option>
              <option value="openai">OpenAI-Compatible API</option>
              <option value="heuristic">Offline Deterministic NLP Engine</option>
            </select>
          </CardContent>
        </Card>

        <Button type="submit" disabled={saving}>
          <Save className="h-4 w-4" /> {saving ? "Saving..." : "Save Settings"}
        </Button>
      </form>
    </AppShell>
  );
}
