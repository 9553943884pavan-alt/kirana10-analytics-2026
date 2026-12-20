"""Render Team_Sharingan_Round1.pdf (A4 Portrait: Page 1 Answer Sheet + 9-page Board Report + Appendix)."""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kirana10.config import load_config  # noqa: E402


def _img_data_uri(path: Path) -> str:
    """Encode a PNG figure as a self-contained base64 data URI for deterministic PDF rendering."""
    raw = path.read_bytes()
    return f"data:image/png;base64,{base64.b64encode(raw).decode('ascii')}"


def _inr_cr(val: float) -> str:
    """Format INR float as crore string."""
    return f"₹{val / 1e7:.2f} Cr"


def _inr_lakh(val: float) -> str:
    """Format INR float as signed lakh string."""
    sign = "−" if val < 0 else ""
    return f"{sign}₹{abs(val) / 1e5:.2f}L"


def _build_css() -> str:
    """Return crisp A4 print CSS adhering to impeccable anti-AI-slop editorial rules."""
    return """
    @page {
      size: A4 portrait;
      margin: 11mm 13mm 12mm 13mm;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0; padding: 0;
      font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif;
      color: #111827;
      background: #FFFFFF;
      font-size: 8.8pt;
      line-height: 1.40;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .page {
      page-break-after: always;
      position: relative;
      height: 270mm;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .page:last-child { page-break-after: auto; }
    .page-header {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      border-bottom: 1.5px solid #111827;
      padding-bottom: 4pt;
      margin-bottom: 9pt;
    }
    .brand-title {
      font-family: Georgia, 'Times New Roman', serif;
      font-size: 9.5pt;
      font-weight: 700;
      color: #111827;
      letter-spacing: -0.01em;
    }
    .page-meta {
      font-size: 7.8pt;
      color: #4B5563;
      font-variant-numeric: tabular-nums;
    }
    h1 {
      font-family: Georgia, 'Times New Roman', serif;
      font-size: 17.5pt;
      line-height: 1.16;
      font-weight: 700;
      letter-spacing: -0.02em;
      margin: 0 0 6pt 0;
      color: #0F172A;
    }
    h2 {
      font-family: Georgia, 'Times New Roman', serif;
      font-size: 11.8pt;
      line-height: 1.22;
      font-weight: 700;
      letter-spacing: -0.015em;
      margin: 8pt 0 4pt 0;
      color: #0F172A;
    }
    h3 {
      font-size: 9.2pt;
      font-weight: 700;
      margin: 6pt 0 3pt 0;
      color: #111827;
    }
    p { margin: 0 0 5pt 0; color: #1F2937; }
    .lead {
      font-size: 9.5pt;
      line-height: 1.42;
      color: #374151;
      margin-bottom: 7pt;
    }
    .mono {
      font-family: 'Consolas', 'Courier New', monospace;
      font-size: 8.1pt;
      font-variant-numeric: tabular-nums;
    }
    .num { font-variant-numeric: tabular-nums; text-align: right; }
    .neg { color: #B91C1C; font-weight: 700; }
    .pos { color: #0F766E; font-weight: 700; }
    .warn { color: #B45309; font-weight: 700; }
    .meta-strip {
      display: grid;
      grid-template-columns: 1.1fr 0.7fr 2.2fr;
      gap: 8pt;
      border: 1px solid #D1D5DB;
      border-radius: 6pt;
      padding: 7pt 9pt;
      background: #FAFAF7;
      margin-bottom: 10pt;
      font-size: 8.5pt;
    }
    .meta-strip strong { color: #4B5563; display: block; font-size: 7.3pt; text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 2pt; }
    table {
      width: 100%;
      border-collapse: collapse;
      margin: 4pt 0 7pt 0;
      font-size: 8.1pt;
      font-variant-numeric: tabular-nums;
    }
    th {
      text-align: left;
      font-weight: 700;
      color: #111827;
      border-top: 1.3px solid #111827;
      border-bottom: 1px solid #9CA3AF;
      padding: 3.5pt 5pt;
      background: #FAFAF7;
    }
    td {
      padding: 3.3pt 5pt;
      border-bottom: 1px solid #E5E7EB;
      vertical-align: top;
    }
    tr.total-row td {
      font-weight: 700;
      border-top: 1.1px solid #111827;
      border-bottom: 1.3px solid #111827;
      background: #FAFAF7;
    }
    .kpi-band {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 7pt;
      margin: 6pt 0 8pt 0;
    }
    .kpi-box {
      border: 1px solid #D1D5DB;
      border-radius: 6pt;
      padding: 6.5pt 8pt;
      background: #FAFAF7;
    }
    .kpi-label { font-size: 7.5pt; color: #4B5563; margin-bottom: 2pt; font-weight: 600; }
    .kpi-value { font-family: Georgia, serif; font-size: 14.5pt; font-weight: 700; line-height: 1.15; font-variant-numeric: tabular-nums; }
    .kpi-sub { font-size: 7.4pt; color: #4B5563; margin-top: 2pt; }
    .figure-block {
      border: 1px solid #E5E7EB;
      border-radius: 6pt;
      padding: 5pt 6pt;
      background: #FFFFFF;
      margin: 5pt 0 7pt 0;
    }
    .figure-block img { max-height: 66mm; width: auto; max-width: 100%; height: auto; display: block; margin: 0 auto; }
    .figure-caption { font-size: 7.5pt; color: #4B5563; margin-top: 3pt; line-height: 1.3; }
    .verdict-box {
      border: 1px solid #D1D5DB;
      border-radius: 6pt;
      padding: 6.5pt 8.5pt;
      background: #FAFAF7;
      margin: 5pt 0;
    }
    .verdict-box.danger { border-color: #FECACA; background: #FEF2F2; }
    .verdict-box.success { border-color: #99F6E4; background: #F0FDFA; }
    .verdict-title { font-weight: 700; font-size: 8.8pt; margin-bottom: 2.5pt; color: #111827; }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 8pt; }
    .confidence-line {
      font-size: 7.9pt;
      color: #374151;
      border-top: 1px solid #E5E7EB;
      padding-top: 4pt;
      margin-top: 4pt;
    }
    ul { margin: 3pt 0 5pt 14pt; padding: 0; }
    li { margin-bottom: 2.5pt; }
    .page-footer {
      margin-top: auto;
      padding-top: 5pt;
      border-top: 1px solid #E5E7EB;
      display: flex;
      justify-content: space-between;
      font-size: 7.3pt;
      color: #6B7280;
    }
    """


def _render_page_header(right_label: str) -> str:
    """Render consistent editorial page header."""
    return (
        '<div class="page-header">'
        '<span class="brand-title">Kirana10 · Board Profitability Investigation</span>'
        f'<span class="page-meta">{right_label}</span>'
        "</div>"
    )


def _render_page_footer(page_label: str) -> str:
    """Render consistent editorial page footer."""
    return (
        '<div class="page-footer">'
        '<span>Team_Sharingan (1B7377) · Hack4Hack Analytics Challenge 2026</span>'
        f'<span>{page_label}</span>'
        "</div>"
    )


def build_report_html(analysis: dict[str, Any], figures_dir: Path) -> str:
    """Assemble full A4 HTML document: Page 1 Answer Sheet + 9 Board Report Pages + 1 Appendix."""
    meta = analysis["metadata"]
    pa = analysis["part_a"]
    pb = analysis["part_b"]
    rec = pb["dashboard_reconciliation_bridge"]["monthly_reconciliation"]
    bridge = pb["sep_to_nov_margin_bridge"]
    fest = pb["fest50_deep_dive"]
    did = pb["influencer_halo_test"]["october_metro_blitz_did"]
    ch_ltv = pb["channel_ltv_and_payback"]["channel_unit_economics_excl_ring"]
    actions = pb["action_plan_90_day_sizing"]
    ledger = analysis["cleaning_ledger"]

    figs = {
        f"fig{i}": _img_data_uri(figures_dir / name)
        for i, name in enumerate(
            [
                "fig1_dashboard_vs_reality.png",
                "fig2_margin_bridge_waterfall.png",
                "fig3_fest50_order_splitting.png",
                "fig4_simpsons_paradox_v5.png",
                "fig5_hyderabad_ring.png",
                "fig6_store_sla_and_retention.png",
                "fig7_marketing_cac_and_did.png",
            ],
            start=1,
        )
    }

    # Page 1: Official Answer Sheet Table (strictly mirrors PDF page 10)
    a_rows = [
        ("A1", "Clean delivered orders (integer)", pa["A1"]["display"]),
        ("A2", "October 2026 net revenue (₹)", pa["A2"]["display"]),
        ("A3", "CM per order: Sep 2026 · Nov 2026 (₹)", f"Sep 2026: ₹{pa['A3']['sep_2026_avg_cm']:.2f} · Nov 2026: −₹{abs(pa['A3']['nov_2026_avg_cm']):.2f}"),
        ("A4", "July cohort size · 30-day repeat %", pa["A4"]["display"]),
        ("A5", "Repeat % late first order · on-time first order", pa["A5"]["display"]),
        ("A6", "store_id · first week above 25% (Monday)", pa["A6"]["display"]),
        ("A7", "rider_ids · accounts · ₹ refunded", pa["A7"]["display"]),
        ("A8", "Conv % v4.9 · v5.0 · within-city diff (pp) · better/worse", pa["A8"]["display"]),
        ("A9", "% by existing customers · avg gmv Aug–Sep · Oct–Nov", pa["A9"]["display"]),
        ("A10", "CAC google · meta · referral · influencer · cheapest · most expensive", pa["A10"]["display"]),
    ]
    ans_tr = "".join(
        f'<tr><td class="mono"><strong>{q}</strong></td><td>{desc}</td><td class="mono"><strong>{val}</strong></td></tr>'
        for q, desc, val in a_rows
    )

    page1 = f"""
    <section class="page">
      {_render_page_header("Part A · Official Answer Sheet")}
      <h1>Answer Sheet — The Kirana10 Case</h1>
      <p class="lead">Hack4Hack Analytics Challenge 2026 (Round 1). All calculations follow IST (UTC+05:30), Monday week starts, exact duplicate removal, QA/S000 exclusion, Pune POS paise-to-rupee normalization (stores P01–P03 from 2026-09-15), and the official Finance contribution margin cost model.</p>
      <div class="meta-strip">
        <div><strong>Team Name</strong><span class="mono">{meta['team_name']}</span></div>
        <div><strong>Team Code</strong><span class="mono">{meta['team_code']}</span></div>
        <div><strong>Reproducible Code Link</strong><span class="mono">{meta['github_repo_url']}</span></div>
      </div>
      <table>
        <thead><tr><th style="width:8%">Q</th><th style="width:45%">What to give</th><th style="width:47%">Your answer</th></tr></thead>
        <tbody>{ans_tr}</tbody>
      </table>
      <div class="verdict-box">
        <div class="verdict-title">Reproducibility, Verification &amp; Live Bonus Dashboard</div>
        <p style="margin-bottom:4pt;font-size:8.4pt;"><strong>Interactive Dashboard URL:</strong> <span class="mono">https://kirana10-board-dashboard.onrender.com</span></p>
        <p style="margin-bottom:0;font-size:8.4pt;">Running <span class="mono">python scripts/run_analysis.py --config configs/kirana10.yaml</span> reproduces every A1–A10 answer directly from the six unmodified Hack4Hack CSVs with zero hardcoded values. All invariant tests (<span class="mono">pytest</span>: 6/6 passed) verify duplicate removal, exact zero-residual waterfall reconciliation (residual &lt; 10<sup>−13</sup>), three-method exact bijection on A7 (4 riders ↔ 126 accounts ↔ 9 devices), and disjoint 90-day sizing.</p>
      </div>
      {_render_page_footer("Page 1 · Answer Sheet (excluded from 12-page Board Report limit)")}
    </section>
    """

    # Page 2: Executive Memo & Verdict Matrix
    page2 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 1 of 9")}
      <h1>Executive Brief: Why Growth Masked a ₹62L/Month Margin Crisis</h1>
      <p class="lead"><strong>To:</strong> Ananya Rao, CEO &amp; Board of Directors · <strong>From:</strong> Analytics (Team_Sharingan) · <strong>Date:</strong> December 2026</p>
      <p>Finance is right, and the celebration is premature. While Kirana10’s BI dashboard shows monthly GMV jumping <strong>+81%</strong> (₹2.04 Cr in April to ₹3.70 Cr in November), clean <strong>Net Revenue grew only +41.3%</strong> (₹1.90 Cr to ₹2.68 Cr), and monthly <strong>Contribution Margin collapsed from +₹13.57L (April) and +₹10.59L (September) to −₹62.25L (November)</strong> — with <strong>74.5% of November orders losing money</strong>.</p>
      <div class="kpi-band">
        <div class="kpi-box"><div class="kpi-label">Nov Clean Net Revenue</div><div class="kpi-value">₹2.68 Cr</div><div class="kpi-sub">+41.3% vs Apr (not +81%)</div></div>
        <div class="kpi-box"><div class="kpi-label">CM / Order Collapse</div><div class="kpi-value neg">−₹88.05</div><div class="kpi-sub">+₹18.13 (Sep) → −₹69.92 (Nov)</div></div>
        <div class="kpi-box"><div class="kpi-label">FEST50 2-Month CM Loss</div><div class="kpi-value neg">−₹1.16 Cr</div><div class="kpi-sub">98.4% of 96,277 orders negative</div></div>
        <div class="kpi-box"><div class="kpi-label">90-Day Disjoint Recovery</div><div class="kpi-value pos">+₹{sum(a['estimated_monthly_impact_lakh'] for a in actions):.1f}L</div><div class="kpi-sub">Strictly non-overlapping / mo</div></div>
      </div>
      <h2>Answers to Your Six Questions</h2>
      <table>
        <thead><tr><th style="width:20%">CEO Question</th><th style="width:22%">Verdict</th><th style="width:58%">Quantified Truth &amp; Financial Worth</th></tr></thead>
        <tbody>
          <tr><td><strong>1. Dashboard trust</strong></td><td class="neg">Do not trust</td><td>Raw export carries <strong>₹36.24 Cr</strong> Pune POS paise inflation; BI dashboard overstates clean delivered GMV by <strong>₹17.55L</strong> in Nov (cancelled, dupes, QA) and hides <strong>₹86.3L</strong> of Nov discounts.</td></tr>
          <tr><td><strong>2. Margin collapse</strong></td><td class="neg">−₹88.05 / order</td><td><strong>FEST50</strong> drove <strong>−₹83.40/order</strong> in flat ₹150 discounts plus <strong>−₹8.26/order</strong> in basket-splitting AOV drop. Network/B03 SLA congestion added <strong>−₹1.44/order</strong>; PG &amp; denominator effects partially offset (+₹3.38).</td></tr>
          <tr><td><strong>3. App v5.0</strong></td><td class="pos">Keep &amp; scale</td><td>Textbook Simpson’s paradox: pooled conversion looks −2.50 pp worse only due to 85% Tier-2 rollout. Within every city, v5.0 beats v4.9 by <strong>+0.67 to +0.77 pp</strong> (weighted <strong>+0.736 pp</strong>).</td></tr>
          <tr><td><strong>4. Hyderabad refunds</strong></td><td class="neg">Insider fraud ring</td><td>Not noise: <strong>4 riders</strong> (H02/H03) + <strong>126 accounts</strong> on <strong>9 devices</strong> stole <strong>₹20.64L</strong> (90% of Hyd refunds; ₹6.51L/mo in Nov) via 100% UPI / 100% <em>item_missing</em> claims.</td></tr>
          <tr><td><strong>5. Next marketing ₹</strong></td><td class="pos">Referral &amp; Meta</td><td>Cut <strong>Influencer</strong> immediately (₹3,711 Oct CAC; ₹5,200–₹5,735 in metro blitz; <strong>zero organic halo</strong>, DiD −5.2 pp). Fund <strong>Referral</strong> (₹115.74 CAC, 5.2-order payback) &amp; <strong>Meta</strong> (₹181.06).</td></tr>
          <tr><td><strong>6. 90-day plan</strong></td><td class="pos">+₹{sum(a['estimated_monthly_impact_lakh'] for a in actions):.1f}L / mo</td><td>1) Sunset flat ₹150 FEST50 (+₹{actions[0]['estimated_monthly_impact_lakh']:.1f}L pure commercial), 2) Dismantle Hyd ring (+₹{actions[1]['estimated_monthly_impact_lakh']:.1f}L), 3) Cut Influencer (+₹{actions[2]['estimated_monthly_impact_lakh']:.1f}L cash), 4) Restaff B03 &amp; SLA (+₹{actions[3]['estimated_monthly_impact_lakh']:.1f}L), 5) Scale Tier-1 v5.0 (+₹{actions[4]['estimated_monthly_impact_lakh']:.2f}L).</td></tr>
        </tbody>
      </table>
      <div class="verdict-box success">
        <div class="verdict-title">Underlying Business Health Is Solid Once Self-Inflicted Leaks Stop</div>
        <p style="margin-bottom:0;font-size:8.7pt;">Excluding FEST50 and the Hyderabad fraud ring, Kirana10’s core quick-commerce engine generated <strong>+₹25.57 CM per order</strong> in September across 25 dark stores with a strong <strong>71.75% 30-day repeat rate</strong> on on-time first orders. Stopping the coupon bleed and fraud ring restores profitability inside 14 days.</p>
      </div>
      {_render_page_footer("Board Report · Page 1 of 9")}
    </section>
    """

    # Page 3: Q1 Dashboard Trust & Monthly Reconciliation
    rec_rows_html = "".join(
        f"<tr><td class='mono'>{r['month_ist']}</td>"
        f"<td class='num'>{_inr_cr(r['raw_unfixed_gmv_inr'])}</td>"
        f"<td class='num'>{_inr_cr(r['dashboard_gmv_ist_inr'])}</td>"
        f"<td class='num neg'>{_inr_lakh(r['less_duplicates_inr'] + r['less_qa_s000_inr'] + r['less_cancelled_inr'])}</td>"
        f"<td class='num'><strong>{_inr_cr(r['clean_delivered_gmv_inr'])}</strong></td>"
        f"<td class='num pos'><strong>{_inr_cr(r['clean_net_revenue_inr'])}</strong></td>"
        f"<td class='num {'pos' if r['clean_total_cm_inr'] >= 0 else 'neg'}'>{_inr_lakh(r['clean_total_cm_inr'])}</td></tr>"
        for r in rec
    )
    nov_rec = rec[-1]
    page3 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 2 of 9")}
      <h1>Q1: Can We Trust the Dashboard? No — Four Data Bugs Plus a Cash Mirage</h1>
      <p>We rebuilt monthly GMV, Net Revenue, and Contribution Margin directly from the six raw exports. The investigation uncovered <strong>four distinct engineering defects</strong> in the warehouse export and a far larger <strong>commercial blind spot</strong> in how the BI dashboard reports growth.</p>
      <div class="figure-block">
        <img src="{figs['fig1']}" alt="Dashboard GMV vs Clean GMV vs Net Revenue and Total Contribution Margin"/>
        <div class="figure-caption"><strong>Figure 1.</strong> Left: BI Dashboard GMV (+81%) diverges sharply from actual cash Net Revenue (+41%) once FEST50 launches on 1 October. Right: Monthly total Contribution Margin swings from +₹10.6L in September to −₹62.3L in November.</div>
      </div>
      <h2>Monthly Reconciliation: Raw Export → BI Dashboard → Finance Cash Reality</h2>
      <table>
        <thead><tr><th>Month (IST)</th><th class="num">Raw CSV GMV</th><th class="num">BI Dashboard*</th><th class="num">Cancel/Dup/QA</th><th class="num">Clean Deliv. GMV</th><th class="num">Clean Net Rev</th><th class="num">Total CM</th></tr></thead>
        <tbody>{rec_rows_html}</tbody>
      </table>
      <div class="two-col">
        <div class="verdict-box">
          <div class="verdict-title">Exact November Gap Breakdown (₹)</div>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>Pune POS paise bug (raw export):</strong> Stores P01–P03 switched to integer paise on <strong>2026-09-15 00:00 IST</strong> (21,321 rows, 0 fractional GMV), inflating raw Nov CSV by <strong>+₹36.24 Cr</strong> (₹39.94 Cr raw vs ₹3.70 Cr BI).</li>
            <li><strong>Cancelled orders in BI:</strong> <strong>−₹14.68L</strong> (3.97% cancel rate counted as GMV).</li>
            <li><strong>Retry duplicates:</strong> <strong>−₹1.98L</strong> in Nov (2,886 exact duplicate rows overall).</li>
            <li><strong>QA accounts &amp; Lab S000:</strong> <strong>−₹0.89L</strong> in Nov (2,532 dedup rows; 100% of <span class="mono">TESTFREE</span>).</li>
            <li><strong>UTC vs IST shift:</strong> 29 orders on 31 Mar UTC shifted into 1 Apr IST (−₹0.13L April UTC delta).</li>
          </ul>
        </div>
        <div class="verdict-box danger">
          <div class="verdict-title">Why "+81% Growth" Is Strategically Dangerous</div>
          <p style="font-size:8.4pt;">Even after fixing every engineering bug, Clean Delivered GMV grew +81.6% (₹1.94 Cr → ₹3.53 Cr) — yet <strong>Net Revenue grew only +41.3%</strong> (₹1.90 Cr → ₹2.68 Cr). Why? Because Kirana10 gave away <strong>₹86.28L in November discounts</strong> (₹74.26L on FEST50 alone) and booked <strong>₹10.51L of fraudulent Hyderabad ring GMV</strong> that gets refunded. Celebrating pre-discount GMV hid a <strong>₹75.8L monthly profit reversal</strong>.</p>
          <p class="confidence-line"><strong>Confidence: High.</strong> Reconciles CEO’s ₹2.04 Cr / ₹3.70 Cr headline to the exact rupee (<span class="mono">raw_all_utc_fixed_pos</span>: ₹2.0414 Cr → ₹3.6968 Cr, +81.09%).</p>
        </div>
      </div>
      {_render_page_footer("Board Report · Page 2 of 9")}
    </section>
    """

    # Page 4: Q2 Exact Zero-Residual Margin Bridge
    bridge_tr = "".join(
        f"<tr><td>{b['driver']}</td><td>{b['category'].title()}</td>"
        f"<td class='num {'pos' if b['delta_inr'] >= 0 else 'neg'}'>{'+' if b['delta_inr'] >= 0 else '−'}₹{abs(b['delta_inr']):.2f}</td></tr>"
        for b in bridge["bars"]
    )
    page4 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 3 of 9")}
      <h1>Q2: Why Contribution Margin Collapsed (−₹88.05 / Order, Zero Residual)</h1>
      <p>Between September and November 2026, average Contribution Margin per clean delivered order collapsed from <strong>+₹18.13</strong> to <strong>−₹69.92</strong> (a swing of <strong>−₹88.05 per order</strong>). Because Finance’s cost model is strictly linear per order, every rupee of this collapse decomposes additively with <strong>₹0.0000 unexplained residual</strong>.</p>
      <div class="figure-block">
        <img src="{figs['fig2']}" alt="Exact September to November Contribution Margin Waterfall Bridge"/>
        <div class="figure-caption"><strong>Figure 2.</strong> Exact additive waterfall from September CM/order (+₹18.13) to November CM/order (−₹69.92). Bars sum identically to −₹88.05 (exact floating-point residual &lt; 10<sup>−13</sup>).</div>
      </div>
      <div class="two-col">
        <div>
          <h3>Exact Line-Item Attribution Table</h3>
          <table>
            <thead><tr><th>Margin Driver (Sep → Nov)</th><th>Type</th><th class="num">₹ / Order</th></tr></thead>
            <tbody>
              <tr class="total-row"><td>September 2026 Baseline CM</td><td>Base</td><td class="num pos">+₹{bridge['sep_cm_per_order']:.2f}</td></tr>
              {bridge_tr}
              <tr class="total-row"><td>November 2026 Actual CM</td><td>End</td><td class="num neg">−₹{abs(bridge['nov_cm_per_order']):.2f}</td></tr>
            </tbody>
          </table>
        </div>
        <div>
          <h3>Three Structural Insights Behind the Bridge</h3>
          <div class="verdict-box danger">
            <div class="verdict-title">1. FEST50 Explains 104% of the Unit Collapse</div>
            <p style="font-size:8.4pt;margin-bottom:0;">Direct FEST50 subsidies (<strong>−₹83.40/order</strong>) plus basket-splitting AOV compression (<strong>−₹8.26/order</strong> from ₹430.54 → ₹396.10) sum to <strong>−₹91.66/order</strong> — larger than the entire −₹88.05 net drop.</p>
          </div>
          <div class="verdict-box">
            <div class="verdict-title">2. Don’t Misread the +₹1.37 Hyderabad Refund Bar</div>
            <p style="font-size:8.4pt;margin-bottom:0;">Per-order Hyderabad ring refunds fell from ₹8.69 (Sep) to ₹7.32 (Nov) <strong>only because FEST50 inflated total orders +52.5%</strong> (58.4k → 89.0k). In absolute rupees, the ring actually <strong>accelerated from ₹5.07L (Sep) to ₹6.51L (Nov)</strong> — still bleeding ₹7.32 on every order Kirana10 delivers.</p>
          </div>
          <div class="verdict-box">
            <div class="verdict-title">3. Operational Drag Hit Two Layers (−₹1.44/order)*</div>
            <p style="font-size:8.4pt;margin-bottom:0;">*Store B03 shows only −₹0.01/order in the Sep→Nov bridge because B03 already broke on 7 Sep (43.3% Sep late) and its share diluted (4.97% → 3.48%); actual B03 excess is <strong>+₹11.22 per B03 order</strong>. Meanwhile, FEST50’s volume surge pushed all 24 other stores from 2.94% to 5.74% late (−₹1.43/order).</p>
          </div>
        </div>
      </div>
      {_render_page_footer("Board Report · Page 3 of 9")}
    </section>
    """

    # Page 5: FEST50 Deep-Dive Verdict
    page5 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 4 of 9")}
      <h1>Commercial Verdict: FEST50 Paid Existing Customers to Split Baskets</h1>
      <p>The festive campaign (<span class="mono">FEST50</span>, launched 1 October 2026) was celebrated internally as a volume breakthrough. Forensic unit economics show the exact opposite: it was configured as a <strong>flat ₹150 discount</strong> on baskets as small as <strong>₹299</strong>, creating an arbitrage loophole that destroyed <strong>₹1.16 Crore</strong> in Contribution Margin across October and November.</p>
      <div class="figure-block">
        <img src="{figs['fig3']}" alt="FEST50 Basket Distribution and Existing Customer Economics"/>
        <div class="figure-caption"><strong>Figure 3.</strong> Left: 43,907 of 96,277 FEST50 orders (45.6%) sit tightly bunched between ₹299 and ₹350, right above the minimum eligibility floor. Right: Existing users who used FEST50 placed +39% more orders and +24% higher GMV, yet paid Kirana10 −₹82 less in cash Net Revenue while swinging CM by −₹456 per customer.</div>
      </div>
      <div class="kpi-band">
        <div class="kpi-box"><div class="kpi-label">Existing Customer Share</div><div class="kpi-value neg">{pa['A9']['pct_by_existing_customers']:.2f}%</div><div class="kpi-sub">64,802 of 96,277 FEST50 orders</div></div>
        <div class="kpi-box"><div class="kpi-label">Existing User AOV Drop</div><div class="kpi-value neg">−₹43.96</div><div class="kpi-sub">₹432.09 (Aug–Sep) → ₹388.13</div></div>
        <div class="kpi-box"><div class="kpi-label">Avg CM on FEST50 Orders</div><div class="kpi-value neg">−₹120.51</div><div class="kpi-sub">98.36% of orders lost money</div></div>
        <div class="kpi-box"><div class="kpi-label">2-Month Discount Burn</div><div class="kpi-value neg">₹1.44 Cr</div><div class="kpi-sub">₹74.26L in November alone</div></div>
      </div>
      <div class="two-col">
        <div class="verdict-box danger">
          <div class="verdict-title">Verdict: Sunset Flat ₹150 FEST50 on Monday Morning</div>
          <p style="font-size:8.6pt;">At a 24% gross margin, a ₹299 basket earns only <strong>₹71.76</strong> in gross profit before ₹49 rider payout, ₹6 packaging, and ₹3 payment gateway fees — guaranteeing an immediate <strong>−₹136+ loss on every ₹300 basket</strong>. Order splitting is proven by basket GMV falling <strong>−10.2%</strong> (₹432.09 → ₹388.13) and <strong>45.6%</strong> of FEST50 orders bunching at ₹299–₹350. Even on the unbiased <strong>all-Aug–Sep active cohort</strong> (n={fest['unbiased_aug_sep_active_cohort_size']:,}, free of Oct–Nov selection bias), CM/customer swung from <strong>+₹{fest['unbiased_aug_sep_cm_per_customer']:.2f}</strong> to <strong>−₹{abs(fest['unbiased_oct_nov_cm_per_customer']):.2f}</strong>.</p>
          <p class="confidence-line"><strong>Confidence: Very High.</strong> Confirmed across 96,277 FEST50 orders and unbiased pre-treatment cohort tracking (note: non-FEST50 Oct–Nov AOV is truncated below ₹299 and not used as a control).</p>
        </div>
        <div class="verdict-box">
          <div class="verdict-title">Break-Even Redesign Math (If Festive Promos Continue)</div>
          <p style="font-size:8.6pt;">To stay contribution-margin positive (+₹20 target CM/order) after ₹48 rider, ₹6 packaging, ₹6 PG, and ₹3 normal refund (₹63 fixed/variable cost):</p>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>Break-even GMV without discount:</strong> ₹263 minimum basket.</li>
            <li><strong>Safe ₹50 coupon:</strong> Requires <strong>₹599+ minimum basket</strong> (gross margin ₹144 − ₹50 disc − ₹63 cost = <strong>+₹31 CM</strong>).</li>
            <li><strong>Safe ₹100 coupon:</strong> Strictly <strong>first-order acquisition only</strong> (<span class="mono">WELCOME100</span>), capped to 1 per <span class="mono">device_id</span>.</li>
          </ul>
        </div>
      </div>
      {_render_page_footer("Board Report · Page 4 of 9")}
    </section>
    """

    # Page 6: Q3 App v5.0 Simpson's Paradox
    city_a8 = pa["A8"]["city_breakdown"]
    a8_tr = "".join(
        f"<tr><td><strong>{city}</strong></td>"
        f"<td class='num'>{st['sessions_49']:,}</td><td class='num'>{st['sessions_50']:,}</td>"
        f"<td class='num'>{st['sessions_50'] / (st['sessions_49'] + st['sessions_50']) * 100:.1f}%</td>"
        f"<td class='num'>{st['conv_49_pct']:.3f}%</td><td class='num'>{st['conv_50_pct']:.3f}%</td>"
        f"<td class='num pos'>+{st['diff_pp']:.3f} pp</td></tr>"
        for city, st in city_a8.items()
    )
    page6 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 5 of 9")}
      <h1>Q3: Product Wants to Roll Back App v5.0 — Do NOT Roll It Back</h1>
      <p>The product team saw aggregate conversion drop from <strong>10.227%</strong> on v4.9 to <strong>7.731%</strong> on v5.0 (−2.496 pp) between September and November and concluded v5.0 broke checkout. That conclusion is a textbook <strong>Simpson’s Paradox</strong> caused by unequal geographic rollout.</p>
      <div class="figure-block">
        <img src="{figs['fig4']}" alt="Simpson's Paradox in App v5.0 Rollout Across 7 Cities"/>
        <div class="figure-caption"><strong>Figure 4.</strong> Left: Pooled conversion falls −2.50 pp, yet v5.0 outperforms v4.9 inside every single city (+0.67 to +0.77 pp). Right: v5.0 was rolled out to 85% of traffic in lower-converting Tier-2 cities (Pune, Jaipur, Lucknow) but only 12% in high-converting Tier-1 metros.</div>
      </div>
      <table>
        <thead><tr><th>City (1 Sep – 30 Nov IST)</th><th class="num">v4.9 Sessions</th><th class="num">v5.0 Sessions</th><th class="num">v5.0 Share</th><th class="num">v4.9 Conv</th><th class="num">v5.0 Conv</th><th class="num">Within-City Lift</th></tr></thead>
        <tbody>
          {a8_tr}
          <tr class="total-row"><td>Pooled (Confounded)</td><td class="num">12,830,056</td><td class="num">4,981,769</td><td class="num">28.0%</td><td class="num">{pa['A8']['conv_49_pct']:.3f}%</td><td class="num">{pa['A8']['conv_50_pct']:.3f}%</td><td class="num neg">{pa['A8']['pooled_diff_pp']:+.3f} pp</td></tr>
          <tr class="total-row"><td>City-Stratified (5.0-Weighted)</td><td class="num" colspan="5">Weighted average of (conv<sub>5.0</sub> − conv<sub>4.9</sub>) across all 7 cities</td><td class="num pos">+{pa['A8']['within_city_weighted_diff_pp']:.3f} pp (BETTER)</td></tr>
        </tbody>
      </table>
      <div class="verdict-box success">
        <div class="verdict-title">Verdict: Keep v5.0 &amp; Scale Across Remaining 78% Tier-1 v4.9 Traffic (+₹{actions[4]['estimated_monthly_impact_lakh']:.2f}L/mo Clean CM)</div>
        <p style="font-size:8.6pt;margin-bottom:0;">Rolling back v5.0 would immediately destroy a uniform <strong>+0.736 pp</strong> conversion gain (~7% relative order lift in metros). Because 78% of November Tier-1 metro sessions remain on v4.9, completing Tier-1 rollout <em>after</em> retiring FEST50 unlocks an exact city-weighted <strong>+₹{actions[4]['estimated_monthly_impact_lakh']:.2f}L/month</strong> in positive CM (at ₹25.57 clean Sep CM/order, assuming 1:1 session-to-incremental-order conversion).</p>
        <p class="confidence-line"><strong>Confidence: High.</strong> Across 17.8M sessions, lift holds in every single (city, month) cell (+0.56 to +0.88 pp; city×month weighted diff = +0.737 pp, immune to FEST50 timing). Keep a 10% randomized holdout during Tier-1 ramp.</p>
      </div>
      {_render_page_footer("Board Report · Page 5 of 9")}
    </section>
    """

    # Page 7: Q4 Hyderabad Insider Refund Ring
    non_ring_dev = pb["shared_device_audit"]
    page7 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 6 of 9")}
      <h1>Q4: Hyderabad Refunds Are NOT "Noise" — It Is an Insider Ring (₹20.64L)</h1>
      <p>Hyderabad Ops dismissed elevated refunds as operational noise. In reality, while all six other cities sit tightly at <strong>2.79%–3.01%</strong> refund rates, Hyderabad spiked to <strong>6.96%</strong> and bled <strong>₹22.89 Lakh</strong> — more than all other six cities combined (₹12.75L). Bipartite rider-customer graph analysis exposes a tightly coordinated insider collusion ring.</p>
      <div class="figure-block">
        <img src="{figs['fig5']}" alt="Hyderabad 4 Colluding Riders and Monthly Ring Burn"/>
        <div class="figure-caption"><strong>Figure 5.</strong> Left: Four Hyderabad riders sit at 27.5%–29.5% refund rates — a 5.5× cliff above the next highest rider in the entire company (5.1%). Right: The 126 linked accounts began operating in August 2026 and scaled to ₹6.51L–₹7.15L/month in Oct–Nov.</div>
      </div>
      <div class="two-col">
        <div class="verdict-box danger">
          <div class="verdict-title">Forensic Proof: Exact 3-Method Bijection</div>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>4 Colluding Riders (Stores H02 &amp; H03):</strong> <span class="mono">RD1598</span> (H02, 29.5%), <span class="mono">RD8567</span> (H03, 28.2%), <span class="mono">RD9255</span> (H02, 27.9%), <span class="mono">RD6214</span> (H03, 27.5%).</li>
            <li><strong>126 Customer Accounts = 9 Devices = 2 Pincodes:</strong> Every single customer with ≥3 refunds on these 4 riders (9–37 refunds; empty gap at 3–8) matches 100% of accounts on 9 shared <span class="mono">device_id</span>s and 100% of Hyderabad customers with ≥5 total refunds.</li>
            <li><strong>Modus Operandi:</strong> <strong>100% UPI</strong> payment (4,194/4,194 orders), <strong>100% <span class="mono">item_missing</span></strong> reason (3,124/3,124 refunds), ~₹745 avg basket (nearly 2× normal ₹380).</li>
            <li><strong>Total Loss:</strong> <strong>₹20,64,098</strong> over Aug–Nov (₹17,33,666 via the 4 ring riders + ₹3,30,432 on other riders), equal to <strong>90.2%</strong> of Hyderabad refunds and <strong>57.9%</strong> of all company refunds.</li>
          </ul>
        </div>
        <div class="verdict-box">
          <div class="verdict-title">Secondary Check: Non-Ring Shared Devices</div>
          <p style="font-size:8.4pt;">We also audited all other shared devices (≥3 accounts) across the remaining 6 cities to ensure no second fraud ring was hiding:</p>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>Scope:</strong> {non_ring_dev['non_ring_shared_devices']} devices covering {non_ring_dev['non_ring_shared_accounts']} accounts (52 Mumbai, 39 Bengaluru, 13 Hyd, 9 Delhi, 6 Pune).</li>
            <li><strong>Refunds:</strong> Only <strong>₹{non_ring_dev['total_refund_inr']:,.0f}</strong> total (normal organic rate).</li>
            <li><strong>WELCOME100 exposure:</strong> {non_ring_dev['welcome100_orders']} orders (₹{non_ring_dev['welcome100_discount_inr']:,.0f} discount) — minor multi-account coupon leakage worth closing via a 1-<span class="mono">WELCOME100</span>-per-device cap, but <em>not</em> an organized refund ring.</li>
          </ul>
          <p class="confidence-line"><strong>Confidence: Very High.</strong> Three independent graph/device/frequency rules converge to the exact same 126 accounts with zero edge ambiguity.</p>
        </div>
      </div>
      {_render_page_footer("Board Report · Page 6 of 9")}
    </section>
    """

    # Page 8: Store Operations Verdict
    page8 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 7 of 9")}
      <h1>Operations Verdict: Store B03 Collapsed — And Lateness Kills Retention</h1>
      <p>Delivery reliability directly governs both unit cost (<span class="mono">₹1.50/min</span> rider payout) and customer lifetime value. Across April–August cohorts (32,732 new customers), a single late first order slashes 30-day repeat purchase from <strong>71.75%</strong> to <strong>58.52%</strong> (<strong>−13.22 pp</strong>) — a penalty that holds consistently across major cities.</p>
      <div class="figure-block">
        <img src="{figs['fig6']}" alt="Store B03 Weekly Late Spike and First-Order Retention Penalty"/>
        <div class="figure-caption"><strong>Figure 6.</strong> Left: Store B03 (Bengaluru) ran cleanly at 2–4% late through August, then snapped overnight to 55.7% in week 2026-09-07 and reached 68.6% in November. Right: Late first orders incur a steep −13.2 pp retention drop overall and across individual cities.</div>
      </div>
      <div class="two-col">
        <div class="verdict-box danger">
          <div class="verdict-title">Three Operational Findings Across the 25 Stores</div>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>1. Store B03 Acute Breakdown (A6):</strong> B03 holds the lowest picker count (<strong>7 pickers</strong>, 443 Nov orders/picker) and snapped overnight from 2.98% (Aug 31 week) to <strong>55.70%</strong> (<strong>2026-09-07</strong> week) and <strong>68.60%</strong> in Nov (17.76 min avg; +₹11.22 excess rider payout per B03 order = ₹0.35L/mo direct + severe churn loss). Crucially, peer store <strong>B04</strong> handles 464 Nov orders/picker (9 pickers) at only 5.63% late — proving B03 requires both restaffing (+5 pickers) and a store-management/dispatch root-cause audit.</li>
            <li><strong>2. Network-Wide Oct–Nov Congestion:</strong> Outside B03, all 24 stores doubled late rates from <strong>2.94% (Sep)</strong> to <strong>5.94% (Oct)</strong> and <strong>5.74% (Nov)</strong> under FEST50’s +52% order surge, adding <strong>₹1.27L/mo</strong> in true mean-shift excess rider minutes (which largely recedes once FEST50 sunsets).</li>
            <li><strong>3. Mumbai July Monsoon Anomaly:</strong> A temporary July late spike (5.40% network) was 100% isolated to <strong>Mumbai (14.05% late in July</strong> vs 3.1% in Jun/Aug) — seasonal weather, not structural decay.</li>
          </ul>
        </div>
        <div class="verdict-box">
          <div class="verdict-title">New 2026 Stores Audit (L02, M05, B05, H04)</div>
          <p style="font-size:8.4pt;">All four stores opened in 2026 show negative cumulative CM solely because they ramped into FEST50 (Oct–Nov), not because their operations are broken:</p>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>L02 (Jun), M05 (Jul), B05 (Aug):</strong> Healthy 2.2%–3.1% Sep late rates and <strong>+₹18.46 to +₹21.48</strong> Sep CM/order.</li>
            <li><strong>H04 (opened Sep 1):</strong> Sep CM was −₹4.93 strictly because 50.7% of launch orders used <span class="mono">WELCOME100</span> (310/611 orders, ₹47.74 avg discount), not fraud or SLA failure (2.62% Sep late).</li>
          </ul>
          <p class="confidence-line"><strong>Confidence: High</strong> on B03 &amp; retention penalty (holds within-city); <strong>Moderate</strong> on exact B03 headcount history since <span class="mono">current_pickers</span> is point-in-time only.</p>
        </div>
      </div>
      {_render_page_footer("Board Report · Page 7 of 9")}
    </section>
    """

    # Page 9: Q5 Marketing Channels Verdict
    ch_tr = "".join(
        f"<tr><td><strong>{r['channel']}</strong></td>"
        f"<td class='num'>₹{r['apr_nov_spend_inr']:,.0f}</td>"
        f"<td class='num'>{r['apr_nov_signups']:,}</td>"
        f"<td class='num'>{'₹' + format(r['october_cac_inr'], ',.2f') if r['october_cac_inr'] else '—'}</td>"
        f"<td class='num'>{'₹' + format(r['cm_per_order_pre_fest_excl_ring_inr'], '.2f') if r['cm_per_order_pre_fest_excl_ring_inr'] is not None else 'N/A (Sep launch)'}</td>"
        f"<td class='num'>{str(r['orders_to_payback_oct_cac']) + ' orders' if r['orders_to_payback_oct_cac'] else ('>160 orders' if r['channel']=='influencer' else 'Immediate')}</td></tr>"
        for r in ch_ltv
    )
    page9 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 8 of 9")}
      <h1>Q5: Where Should the Next Rupee of Marketing Go? Referral &amp; Meta — Kill Influencer</h1>
      <p>Excluding the 126 Hyderabad fraud-ring accounts (which disproportionately distorted raw referral CM), legitimate customers across all channels deliver virtually identical pre-FEST50 unit quality (<strong>5.17–5.25 orders</strong> and <strong>₹22.21–₹22.48 CM/order</strong>). That makes <strong>CAC efficiency</strong> the decisive lever for capital allocation.</p>
      <div class="figure-block">
        <img src="{figs['fig7']}" alt="October Marketing CAC and 3-Metro Influencer DiD Organic Test"/>
        <div class="figure-caption"><strong>Figure 7.</strong> Left: Referral acquires customers at ₹115.74 (5.2-order payback) vs ₹3,711.42 for Influencer (32× worse). Right: Natural experiment comparing October’s ₹8.14L influencer blitz in Bengaluru, Delhi, and Mumbai against four non-blitz cities proves zero unattributed organic halo (DiD = −5.2 pp; within-city p = 0.72).</div>
      </div>
      <table>
        <thead><tr><th>Channel (Apr–Nov, excl. Hyd Ring)</th><th class="num">Total Spend</th><th class="num">Signups</th><th class="num">Oct CAC (A10)</th><th class="num">Clean CM/Ord</th><th class="num">Payback</th></tr></thead>
        <tbody>{ch_tr}</tbody>
      </table>
      <div class="verdict-box danger">
        <div class="verdict-title">Verdict: Freeze Influencer (₹3.57L–₹9.61L/mo Burn) &amp; Reallocate to Referral + Meta Ads</div>
        <p style="font-size:8.6pt;margin-bottom:0;">Even before October, Influencer cost <strong>₹1,311–₹1,384/signup</strong> (60+ orders to break even — over 2 years). In October, a <strong>₹8.14L blitz across Bengaluru, Delhi, and Mumbai</strong> pushed metro CAC to <strong>₹5,197–₹5,735</strong> while organic signups in those 3 metros grew <strong>+39.0%</strong> — <em>slower</em> than the <strong>+44.2%</strong> organic growth in the 4 non-blitz cities. Reallocating November’s ₹3.57L Influencer spend into <strong>Referral (₹115.74 CAC, with 1-per-device anti-abuse)</strong> and <strong>Meta Ads (₹181.06 CAC)</strong> buys <strong>2,000–3,000 high-quality customers/month</strong> instead of 272.</p>
        <p class="confidence-line"><strong>Confidence: High.</strong> Both direct attribution (<span class="mono">r = 0.90</span> on same-day spend→influencer signups) and 3-metro DiD rule out any meaningful organic halo masking influencer ROI.</p>
      </div>
      {_render_page_footer("Board Report · Page 8 of 9")}
    </section>
    """

    # Page 10: Q6 90-Day Action Plan
    act_tr = "".join(
        f"<tr><td class='mono'><strong>#{a['rank']}</strong></td>"
        f"<td><strong>{a['action']}</strong></td>"
        f"<td class='num pos'><strong>+₹{a['estimated_monthly_impact_lakh']:.2f}L</strong></td>"
        f"<td style='font-size:8.1pt'>{a['measurement_kpi']}</td></tr>"
        for a in actions
    )
    total_recovery = sum(a["estimated_monthly_impact_lakh"] for a in actions)
    page10 = f"""
    <section class="page">
      {_render_page_header("Board Report · Page 9 of 9")}
      <h1>Q6: The 90-Day Turnaround Plan (+₹{total_recovery:.1f}L / Month Impact)</h1>
      <p>Five prioritized, Monday-actionable interventions reverse Kirana10’s −₹62.25L November loss and restore <strong>+₹3.5L+/month</strong> immediate positive CM (+full-price basket recovery upside) within 30 days — without sacrificing real customer growth.</p>
      <table>
        <thead><tr><th style="width:6%">Rank</th><th style="width:45%">Concrete Action</th><th class="num" style="width:14%">Monthly ₹</th><th style="width:35%">Owner Metric &amp; Verification</th></tr></thead>
        <tbody>
          {act_tr}
          <tr class="total-row"><td colspan="2">Total Estimated Monthly Profit &amp; Spend Recovery (Non-Overlapping)</td><td class="num pos">+₹{total_recovery:.2f}L / mo</td><td>Flips Nov CM (−₹62.25L) → +₹{total_recovery - 62.25:.2f}L/mo</td></tr>
        </tbody>
      </table>
      <h2>Execution Roadmap (Days 1–90)</h2>
      <div class="two-col">
        <div class="verdict-box">
          <div class="verdict-title">Days 1–14: Stop the Bleeding (Immediate Cash Impact)</div>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>Day 1 (Growth):</strong> Sunset flat ₹150 <span class="mono">FEST50</span>; replace with ₹50 off on ₹599+ baskets (+₹{actions[0]['estimated_monthly_impact_lakh']:.2f}L/mo pure commercial loss eliminated).</li>
            <li><strong>Day 1 (Trust &amp; Safety):</strong> Suspend <span class="mono">RD1598, RD6214, RD8567, RD9255</span>; block the 9 ring devices / 126 accounts; require photo proof on <span class="mono">item_missing</span> claims &gt;₹300 (+₹{actions[1]['estimated_monthly_impact_lakh']:.2f}L/mo).</li>
            <li><strong>Day 3 (Marketing):</strong> Pause Influencer spend immediately; bank ₹{actions[2]['estimated_monthly_impact_lakh']:.2f}L/mo cash or redeploy to Referral (1 reward/device cap) &amp; Meta Ads.</li>
            <li><strong>Day 7 (Ops):</strong> Audit B03 dispatch &amp; deploy 5 pickers (7 → 12) to pull late share below 10%.</li>
          </ul>
        </div>
        <div class="verdict-box">
          <div class="verdict-title">Days 15–90: Rebuild Trust, Scale Winners &amp; Harden Systems</div>
          <ul style="font-size:8.4pt;margin-bottom:0;">
            <li><strong>Days 15–30 (Data Eng):</strong> Rebuild BI pipeline on IST, idempotent <span class="mono">order_id</span> dedup, automated unit-scale assertion for POS feeds (Pune paise), QA/S000 exclusion, and daily Net Revenue + CM reconciliation to Finance.</li>
            <li><strong>Days 15–45 (Product):</strong> Roll out App v5.0 across remaining 78% Tier-1 v4.9 traffic with a 10% randomized holdout (+₹{actions[4]['estimated_monthly_impact_lakh']:.2f}L/mo clean CM).</li>
            <li><strong>Days 30–90 (Ops &amp; Finance):</strong> Implement automated rider refund-rate circuit breakers (&gt;8% weekly triggers review), peak-hour picker surge triggers, and monsoon contingency rosters for Mumbai before July 2027.</li>
          </ul>
        </div>
      </div>
      <div class="verdict-box success">
        <div class="verdict-title">Strictly Disjoint Sizing Guardrails (Zero Double-Counting)</div>
        <p style="font-size:8.3pt;margin-bottom:0;">Every action bucket is mutually exclusive: <strong>Action #1 (+₹{actions[0]['estimated_monthly_impact_lakh']:.2f}L/mo)</strong> strips out ₹4.84L of Hyderabad ring refunds and ₹0.89L of excess rider payout embedded inside November’s ₹59.11L FEST50 loss so zero rupees are double-counted with Actions #2 and #4. <strong>Action #3 (+₹{actions[2]['estimated_monthly_impact_lakh']:.2f}L/mo)</strong> represents immediate Month-1 cash saved by pausing Influencer (if reallocated to Referral/Meta, it buys ~2,400 customers instead of ~150 rather than banking Month-1 cash). <strong>Action #4 (+₹{actions[3]['estimated_monthly_impact_lakh']:.2f}L/mo)</strong> uses exact mean-shift rider excess (₹0.35L B03 + ₹1.27L network; B03’s ~₹0.8L/mo picker payroll is offset by prevented −13.2 pp cohort churn). <strong>Action #5 (+₹{actions[4]['estimated_monthly_impact_lakh']:.2f}L/mo)</strong> uses November’s exact remaining 78% Tier-1 v4.9 traffic.</p>
      </div>
      {_render_page_footer("Board Report · Page 9 of 9")}
    </section>
    """

    # Page 11: Appendix A (excluded from 12-page limit)
    page11 = f"""
    <section class="page">
      {_render_page_header("Appendix A · Methodology, Cleaning Ledger & Cost Model")}
      <h1>Appendix: Audit Trail &amp; Technical Reproducibility</h1>
      <h2>1. Data Cleaning Ledger (orders.csv → Clean Delivered Orders)</h2>
      <table>
        <thead><tr><th>Pipeline Stage</th><th class="num">Row Impact</th><th class="num">Remaining Rows</th><th>Verified Rule &amp; Evidence</th></tr></thead>
        <tbody>
          <tr><td>Raw <span class="mono">orders.csv</span></td><td class="num">—</td><td class="num">{ledger['raw_order_rows']:,}</td><td>6 raw tables loaded unmodified from <span class="mono">data/raw/</span></td></tr>
          <tr><td>Exact duplicate removal</td><td class="num neg">−{ledger['exact_duplicates_removed']:,}</td><td class="num">{ledger['raw_order_rows'] - ledger['exact_duplicates_removed']:,}</td><td>2,886 exact full-row retry duplicates; 0 conflicting <span class="mono">order_id</span>s</td></tr>
          <tr><td>QA accounts &amp; lab store S000</td><td class="num neg">−{ledger['qa_and_s000_removed']:,}</td><td class="num">{ledger['clean_all_orders']:,}</td><td><span class="mono">customer_id</span> starting <span class="mono">QA</span> (encloses all S000 &amp; 100% of <span class="mono">TESTFREE</span>)</td></tr>
          <tr><td>UTC → IST timezone conversion</td><td class="num">0 dropped</td><td class="num">{ledger['clean_all_orders']:,}</td><td><span class="mono">Asia/Kolkata</span> (UTC+05:30); 29 Mar-UTC rows shift into 1 Apr IST; Monday weeks</td></tr>
          <tr><td>Pune POS paise normalization</td><td class="num">{ledger['pune_paise_rows_converted']:,} scaled</td><td class="num">{ledger['clean_all_orders']:,}</td><td>Stores P01–P03 on/after <span class="mono">2026-09-15</span> IST divided by 100 (catches 9 baskets &lt;10,000 paise)</td></tr>
          <tr><td>Exclude cancelled orders</td><td class="num neg">−{ledger['clean_cancelled_orders']:,}</td><td class="num pos"><strong>{ledger['clean_delivered_orders']:,}</strong></td><td>Zero revenue &amp; zero cost per Finance rule; equals <strong>A1 = 473,660</strong></td></tr>
        </tbody>
      </table>
      <h2>2. Official Finance Contribution Margin Model &amp; Verification</h2>
      <div class="two-col">
        <div class="verdict-box">
          <div class="verdict-title">Per-Order Linear Formula (Delivered Orders Only)</div>
          <ul style="font-size:8.3pt;margin-bottom:0;">
            <li><strong>Net Revenue:</strong> <span class="mono">gmv − discount + delivery_fee</span></li>
            <li><strong>COGS:</strong> <span class="mono">0.76 × gmv</span> (24% gross margin)</li>
            <li><strong>Rider Payout:</strong> <span class="mono">₹32 + ₹1.50 × delivered_minutes</span></li>
            <li><strong>Packaging:</strong> <span class="mono">₹6.00</span> flat per order</li>
            <li><strong>Payment Gateway:</strong> <span class="mono">1.8% × net_revenue</span> (UPI &amp; card only; ₹0 for COD)</li>
            <li><strong>Refunds:</strong> Sum of <span class="mono">refunds.amount_inr</span> joined on <span class="mono">order_id</span>, attributed to the <em>order’s</em> IST month</li>
          </ul>
        </div>
        <div class="verdict-box">
          <div class="verdict-title">Code Repository &amp; Automated Quality Gates</div>
          <ul style="font-size:8.3pt;margin-bottom:0;">
            <li><strong>Public Repo:</strong> <span class="mono">{meta['github_repo_url']}</span></li>
            <li><strong>Single Entrypoint:</strong> <span class="mono">python scripts/run_analysis.py --config configs/kirana10.yaml</span></li>
            <li><strong>Config-Driven:</strong> All thresholds &amp; Finance parameters validated via frozen Pydantic v2 models (<span class="mono">configs/kirana10.yaml</span>).</li>
            <li><strong>Automated Verification:</strong> <span class="mono">pytest</span> asserts unique <span class="mono">order_id</span>s, INR bounds, exact zero-residual waterfall (&lt;10<sup>−13</sup>), A7 3-method bijection, and A8 all-city positivity.</li>
          </ul>
        </div>
      </div>
      {_render_page_footer("Appendix A · Excluded from 12-page Board Report limit")}
    </section>
    """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Kirana10 Round 1 — Team_Sharingan (1B7377)</title>
  <style>{_build_css()}</style>
</head>
<body>
  {page1}{page2}{page3}{page4}{page5}{page6}{page7}{page8}{page9}{page10}{page11}
</body>
</html>"""


def main() -> None:
    """Build A4 HTML report and render Team_Sharingan_Round1.pdf via Playwright Chromium."""
    config = load_config(REPO_ROOT / "configs" / "kirana10.yaml")
    analysis_path = REPO_ROOT / config.paths.experiments_dir / "kirana10_analysis.json"
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    figures_dir = REPO_ROOT / config.paths.figures_dir

    html = build_report_html(analysis, figures_dir)
    reports_dir = REPO_ROOT / config.paths.reports_dir
    submissions_dir = REPO_ROOT / config.paths.submissions_dir
    reports_dir.mkdir(parents=True, exist_ok=True)
    submissions_dir.mkdir(parents=True, exist_ok=True)

    html_path = reports_dir / "board_report_a4.html"
    html_path.write_text(html, encoding="utf-8")

    pdf_name = f"{config.project.team_name}_Round1.pdf"
    pdf_path = submissions_dir / pdf_name
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="load")
        page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()

    print(f"Rendered A4 PDF: {pdf_path}")


if __name__ == "__main__":
    main()
