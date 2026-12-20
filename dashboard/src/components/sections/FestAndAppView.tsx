import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/primitives";
import analysis from "@/data/analysis.json";

export function FestAndAppView() {
  const [paradoxMode, setParadoxMode] = useState<"stratified" | "pooled">("stratified");
  const fest = analysis.part_b.fest50_deep_dive;
  const a8 = analysis.part_a.A8;
  const a9 = analysis.part_a.A9;

  const bucketData = [
    { bucket: "₹299–₹350", orders: fest.fest50_gmv_buckets["299_to_350"], fill: "#B91C1C" },
    { bucket: "₹350–₹450", orders: fest.fest50_gmv_buckets["350_to_450"], fill: "#B45309" },
    { bucket: "₹450–₹600", orders: fest.fest50_gmv_buckets["450_to_600"], fill: "#334155" },
    { bucket: ">₹600", orders: fest.fest50_gmv_buckets.gt_600, fill: "#0F766E" },
  ];

  const cityEntries = Object.entries(a8.city_breakdown).map(([city, stats]) => ({
    city,
    v49: stats.conv_49_pct,
    v50: stats.conv_50_pct,
    diff: stats.diff_pp,
    v50Share: Number(
      ((stats.sessions_50 / (stats.sessions_49 + stats.sessions_50)) * 100).toFixed(1)
    ),
  }));

  const pooledChart = [
    { city: "Pooled (All 7 Cities)", v49: a8.conv_49_pct, v50: a8.conv_50_pct },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* FEST50 Order Splitting */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>FEST50: 45.6% Bunched at ₹299–₹350</CardTitle>
              <Badge variant="danger">98.4% Loss-Making</Badge>
            </div>
            <CardDescription>
              {a9.pct_by_existing_customers}% of FEST50 orders came from existing customers whose AOV dropped from ₹{a9.avg_gmv_aug_sep_existing_fest_users} to ₹{a9.avg_gmv_oct_nov_existing_fest_users}.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="h-[240px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bucketData} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                  <XAxis dataKey="bucket" tick={{ fill: "#374151", fontSize: 12 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "#4B5563", fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(val: unknown) => [Number(val).toLocaleString("en-IN"), "FEST50 Orders"]}
                    contentStyle={{ backgroundColor: "#FFF", borderColor: "#E5E7EB", borderRadius: "8px", fontSize: "12px" }}
                  />
                  <Bar dataKey="orders" radius={[5, 5, 0, 0]}>
                    {bucketData.map((item) => (
                      <Cell key={item.bucket} fill={item.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="grid grid-cols-2 gap-3 rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-3.5 text-xs">
              <div>
                <div className="text-[#4B5563]">Unbiased Aug–Sep Cohort (n={fest.unbiased_aug_sep_active_cohort_size.toLocaleString("en-IN")})</div>
                <div className="mt-1 font-mono text-sm font-bold text-[#B91C1C]">
                  +₹{fest.unbiased_aug_sep_cm_per_customer} → −₹{Math.abs(fest.unbiased_oct_nov_cm_per_customer)} CM/cust
                </div>
              </div>
              <div>
                <div className="text-[#4B5563]">Avg CM per FEST50 Order</div>
                <div className="mt-1 font-mono text-sm font-bold text-[#B91C1C]">
                  −₹{Math.abs(fest.fest50_orders_avg_cm)} (−₹1.16 Cr total)
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* App v5.0 Simpson's Paradox Interactive Toggle */}
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle>App v5.0: Interactive Simpson’s Paradox Proof</CardTitle>
              <div className="inline-flex rounded-full border border-[#D1D5DB] bg-[#FAFAF7] p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setParadoxMode("pooled")}
                  className={`rounded-full px-3 py-1 font-medium cursor-pointer ${
                    paradoxMode === "pooled" ? "bg-[#B91C1C] text-white" : "text-[#4B5563]"
                  }`}
                >
                  Pooled (−2.50 pp)
                </button>
                <button
                  type="button"
                  onClick={() => setParadoxMode("stratified")}
                  className={`rounded-full px-3 py-1 font-medium cursor-pointer ${
                    paradoxMode === "stratified" ? "bg-[#0F766E] text-white" : "text-[#4B5563]"
                  }`}
                >
                  By City (+0.736 pp)
                </button>
              </div>
            </div>
            <CardDescription>
              {paradoxMode === "pooled"
                ? "Product team's trap: pooling ignores 85% Tier-2 rollout skew, falsely showing v5.0 worse."
                : "Disaggregating by city proves v5.0 beats v4.9 in EVERY SINGLE ONE of the 7 cities (+0.67 to +0.77 pp)."}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="h-[240px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={paradoxMode === "pooled" ? pooledChart : cityEntries}
                  margin={{ top: 10, right: 12, left: 0, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                  <XAxis dataKey="city" tick={{ fill: "#374151", fontSize: 11.5 }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 14]} tickFormatter={(v) => `${v}%`} tick={{ fill: "#4B5563", fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(val: unknown, name: unknown) => [`${Number(val).toFixed(3)}%`, String(name)]}
                    contentStyle={{ backgroundColor: "#FFF", borderColor: "#E5E7EB", borderRadius: "8px", fontSize: "12px" }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Bar dataKey="v49" name="App v4.9" fill="#475569" radius={[4, 4, 0, 0]} />
                  <Bar
                    dataKey="v50"
                    name="App v5.0"
                    fill={paradoxMode === "pooled" ? "#B91C1C" : "#0F766E"}
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="rounded-lg border border-[#99F6E4] bg-[#F0FDFA] p-3.5 text-xs text-[#111827]">
              <strong>Verdict: Do NOT roll back v5.0.</strong> City×month stratified lift is{" "}
              <span className="font-mono font-bold text-[#0F766E]">+0.737 pp</span> (positive in every city×month cell). Scaling v5.0 to the remaining 78% Tier-1 v4.9 traffic adds{" "}
              <span className="font-mono font-bold text-[#0F766E]">+₹0.64L/mo</span> clean CM post-FEST50.
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
