"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { BarChart3 } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { analysesApi } from "@/services/api";

export default function ResultsIndexPage() {
  const router = useRouter();
  const [empty, setEmpty] = useState(false);

  useEffect(() => {
    analysesApi
      .list()
      .then((list) => {
        if (list.length > 0) {
          router.replace(`/results/${list[0].id}`);
        } else {
          setEmpty(true);
        }
      })
      .catch(() => setEmpty(true));
  }, [router]);

  return (
    <AppShell title="Match Score Results" description="Loading your latest compatibility report.">
      {empty ? (
        <EmptyState
          icon={BarChart3}
          title="No match results yet"
          description="Upload a resume and run an analysis against a job description to view detailed compatibility scoring."
          actionLabel="Open Resume Analyzer"
          actionHref="/analyzer"
        />
      ) : (
        <div className="space-y-4">
          <Skeleton className="h-48" />
          <Skeleton className="h-64" />
        </div>
      )}
    </AppShell>
  );
}
