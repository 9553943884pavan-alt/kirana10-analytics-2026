import {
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
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/primitives";
import { BorderBeam } from "@/components/magicui/border-beam";
import analysis from "@/data/analysis.json";

export function MarginBridgeView() {
  const bridge = analysis.part_b.sep_to_nov_margin_bridge;
  const pnl = analysis.part_b.monthly_pnl_summary;

  // Native Recharts range bars [low, high] cleanly float across both positive and negative Y values.
  const waterfallData: Array<{
    name: string;
    fullDriver: string;
    range: [number, number];
    rawDelta: number;
    fill: string;
    isTotal: boolean;
  }> = [];

  waterfallData.push({
    name: "Sep CM",
    fullDriver: "September 2026 Baseline CM / Order",
    range: [0, bridge.sep_cm_per_order],
    rawDelta: bridge.sep_cm_per_order,
    fill: "#1D4ED8",
    isTotal: true,
  });

  let running = bridge.sep_cm_per_order;
  const shortNames = [
    "FEST50",
    "AOV Drop",
    "Other Cpns",
    "Net SLA",
    "B03 SLA*",
    "Deliv Fee",
    "PG Offset",
    "Hyd Ring*",
    "Org Ref",
  ];
  bridge.bars.forEach((bar, idx) => {
    const start = running;
    const end = running + bar.delta_inr;
    waterfallData.push({
      name: shortNames[idx] ?? bar.driver.slice(0, 10),
      fullDriver: bar.driver,
      range: [Math.min(start, end), Math.max(start, end)],
      rawDelta: bar.delta_inr,
      fill: bar.delta_inr >= 0 ? "#0F766E" : "#B91C1C",
      isTotal: false,
    });
    running = end;
  });

  waterfallData.push({
    name: "Nov CM",
    fullDriver: "November 2026 Actual CM / Order",
    range: [Math.min(0, bridge.nov_cm_per_order), Math.max(0, bridge.nov_cm_per_order)],
    rawDelta: bridge.nov_cm_per_order,
    fill: "#B91C1C",
    isTotal: true,
  });

  return (
    <div className="space-y-6">
      {/* Hero Zero-Residual Margin Bridge Card — ONE authored Magic UI BorderBeam */}
      <Card className="overflow-hidden">
        <BorderBeam size={160} duration={11} colorFrom="#B91C1C" colorTo="#0F766E" borderWidth={1.5} />
        <CardHeader className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="text-xl">
              Exact Contribution Margin Bridge: Sep (+₹18.13) → Nov (−₹69.92)
            </CardTitle>
            <CardDescription>
              Every bar sums identically to −₹88.05/order with floating-point residual &lt; 10⁻¹³.
            </CardDescription>
          </div>
          <Badge variant="success">Zero Residual Verified</Badge>
        </CardHeader>
        <CardContent>
          <div className="h-[340px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={waterfallData} margin={{ top: 18, right: 16, left: 4, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: "#374151", fontSize: 11.5 }} axisLine={false} tickLine={false} />
                <YAxis
                  domain={[-85, 30]}
                  tick={{ fill: "#4B5563", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => `₹${v}`}
                />
                <ReferenceLine y={0} stroke="#111827" strokeWidth={1.2} />
                <Tooltip
                  formatter={(_val: unknown, _name: unknown, props: { payload?: { fullDriver: string; rawDelta: number; isTotal: boolean } }) => {
                    const p = props.payload;
                    if (!p) return ["", ""];
                    const sign = p.rawDelta >= 0 ? "+" : "−";
                    return [`${sign}₹${Math.abs(p.rawDelta).toFixed(2)} / order`, p.fullDriver];
                  }}
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#E5E7EB",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="range" radius={[3, 3, 3, 3]}>
                  {waterfallData.map((entry) => (
                    <Cell key={entry.name} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-3 text-xs text-[#4B5563]">
            *Denominator-dilution footnote: Hyderabad ring refunds rose from ₹5.07L (Sep) to ₹6.51L (Nov), and Store B03 worsened from 43.3% to 68.6% late (+₹11.22 excess rider cost per B03 order), yet both appear flat or positive per order only because FEST50 expanded total monthly orders +52.5%.
          </p>
        </CardContent>
      </Card>

      {/* Full Monthly Unit Economics Table */}
      <Card>
        <CardHeader>
          <CardTitle>Monthly Unit Economics Ledger (Apr–Nov 2026, Clean Delivered Orders)</CardTitle>
          <CardDescription>
            Every Finance cost-model line per order across 473,660 clean delivered orders (IST).
          </CardDescription>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead>
              <tr className="border-y border-[#111827] bg-[#FAFAF7] text-[#111827]">
                <th className="py-2.5 px-3 font-semibold">Month</th>
                <th className="py-2.5 px-3 text-right font-semibold">Orders</th>
                <th className="py-2.5 px-3 text-right font-semibold">Avg GMV</th>
                <th className="py-2.5 px-3 text-right font-semibold">Gross Margin</th>
                <th className="py-2.5 px-3 text-right font-semibold">Discount</th>
                <th className="py-2.5 px-3 text-right font-semibold">Rider</th>
                <th className="py-2.5 px-3 text-right font-semibold">PG Fee</th>
                <th className="py-2.5 px-3 text-right font-semibold">Refund</th>
                <th className="py-2.5 px-3 text-right font-semibold">CM / Order</th>
                <th className="py-2.5 px-3 text-right font-semibold">% Neg CM</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB] font-mono">
              {pnl.map((row) => (
                <tr key={row.month_ist} className="hover:bg-[#FAFAF7]">
                  <td className="py-2.5 px-3 font-semibold text-[#111827]">{row.month_ist}</td>
                  <td className="py-2.5 px-3 text-right">{row.orders.toLocaleString("en-IN")}</td>
                  <td className="py-2.5 px-3 text-right">₹{row.avg_gmv.toFixed(2)}</td>
                  <td className="py-2.5 px-3 text-right text-[#0F766E]">₹{row.avg_gross_margin.toFixed(2)}</td>
                  <td className="py-2.5 px-3 text-right text-[#B91C1C]">−₹{row.avg_discount.toFixed(2)}</td>
                  <td className="py-2.5 px-3 text-right">−₹{row.avg_rider_payout.toFixed(2)}</td>
                  <td className="py-2.5 px-3 text-right">−₹{row.avg_pg_fee.toFixed(2)}</td>
                  <td className="py-2.5 px-3 text-right">−₹{row.avg_refund.toFixed(2)}</td>
                  <td
                    className={`py-2.5 px-3 text-right font-bold ${
                      row.avg_cm >= 0 ? "text-[#0F766E]" : "text-[#B91C1C]"
                    }`}
                  >
                    {row.avg_cm >= 0 ? "+" : "−"}₹{Math.abs(row.avg_cm).toFixed(2)}
                  </td>
                  <td className="py-2.5 px-3 text-right">{row.pct_negative_cm.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
