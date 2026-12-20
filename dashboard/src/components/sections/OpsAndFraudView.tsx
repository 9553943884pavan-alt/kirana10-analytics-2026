import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/primitives";
import analysis from "@/data/analysis.json";
import edaRaw from "@/data/eda_raw.json";

export function OpsAndFraudView() {
  const [cityFilter, setCityFilter] = useState<string>("All");
  const stores = analysis.part_b.store_profitability_and_new_stores.all_25_stores;
  const a6 = analysis.part_a.A6;
  const a7 = analysis.part_a.A7;

  const cities = useMemo(
    () => ["All", ...Array.from(new Set(stores.map((s) => s.city))).sort()],
    [stores]
  );

  const filteredStores = useMemo(
    () => (cityFilter === "All" ? stores : stores.filter((s) => s.city === cityFilter)),
    [cityFilter, stores]
  );

  const b03Weekly = useMemo(
    () =>
      Object.entries(a6.weekly_late_series).map(([wk, pct]) => ({
        week: wk.slice(5),
        latePct: pct,
      })),
    [a6.weekly_late_series]
  );

  const topRiders = useMemo(
    () =>
      edaRaw.refunds_audit.top_refund_rate_riders.slice(0, 10).map((r) => ({
        rider: `${r.rider_id} (${r.city.slice(0, 3)})`,
        ratePct: Number((r.refund_rate * 100).toFixed(2)),
        refundLakh: Number((r.refund_inr / 1e5).toFixed(2)),
        isRing: r.refund_rate >= 0.15,
      })),
    []
  );

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Hyderabad Insider Refund Ring */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Hyderabad Insider Ring: 5.5× Rider Cliff</CardTitle>
              <Badge variant="danger">₹20.64L · 126 Accts · 9 Devices</Badge>
            </div>
            <CardDescription>
              Exact 3-method bijection: riders {a7.rider_ids.join(", ")} (stores H02 &amp; H03), 100% UPI, 100% item_missing.
            </CardDescription>
          </CardHeader>
          <CardContent className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={topRiders}
                layout="vertical"
                margin={{ top: 5, right: 20, left: 24, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" horizontal={false} />
                <XAxis type="number" domain={[0, 34]} tickFormatter={(v) => `${v}%`} tick={{ fill: "#4B5563", fontSize: 11.5 }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="rider" width={92} tick={{ fill: "#111827", fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip
                  formatter={(val: unknown) => [`${Number(val).toFixed(2)}%`, "Refund Rate"]}
                  contentStyle={{ backgroundColor: "#FFF", borderColor: "#E5E7EB", borderRadius: "8px", fontSize: "12px" }}
                />
                <Bar dataKey="ratePct" radius={[0, 4, 4, 0]}>
                  {topRiders.map((r) => (
                    <Cell key={r.rider} fill={r.isRing ? "#B91C1C" : "#CBD5E1"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Store B03 Weekly Late Breakdown */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Store B03 Weekly Late Share (A6)</CardTitle>
              <Badge variant="danger">First &gt;25%: {a6.first_week_above_25pct_monday}</Badge>
            </div>
            <CardDescription>
              Snapped from 2.98% (Aug 31) to 55.70% (Sep 7) and 68.60% (Nov). Late first orders cut 30-day repeat by −13.22 pp (A5).
            </CardDescription>
          </CardHeader>
          <CardContent className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={b03Weekly} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                <XAxis dataKey="week" interval={4} tick={{ fill: "#4B5563", fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 80]} tickFormatter={(v) => `${v}%`} tick={{ fill: "#4B5563", fontSize: 12 }} axisLine={false} tickLine={false} />
                <ReferenceLine y={25} stroke="#B45309" strokeDasharray="4 4" strokeWidth={1.3} />
                <Tooltip
                  formatter={(val: unknown) => [`${Number(val).toFixed(2)}%`, "B03 Late Share"]}
                  contentStyle={{ backgroundColor: "#FFF", borderColor: "#E5E7EB", borderRadius: "8px", fontSize: "12px" }}
                />
                <Line type="monotone" dataKey="latePct" stroke="#B91C1C" strokeWidth={2.4} dot={{ r: 2.5 }} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Filterable 25-Store Operations Table */}
      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle>All 25 Dark Stores: SLA, Picker Load &amp; Margin Audit</CardTitle>
            <CardDescription>
              Filter by city. Note B04 handles 464 Nov orders/picker at 5.63% late vs B03’s 443 at 68.60% — proving B03 needs both restaffing and a store ops audit.
            </CardDescription>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {cities.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setCityFilter(c)}
                className={`rounded-full border px-3 py-1 text-xs font-medium cursor-pointer transition-colors ${
                  cityFilter === c
                    ? "border-[#0F172A] bg-[#0F172A] text-white"
                    : "border-[#D1D5DB] bg-white text-[#4B5563] hover:text-[#111827]"
                }`}
              >
                {c}
              </button>
            ))}
          </div>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead>
              <tr className="border-y border-[#111827] bg-[#FAFAF7] text-[#111827]">
                <th className="py-2.5 px-3 font-semibold">Store</th>
                <th className="py-2.5 px-3 font-semibold">City</th>
                <th className="py-2.5 px-3 font-semibold">Opened</th>
                <th className="py-2.5 px-3 text-right font-semibold">Pickers</th>
                <th className="py-2.5 px-3 text-right font-semibold">Nov Orders</th>
                <th className="py-2.5 px-3 text-right font-semibold">Nov Ord/Picker</th>
                <th className="py-2.5 px-3 text-right font-semibold">Nov Late %</th>
                <th className="py-2.5 px-3 text-right font-semibold">Sep CM/Ord</th>
                <th className="py-2.5 px-3 text-right font-semibold">Nov CM/Ord</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB] font-mono">
              {filteredStores.map((st) => (
                <tr key={st.store_id} className={st.store_id === "B03" ? "bg-[#FEF2F2]" : "hover:bg-[#FAFAF7]"}>
                  <td className="py-2 px-3 font-bold text-[#111827]">{st.store_id}</td>
                  <td className="py-2 px-3 font-sans">{st.city}</td>
                  <td className="py-2 px-3">{st.open_date}</td>
                  <td className="py-2 px-3 text-right">{st.current_pickers}</td>
                  <td className="py-2 px-3 text-right">{st.nov_orders.toLocaleString("en-IN")}</td>
                  <td className="py-2 px-3 text-right">{st.nov_orders_per_picker.toFixed(1)}</td>
                  <td className={`py-2 px-3 text-right font-bold ${st.nov_late_pct > 25 ? "text-[#B91C1C]" : ""}`}>
                    {st.nov_late_pct.toFixed(2)}%
                  </td>
                  <td className={`py-2 px-3 text-right ${st.sep_avg_cm >= 0 ? "text-[#0F766E]" : "text-[#B91C1C]"}`}>
                    {st.sep_avg_cm >= 0 ? "+" : "−"}₹{Math.abs(st.sep_avg_cm).toFixed(2)}
                  </td>
                  <td className="py-2 px-3 text-right text-[#B91C1C]">
                    −₹{Math.abs(st.nov_avg_cm).toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
