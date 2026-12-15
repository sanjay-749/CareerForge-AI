"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  FileCheck2,
  Layers,
  MessageSquareCode,
  ShieldCheck,
  Sparkles,
  Target,
  Wand2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

const FEATURES = [
  {
    icon: Layers,
    title: "Semantic Resume Matching",
    description:
      "Goes beyond exact keywords with embedding-based similarity and explainable weighted scoring across skills, experience, education, and responsibilities.",
  },
  {
    icon: Target,
    title: "Detailed Skill Gap Diagnostics",
    description:
      "Separates matched, partially matched, and missing skills with verbatim resume evidence and a 3-tier learning roadmap.",
  },
  {
    icon: Wand2,
    title: "Truthful Resume Optimization",
    description:
      "Strengthens action verbs and ATS phrasing strictly from your verified experience—using placeholders instead of inventing fake metrics.",
  },
  {
    icon: MessageSquareCode,
    title: "Personalized Interview Prep & Practice",
    description:
      "Generates role-specific technical and STAR behavioral questions, then evaluates your written practice answers with structured feedback.",
  },
  {
    icon: FileCheck2,
    title: "Branded DOCX & PDF Exports",
    description:
      "Download polished improvement guides, skill gap reports, and interview question banks ready for offline study.",
  },
  {
    icon: ShieldCheck,
    title: "Private & User-Isolated",
    description:
      "Your uploaded PDFs, analyses, and practice sessions stay strictly isolated to your authenticated workspace.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-[#090e1a] dark:text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md dark:border-slate-800 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-8">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-emerald-500 text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">
              CareerForge <span className="text-emerald-600 dark:text-emerald-400">AI</span>
            </span>
          </Link>
          <div className="flex items-center gap-3">
            <Link href="/login">
              <Button variant="ghost" size="sm">
                Log In
              </Button>
            </Link>
            <Link href="/signup">
              <Button size="sm">
                Get Started <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="gradient-hero border-b border-slate-200/70 dark:border-slate-800">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-8 sm:py-24">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="mx-auto max-w-3xl text-center"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3.5 py-1 text-xs font-semibold text-emerald-700 dark:border-emerald-800/70 dark:bg-emerald-950/60 dark:text-emerald-300">
              <BarChart3 className="h-3.5 w-3.5" />
              Explainable AI Resume Analysis & Interview Readiness
            </div>
            <h1 className="mt-6 text-4xl font-extrabold tracking-tight text-slate-950 dark:text-white sm:text-5xl lg:text-6xl">
              Engineer Your Next Role with{" "}
              <span className="bg-gradient-to-r from-blue-600 to-emerald-500 bg-clip-text text-transparent">
                Precision Intelligence
              </span>
            </h1>
            <p className="mt-6 text-base leading-relaxed text-slate-600 dark:text-slate-300 sm:text-lg">
              Upload your PDF resume, paste any target job description, and get transparent semantic compatibility scoring,
              evidence-backed skill gap roadmaps, zero-fabrication resume upgrades, and interactive interview coaching.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
              <Link href="/signup">
                <Button size="lg" className="px-7">
                  Analyze Your Resume Free <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href="/login">
                <Button size="lg" variant="outline" className="px-7">
                  Sign In to Workspace
                </Button>
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-slate-500 dark:text-slate-400">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" /> Weighted Semantic Scoring
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" /> Zero-Fabrication Guardrails
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" /> DOCX & PDF Exports
              </span>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-8 sm:py-20">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
            End-to-End Career Preparation Suite
          </h2>
          <p className="mt-3 text-sm text-slate-600 dark:text-slate-400 sm:text-base">
            Built with PyMuPDF extraction, sentence-transformer semantic matching, and structured LLM guidance.
          </p>
        </div>

        <div className="mt-12 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <Card key={f.title} className="hover:border-blue-300 dark:hover:border-blue-800">
                <CardContent className="p-6">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-950/70 dark:text-blue-400">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-semibold">{f.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                    {f.description}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-8 dark:border-slate-800 dark:bg-slate-950">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:flex-row sm:px-8">
          <p>© {new Date().getFullYear()} CareerForge AI. Intelligent Resume Analyzer & Interview Preparation Platform.</p>
          <div className="flex gap-5">
            <Link href="/login" className="hover:text-slate-900 dark:hover:text-white">
              Login
            </Link>
            <Link href="/signup" className="hover:text-slate-900 dark:hover:text-white">
              Create Account
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
