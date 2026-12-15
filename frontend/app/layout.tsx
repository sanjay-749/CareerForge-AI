import type { Metadata } from "next";
import { Toaster } from "sonner";
import { AuthProvider } from "@/hooks/use-auth";
import { ErrorBoundary } from "@/components/ui/error-boundary";
import "./globals.css";

export const metadata: Metadata = {
  title: "CareerForge AI — Intelligent Resume Analyzer & Interview Preparation",
  description:
    "Semantic AI resume matching, skill gap diagnostics, tailored resume optimization, and personalized interview preparation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen font-sans">
        <AuthProvider>
          <ErrorBoundary>
            {children}
            <Toaster richColors position="top-right" />
          </ErrorBoundary>
        </AuthProvider>
      </body>
    </html>
  );
}
