import { useState } from "react";
import {
  BarChart3,
  ClipboardCheck,
  GitCompareArrows,
  LayoutDashboard,
  Megaphone,
  ShieldAlert,
} from "lucide-react";
import { FloatingTabs, type TabItem } from "@/components/aceternity/spotlight-tabs";
import { Badge } from "@/components/ui/primitives";
import { OverviewSimulator } from "@/components/sections/OverviewSimulator";
import { MarginBridgeView } from "@/components/sections/MarginBridgeView";
import { FestAndAppView } from "@/components/sections/FestAndAppView";
import { OpsAndFraudView } from "@/components/sections/OpsAndFraudView";
import { AnswerSheetView, MarketingView } from "@/components/sections/MarketingAndAnswersView";
import analysis from "@/data/analysis.json";

const TABS: TabItem[] = [
  { id: "overview", label: "Overview & 90-Day Plan", icon: <LayoutDashboard className="h-4 w-4" /> },
  { id: "bridge", label: "Margin Bridge", icon: <BarChart3 className="h-4 w-4" /> },
  { id: "fest-v5", label: "FEST50 & App v5.0", icon: <GitCompareArrows className="h-4 w-4" /> },
  { id: "ops-fraud", label: "Fraud Ring & Stores", icon: <ShieldAlert className="h-4 w-4" /> },
  { id: "marketing", label: "Marketing & DiD", icon: <Megaphone className="h-4 w-4" /> },
  { id: "part-a", label: "Answer Sheet (A1–A10)", icon: <ClipboardCheck className="h-4 w-4" /> },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<string>("overview");
  const { team_name, team_code, github_repo_url } = analysis.metadata;

  return (
    <div className="min-h-screen bg-[#FAFAF7] text-[#111827]">
      {/* Editorial Top Header — no eyebrow kicker, clean single-row hierarchy */}
      <header className="border-b border-[#E5E7EB] bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div>
            <h1 className="font-serif text-2xl font-bold tracking-tight text-[#0F172A] sm:text-3xl">
              Kirana10 Board Profitability Intelligence
            </h1>
            <p className="mt-1 text-sm text-[#4B5563]">
              Forensic unit economics across 473,660 clean delivered orders (Apr–Nov 2026, IST) ·{" "}
              <span className="font-mono text-xs text-[#111827]">
                {team_name} ({team_code})
              </span>
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success">Part A: 10/10 Verified</Badge>
            <Badge variant="cobalt">Zero-Residual Bridge</Badge>
            <a
              href={github_repo_url}
              target="_blank"
              rel="noreferrer"
              className="rounded-full border border-[#111827] bg-[#111827] px-3.5 py-1 text-xs font-semibold text-white transition-colors hover:bg-[#1F2937]"
            >
              GitHub Repo
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <FloatingTabs tabs={TABS} activeTab={activeTab} onChange={setActiveTab} />

        <section aria-live="polite">
          {activeTab === "overview" && <OverviewSimulator />}
          {activeTab === "bridge" && <MarginBridgeView />}
          {activeTab === "fest-v5" && <FestAndAppView />}
          {activeTab === "ops-fraud" && <OpsAndFraudView />}
          {activeTab === "marketing" && <MarketingView />}
          {activeTab === "part-a" && <AnswerSheetView />}
        </section>
      </main>

      <footer className="mt-12 border-t border-[#E5E7EB] bg-white">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 py-4 text-xs text-[#4B5563] sm:flex-row sm:px-6 lg:px-8">
          <span>
            Hack4Hack Analytics Challenge 2026 (Round 1) · Built by {team_name} ({team_code})
          </span>
          <span className="font-mono">
            Source: experiments/kirana10_analysis.json · Finance Cost Model Verified
          </span>
        </div>
      </footer>
    </div>
  );
}
