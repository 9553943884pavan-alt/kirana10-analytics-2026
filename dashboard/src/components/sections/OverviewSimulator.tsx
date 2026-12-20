import { useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Check, RotateCcw, ShieldAlert, TrendingDown, TrendingUp } from "lucide-react";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/primitives";
import { SpotlightCard } from "@/components/aceternity/spotlight-tabs";
import { NumberTicker } from "@/components/magicui/number-ticker";
import analysis from "@/data/analysis.json";

const MONTH_LABELS: Record<string, string> = {
  "2026-04": "Apr",
  "2026-05": "May",
  "2026-06": "Jun",
  "2026-07": "Jul",
  "2026-08": "Aug",
  "2026-09": "Sep",
  "2026-10": "Oct",
  "2026-11": "Nov",
};

export function OverviewSimulator() {
  const actions = analysis.part_b.action_plan_90_day_sizing;
  const [enabledRanks, setEnabledRanks] = useState<number[]>(actions.map((a) => a.rank));
  const [showRawPaiseTrap, setShowRawPaiseTrap] = useState(false);

  const novBaselineCmLakh =
    analysis.part_b.dashboard_reconciliation_bridge.monthly_reconciliation[7].clean_total_cm_inr /
    1e5;

  const monthlySeries = useMemo(
    () =>
      analysis.part_b.dashboard_reconciliation_bridge.monthly_reconciliation.map((row) => ({
        month: MONTH_LABELS[row.month_ist] ?? row.month_ist,
        rawUnfixedCr: Number((row.raw_unfixed_gmv_inr / 1e7).toFixed(2)),
        dashboardCr: Number((row.dashboard_gmv_ist_inr / 1e7).toFixed(2)),
        cleanGmvCr: Number((row.clean_delivered_gmv_inr / 1e7).toFixed(2)),
        netRevCr: Number((row.clean_net_revenue_inr / 1e7).toFixed(2)),
        cmLakh: Number((row.clean_total_cm_inr / 1e5).toFixed(2)),
      })),
    []
  );

  const selectedImpactLakh = useMemo(
    () =>
      actions
        .filter((a) => enabledRanks.includes(a.rank))
        .reduce((acc, a) => acc + a.estimated_monthly_impact_lakh, 0),
    [actions, enabledRanks]
  );

  const projectedMonthlyCmLakh = novBaselineCmLakh + selectedImpactLakh;

  function toggleAction(rank: number) {
    setEnabledRanks((prev) =>
      prev.includes(rank) ? prev.filter((item) => item !== rank) : [...prev, rank]
    );
  }

  return (
    <div className="space-y-6">
      {/* Executive KPI row — clean editorial framing without nested cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <SpotlightCard spotlightColor="rgba(185, 28, 28, 0.06)" className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#4B5563]">
            <span>Nov Clean Net Revenue</span>
            <Badge variant="default">+41.3% vs Apr</Badge>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-[#0F172A]">
            <NumberTicker value={2.68} decimalPlaces={2} prefix="₹" suffix=" Cr" />
          </div>
          <p className="mt-1.5 text-xs text-[#4B5563]">
            BI Dashboard claimed ₹3.70 Cr (+81%), hiding ₹86.3L discounts &amp; ₹17.5L data errors.
          </p>
        </SpotlightCard>

        <SpotlightCard spotlightColor="rgba(185, 28, 28, 0.08)" className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#4B5563]">
            <span>Sep → Nov CM / Order</span>
            <Badge variant="danger">
              <TrendingDown className="h-3 w-3" /> Collapse
            </Badge>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-[#B91C1C]">
            <NumberTicker value={88.05} decimalPlaces={2} prefix="−₹" />
          </div>
          <p className="mt-1.5 text-xs text-[#4B5563]">
            Dropped from +₹18.13 (Sep) to −₹69.92 (Nov); 74.5% of Nov orders lost money.
          </p>
        </SpotlightCard>

        <SpotlightCard spotlightColor="rgba(185, 28, 28, 0.08)" className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#4B5563]">
            <span>Hyderabad Ring Stolen</span>
            <Badge variant="danger">
              <ShieldAlert className="h-3 w-3" /> 126 Accts
            </Badge>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-[#B91C1C]">
            <NumberTicker value={20.64} decimalPlaces={2} prefix="₹" suffix="L" />
          </div>
          <p className="mt-1.5 text-xs text-[#4B5563]">
            4 colluding riders (H02/H03) + 9 devices = 90.2% of Hyderabad refunds.
          </p>
        </SpotlightCard>

        <SpotlightCard spotlightColor="rgba(15, 118, 110, 0.08)" className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#4B5563]">
            <span>Disjoint 90-Day Recovery</span>
            <Badge variant="success">
              <TrendingUp className="h-3 w-3" /> Audited
            </Badge>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-[#0F766E]">
            <NumberTicker value={selectedImpactLakh} decimalPlaces={2} prefix="+₹" suffix="L" />
          </div>
          <p className="mt-1.5 text-xs text-[#4B5563]">
            Zero double-counting across 5 ranked actions; flips Nov CM to{" "}
            <strong className={projectedMonthlyCmLakh >= 0 ? "text-[#0F766E]" : "text-[#B91C1C]"}>
              {projectedMonthlyCmLakh >= 0 ? "+" : "−"}₹{Math.abs(projectedMonthlyCmLakh).toFixed(2)}L/mo
            </strong>
            .
          </p>
        </SpotlightCard>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="flex flex-row items-start justify-between gap-4">
            <div>
              <CardTitle>Dashboard Mirage vs. Clean Cash Realization</CardTitle>
              <CardDescription>
                Pre-discount GMV grew +81%, while actual cash Net Revenue grew only +41.3%.
              </CardDescription>
            </div>
            <button
              type="button"
              onClick={() => setShowRawPaiseTrap((v) => !v)}
              className="shrink-0 rounded-full border border-[#D1D5DB] bg-[#FAFAF7] px-3 py-1.5 text-xs font-medium text-[#111827] hover:bg-[#F3F4F6] cursor-pointer"
            >
              {showRawPaiseTrap ? "Hide Raw Pune Paise Bug" : "Show Raw CSV ₹39.9Cr Bug"}
            </button>
          </CardHeader>
          <CardContent className="h-[290px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={monthlySeries} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                <XAxis dataKey="month" tick={{ fill: "#4B5563", fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis
                  tick={{ fill: "#4B5563", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => `₹${v}Cr`}
                />
                <Tooltip
                  formatter={(value: unknown, name: unknown) => [`₹${Number(value).toFixed(2)} Cr`, String(name)]}
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#E5E7EB",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                {showRawPaiseTrap && (
                  <Area
                    type="monotone"
                    dataKey="rawUnfixedCr"
                    name="Raw Unfixed CSV (Pune Paise)"
                    stroke="#B45309"
                    strokeWidth={2}
                    strokeDasharray="4 4"
                    fill="#FEF3C7"
                    fillOpacity={0.35}
                  />
                )}
                <Area
                  type="monotone"
                  dataKey="dashboardCr"
                  name="BI Dashboard GMV (all rows)"
                  stroke="#334155"
                  strokeWidth={2}
                  strokeDasharray="5 4"
                  fill="transparent"
                />
                <Area
                  type="monotone"
                  dataKey="cleanGmvCr"
                  name="Clean Delivered GMV"
                  stroke="#1D4ED8"
                  strokeWidth={2.2}
                  fill="#FEE2E2"
                  fillOpacity={0.45}
                />
                <Area
                  type="monotone"
                  dataKey="netRevCr"
                  name="Clean Net Revenue (Cash In)"
                  stroke="#0F766E"
                  strokeWidth={2.6}
                  fill="#CCFBF1"
                  fillOpacity={0.5}
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle>Monthly Total Contribution Margin</CardTitle>
            <CardDescription>
              Profitable through September (+₹10.6L), then −₹1.24 Cr lost across Oct–Nov.
            </CardDescription>
          </CardHeader>
          <CardContent className="h-[290px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlySeries} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                <XAxis dataKey="month" tick={{ fill: "#4B5563", fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis
                  tick={{ fill: "#4B5563", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => `₹${v}L`}
                />
                <ReferenceLine y={0} stroke="#111827" strokeWidth={1.2} />
                <Tooltip
                  formatter={(value: unknown) => [
                    `${Number(value) >= 0 ? "+" : "−"}₹${Math.abs(Number(value)).toFixed(2)} Lakh`,
                    "Contribution Margin",
                  ]}
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#E5E7EB",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="cmLakh" radius={[4, 4, 0, 0]}>
                  {monthlySeries.map((entry) => (
                    <Cell
                      key={entry.month}
                      fill={entry.cmLakh >= 0 ? "#0F766E" : "#B91C1C"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Interactive 90-Day CEO Turnaround Simulator */}
      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle>Interactive 90-Day Turnaround Simulator (Disjoint ₹/Month)</CardTitle>
            <CardDescription>
              Toggle any of the 5 audited actions to model November run-rate recovery with zero cross-action double-counting.
            </CardDescription>
          </div>
          <div className="flex items-center gap-3">
            <div className="rounded-lg border border-[#E5E7EB] bg-[#FAFAF7] px-3.5 py-2 text-right">
              <div className="text-[11px] font-medium text-[#4B5563]">Projected Monthly CM</div>
              <div
                className={`font-mono text-lg font-bold tabular-nums ${
                  projectedMonthlyCmLakh >= 0 ? "text-[#0F766E]" : "text-[#B91C1C]"
                }`}
              >
                {projectedMonthlyCmLakh >= 0 ? "+" : "−"}₹{Math.abs(projectedMonthlyCmLakh).toFixed(2)}L
              </div>
            </div>
            <button
              type="button"
              onClick={() => setEnabledRanks(actions.map((a) => a.rank))}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#D1D5DB] bg-white px-3 py-2 text-xs font-medium text-[#111827] hover:bg-[#FAFAF7] cursor-pointer"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset All
            </button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="divide-y divide-[#E5E7EB] border-t border-[#E5E7EB]">
            {actions.map((item) => {
              const active = enabledRanks.includes(item.rank);
              return (
                <button
                  key={item.rank}
                  type="button"
                  onClick={() => toggleAction(item.rank)}
                  className="flex w-full items-start gap-4 py-3.5 text-left transition-colors hover:bg-[#FAFAF7] px-2 cursor-pointer"
                >
                  <span
                    className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border transition-colors ${
                      active
                        ? "border-[#0F766E] bg-[#0F766E] text-white"
                        : "border-[#CBD5E1] bg-white text-transparent"
                    }`}
                  >
                    <Check className="h-3.5 w-3.5" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-[#4B5563]">
                        Action #{item.rank}
                      </span>
                      <span className="text-sm font-semibold text-[#111827]">{item.action}</span>
                    </div>
                    <p className="mt-1 text-xs text-[#4B5563]">KPI: {item.measurement_kpi}</p>
                  </div>
                  <div className="shrink-0 text-right font-mono text-sm font-bold tabular-nums text-[#0F766E]">
                    +₹{item.estimated_monthly_impact_lakh.toFixed(2)}L/mo
                  </div>
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
