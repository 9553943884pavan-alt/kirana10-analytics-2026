"""Generate publication-grade, honest editorial PNG charts for the Kirana10 Board Report."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kirana10.cleaner import KiranaDataCleaner  # noqa: E402
from kirana10.config import load_config  # noqa: E402

DPI = 300
CRORE_DIVISOR = 10_000_000.0
LAKH_DIVISOR = 100_000.0
PCT_SCALE = 100.0
FIG_W_WIDE = 10.5
FIG_H_STD = 4.5
FIG_H_TALL = 5.2
TITLE_SIZE = 12
SUBTITLE_SIZE = 9.5
LABEL_SIZE = 9
TICK_SIZE = 8.5
ANNOT_SIZE = 8.2

PALETTE = {
    "ink": "#111827",
    "muted": "#4B5563",
    "grid": "#E5E7EB",
    "paper": "#FFFFFF",
    "crimson": "#B91C1C",
    "crimson_soft": "#FCA5A5",
    "emerald": "#0F766E",
    "emerald_soft": "#99F6E4",
    "cobalt": "#1D4ED8",
    "amber": "#B45309",
    "slate": "#334155",
    "slate_light": "#CBD5E1",
}


def _configure_style() -> None:
    """Apply clean editorial Matplotlib defaults with honest zero-anchored axes."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
            "axes.edgecolor": PALETTE["grid"],
            "axes.linewidth": 0.8,
            "axes.facecolor": PALETTE["paper"],
            "figure.facecolor": PALETTE["paper"],
            "text.color": PALETTE["ink"],
            "axes.labelcolor": PALETTE["muted"],
            "xtick.color": PALETTE["muted"],
            "ytick.color": PALETTE["muted"],
            "grid.color": PALETTE["grid"],
            "grid.linewidth": 0.7,
        }
    )


def _clean_axes(ax: plt.Axes) -> None:
    """Remove top/right spines and apply subtle horizontal gridlines."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle="--", alpha=0.8)
    ax.set_axisbelow(True)


def _save_fig(fig: plt.Figure, out_dir: Path, name: str) -> None:
    """Save figure tightly at 300 DPI and close to free memory."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / name, dpi=DPI, bbox_inches="tight", facecolor=PALETTE["paper"])
    plt.close(fig)


def plot_fig1_dashboard_vs_reality(analysis: dict[str, Any], out_dir: Path) -> None:
    """Plot Dashboard GMV vs Clean GMV vs Net Revenue and Total Contribution Margin."""
    rec = analysis["part_b"]["dashboard_reconciliation_bridge"]["monthly_reconciliation"]
    months = [r["month_ist"][5:] for r in rec]
    labels = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    dash_cr = [r["dashboard_gmv_ist_inr"] / CRORE_DIVISOR for r in rec]
    clean_cr = [r["clean_delivered_gmv_inr"] / CRORE_DIVISOR for r in rec]
    net_cr = [r["clean_net_revenue_inr"] / CRORE_DIVISOR for r in rec]
    cm_lakh = [r["clean_total_cm_inr"] / LAKH_DIVISOR for r in rec]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FIG_W_WIDE, FIG_H_STD))
    x = np.arange(len(months))

    ax1.plot(x, dash_cr, marker="o", linewidth=2.2, color=PALETTE["slate"], linestyle="--", label="BI Dashboard GMV (all rows)")
    ax1.plot(x, clean_cr, marker="o", linewidth=2.4, color=PALETTE["cobalt"], label="Clean Delivered GMV")
    ax1.plot(x, net_cr, marker="s", linewidth=2.6, color=PALETTE["emerald"], label="Clean Net Revenue (cash in)")
    ax1.fill_between(x, net_cr, clean_cr, color=PALETTE["crimson_soft"], alpha=0.35, label="Discount Leakage")
    ax1.set_ylim(0, 4.35)
    ax1.set_xticks(x, labels, fontsize=TICK_SIZE)
    ax1.set_ylabel("₹ Crore", fontsize=LABEL_SIZE)
    ax1.set_title("GMV vs Cash Realization (Apr–Nov 2026)", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax1.annotate(
        "₹3.70 Cr (+81%)",
        (7, dash_cr[-1]),
        xytext=(5.15, 3.92),
        arrowprops={"arrowstyle": "->", "color": PALETTE["slate"], "lw": 0.9},
        fontsize=ANNOT_SIZE,
        fontweight="bold",
        color=PALETTE["slate"],
    )
    ax1.annotate(
        "₹2.68 Cr (+41%)",
        (7, net_cr[-1]),
        xytext=(5.25, 1.88),
        arrowprops={"arrowstyle": "->", "color": PALETTE["emerald"], "lw": 0.9},
        fontsize=ANNOT_SIZE,
        fontweight="bold",
        color=PALETTE["emerald"],
    )
    ax1.legend(frameon=False, fontsize=8, loc="upper left")
    _clean_axes(ax1)

    colors = [PALETTE["emerald"] if v >= 0 else PALETTE["crimson"] for v in cm_lakh]
    bars = ax2.bar(x, cm_lakh, color=colors, width=0.62)
    ax2.axhline(0, color=PALETTE["ink"], linewidth=1.0)
    ax2.set_ylim(-75, 25)
    ax2.set_xticks(x, labels, fontsize=TICK_SIZE)
    ax2.set_ylabel("₹ Lakh", fontsize=LABEL_SIZE)
    ax2.set_title("Monthly Total Contribution Margin", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    for bar, val in zip(bars, cm_lakh):
        va = "bottom" if val >= 0 else "top"
        offset = 1.8 if val >= 0 else -2.2
        lbl = f"+₹{val:.1f}L" if val >= 0 else f"−₹{abs(val):.1f}L"
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            val + offset,
            lbl,
            ha="center",
            va=va,
            fontsize=ANNOT_SIZE,
            fontweight="bold",
            color=PALETTE["emerald"] if val >= 0 else PALETTE["crimson"],
        )
    _clean_axes(ax2)

    fig.tight_layout(w_pad=2.5)
    _save_fig(fig, out_dir, "fig1_dashboard_vs_reality.png")


def plot_fig2_margin_bridge(analysis: dict[str, Any], out_dir: Path) -> None:
    """Plot exact zero-residual Sep -> Nov CM per order waterfall bridge."""
    bridge = analysis["part_b"]["sep_to_nov_margin_bridge"]
    sep_cm = bridge["sep_cm_per_order"]
    nov_cm = bridge["nov_cm_per_order"]
    bars_raw = bridge["bars"]

    # Group tiny <₹0.05 items into clearly labeled drivers while keeping exact zero residual.
    short_labels = [
        "Sep CM\n/ order",
        "FEST50\nsubsidy",
        "AOV drop\n(0.24×ΔGMV)",
        "Non-FEST50\ncoupons",
        "Network &\nB03 SLA",
        "Delivery\nfee drop",
        "PG fee\noffset",
        "Refunds\n/ order*",
        "Nov CM\n/ order",
    ]
    d = {b["driver"]: b["delta_inr"] for b in bars_raw}
    values = [
        sep_cm,
        d["FEST50 Coupon Subsidies (flat ₹150 off)"],
        d["Basket Compression / Order Splitting (0.24 × ΔGMV)"],
        d["Non-FEST50 Coupon Shift (WELCOME100 / SAVE30)"],
        d["Network-Wide Delivery Congestion (excl. B03)"] + d["Store B03 Operational Collapse (68.6% late)"],
        d["Delivery Fee Realization Drop"],
        d["Payment Gateway Offset (1.8% on lower net rev)"],
        d["Hyderabad Ring Refunds / Order (denom dilution*)"] + d["Organic Refunds / Order"],
        nov_cm,
    ]

    bottoms: list[float] = [0.0]
    heights: list[float] = [sep_cm]
    bar_colors: list[str] = [PALETTE["cobalt"]]
    running = sep_cm
    for val in values[1:-1]:
        bottoms.append(running if val >= 0 else running + val)
        heights.append(abs(val))
        bar_colors.append(PALETTE["emerald"] if val >= 0 else PALETTE["crimson"])
        running += val
    bottoms.append(0.0 if nov_cm >= 0 else nov_cm)
    heights.append(abs(nov_cm))
    bar_colors.append(PALETTE["crimson"])

    fig, ax = plt.subplots(figsize=(FIG_W_WIDE, FIG_H_TALL))
    x = np.arange(len(short_labels))
    ax.bar(x, heights, bottom=bottoms, color=bar_colors, width=0.6)
    ax.axhline(0, color=PALETTE["ink"], linewidth=1.0)

    # Connector lines between consecutive waterfall steps.
    cum = sep_cm
    for idx in range(len(values) - 2):
        ax.plot([idx + 0.3, idx + 0.7], [cum, cum], color=PALETTE["muted"], linestyle=":", linewidth=0.9)
        cum += values[idx + 1]
    ax.plot([len(values) - 2 + 0.3, len(values) - 1 - 0.3], [nov_cm, nov_cm], color=PALETTE["muted"], linestyle=":", linewidth=0.9)

    for idx, val in enumerate(values):
        if idx == 0:
            y_pos, txt, col = sep_cm + 2.5, f"+₹{val:.2f}", PALETTE["cobalt"]
        elif idx == len(values) - 1:
            y_pos, txt, col = nov_cm - 5.5, f"−₹{abs(val):.2f}", PALETTE["crimson"]
        else:
            top = bottoms[idx] + heights[idx]
            bot = bottoms[idx]
            y_pos = top + 2.2 if val >= 0 else bot - 5.0
            txt = f"+₹{val:.2f}" if val >= 0 else f"−₹{abs(val):.2f}"
            col = PALETTE["emerald"] if val >= 0 else PALETTE["crimson"]
        ax.text(idx, y_pos, txt, ha="center", va="bottom", fontsize=ANNOT_SIZE, fontweight="bold", color=col)

    ax.set_ylim(-85, 32)
    ax.set_xticks(x, short_labels, fontsize=TICK_SIZE)
    ax.set_ylabel("Contribution Margin (₹ / delivered order)", fontsize=LABEL_SIZE)
    ax.set_title(
        "Exact Contribution Margin Bridge: Sep 2026 (+₹18.13) to Nov 2026 (−₹69.92) · Zero Residual",
        fontsize=TITLE_SIZE,
        fontweight="bold",
        loc="left",
        pad=12,
    )
    ax.text(
        0.0,
        -0.18,
        "*Per-order refund bar is +₹1.66 only due to +52.5% FEST50 order denominator surge; total Hyderabad ring refunds rose from ₹5.07L (Sep) to ₹6.51L (Nov).",
        transform=ax.transAxes,
        fontsize=7.8,
        color=PALETTE["muted"],
    )
    _clean_axes(ax)
    fig.tight_layout()
    _save_fig(fig, out_dir, "fig2_margin_bridge_waterfall.png")


def plot_fig3_fest50_splitting(analysis: dict[str, Any], out_dir: Path) -> None:
    """Plot FEST50 basket-size clustering at ₹299-350 and per-customer P&L swing."""
    fest = analysis["part_b"]["fest50_deep_dive"]
    buckets = fest["fest50_gmv_buckets"]
    b_labels = ["₹299–350\n(Gaming floor)", "₹350–450", "₹450–600", ">₹600"]
    b_vals = [buckets["299_to_350"], buckets["350_to_450"], buckets["450_to_600"], buckets["gt_600"]]
    total_f = sum(b_vals)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FIG_W_WIDE, FIG_H_STD))
    x = np.arange(len(b_labels))
    bar_cols = [PALETTE["crimson"], PALETTE["amber"], PALETTE["slate"], PALETTE["emerald"]]
    bars = ax1.bar(x, [v / 1000.0 for v in b_vals], color=bar_cols, width=0.58)
    for bar, val in zip(bars, b_vals):
        pct = val / total_f * PCT_SCALE
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val / 1000.0 + 1.2,
            f"{val:,}\n({pct:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=ANNOT_SIZE,
            fontweight="bold",
        )
    ax1.set_ylim(0, 54)
    ax1.set_xticks(x, b_labels, fontsize=TICK_SIZE)
    ax1.set_ylabel("FEST50 Orders (thousands)", fontsize=LABEL_SIZE)
    ax1.set_title("45.6% of FEST50 Orders Cluster at ₹299–₹350", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    _clean_axes(ax1)

    metrics = ["GMV / cust", "Net Rev / cust", "CM / cust"]
    pre_v = [fest["aug_sep_gmv_per_customer"], fest["aug_sep_net_rev_per_customer"], fest["aug_sep_cm_per_customer"]]
    post_v = [fest["oct_nov_gmv_per_customer"], fest["oct_nov_net_rev_per_customer"], fest["oct_nov_cm_per_customer"]]
    xm = np.arange(len(metrics))
    w = 0.34
    b1 = ax2.bar(xm - w / 2, pre_v, width=w, color=PALETTE["slate"], label="Aug–Sep (Pre-FEST50)")
    b2 = ax2.bar(xm + w / 2, post_v, width=w, color=PALETTE["crimson"], label="Oct–Nov (With FEST50)")
    ax2.axhline(0, color=PALETTE["ink"], linewidth=0.9)
    for bar, val in zip(b1, pre_v):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 35, f"₹{val:,.0f}", ha="center", va="bottom", fontsize=ANNOT_SIZE)
    for bar, val in zip(b2, post_v):
        va = "bottom" if val >= 0 else "top"
        off = 35 if val >= 0 else -45
        lbl_post = f"₹{val:,.0f}" if val >= 0 else f"−₹{abs(val):,.0f}"
        ax2.text(bar.get_x() + bar.get_width() / 2, val + off, lbl_post, ha="center", va=va, fontsize=ANNOT_SIZE, fontweight="bold", color=PALETTE["crimson"])
    ax2.set_ylim(-550, 2100)
    ax2.set_xticks(xm, metrics, fontsize=TICK_SIZE)
    ax2.set_ylabel("₹ per Active Existing FEST50 Customer", fontsize=LABEL_SIZE)
    ax2.set_title("Existing Users: +24% GMV, −6% Net Rev, −₹456 CM", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax2.legend(frameon=False, fontsize=8, loc="upper right")
    _clean_axes(ax2)

    fig.tight_layout(w_pad=2.5)
    _save_fig(fig, out_dir, "fig3_fest50_order_splitting.png")


def plot_fig4_simpsons_paradox(analysis: dict[str, Any], out_dir: Path) -> None:
    """Plot pooled vs within-city v4.9/v5.0 conversion and Tier-2 rollout skew."""
    a8 = analysis["part_a"]["A8"]
    cities = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune", "Jaipur", "Lucknow"]
    rows = ["POOLED\n(Misleading)"] + cities
    c49 = [a8["conv_49_pct"]] + [a8["city_breakdown"][c]["conv_49_pct"] for c in cities]
    c50 = [a8["conv_50_pct"]] + [a8["city_breakdown"][c]["conv_50_pct"] for c in cities]
    share_50 = [
        sum(a8["city_breakdown"][c]["sessions_50"] for c in cities)
        / sum(a8["city_breakdown"][c]["sessions_49"] + a8["city_breakdown"][c]["sessions_50"] for c in cities)
        * PCT_SCALE
    ] + [
        a8["city_breakdown"][c]["sessions_50"]
        / (a8["city_breakdown"][c]["sessions_49"] + a8["city_breakdown"][c]["sessions_50"])
        * PCT_SCALE
        for c in cities
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FIG_W_WIDE, FIG_H_STD), gridspec_kw={"width_ratios": [1.55, 1.0]})
    y = np.arange(len(rows))[::-1]
    for idx, (v49, v50) in enumerate(zip(c49, c50)):
        yi = y[idx]
        col = PALETTE["crimson"] if idx == 0 else PALETTE["emerald"]
        ax1.plot([v49, v50], [yi, yi], color=col, linewidth=2.6, zorder=2)
        ax1.scatter([v49], [yi], color=PALETTE["slate"], s=55, zorder=3, label="App v4.9" if idx == 0 else "")
        ax1.scatter([v50], [yi], color=col, s=65, zorder=4, label="App v5.0" if idx == 1 else "")
        diff = v50 - v49
        txt_x = max(v49, v50) + 0.25
        ax1.text(txt_x, yi, f"{diff:+.2f} pp", va="center", fontsize=ANNOT_SIZE, fontweight="bold", color=col)
    ax1.axhline(y[0] - 0.5, color=PALETTE["grid"], linewidth=1.2)
    ax1.set_xlim(0, 14.2)
    ax1.set_yticks(y, rows, fontsize=TICK_SIZE)
    ax1.set_xlabel("Conversion Rate (orders_placed / sessions, %)", fontsize=LABEL_SIZE)
    ax1.set_title("Simpson's Paradox: v5.0 Wins in All 7 Cities", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax1.legend(frameon=False, fontsize=8, loc="lower right")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.xaxis.grid(True, linestyle="--", alpha=0.8)

    bar_cols = [PALETTE["slate"]] + [PALETTE["cobalt"] if s < 30 else PALETTE["amber"] for s in share_50[1:]]
    bars = ax2.barh(y, share_50, color=bar_cols, height=0.58)
    ax2.axhline(y[0] - 0.5, color=PALETTE["grid"], linewidth=1.2)
    for bar, s in zip(bars, share_50):
        ax2.text(s + 1.5, bar.get_y() + bar.get_height() / 2, f"{s:.0f}%", va="center", fontsize=ANNOT_SIZE, fontweight="bold")
    ax2.set_xlim(0, 102)
    ax2.set_yticks(y, [""] * len(rows))
    ax2.set_xlabel("v5.0 Share of City Sessions (%)", fontsize=LABEL_SIZE)
    ax2.set_title("Why Pooled Lies: Tier-2 Rollout Skew", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.xaxis.grid(True, linestyle="--", alpha=0.8)

    fig.tight_layout(w_pad=1.5)
    _save_fig(fig, out_dir, "fig4_simpsons_paradox_v5.png")


def plot_fig5_hyderabad_ring(analysis: dict[str, Any], out_dir: Path) -> None:
    """Plot rider refund-rate cliff (4 riders vs rest) and monthly Hyderabad ring burn."""
    eda_raw = json.loads((REPO_ROOT / "experiments" / "eda_raw_audit.json").read_text(encoding="utf-8"))
    eda_deep = json.loads((REPO_ROOT / "experiments" / "eda_deep_probes.json").read_text(encoding="utf-8"))
    top_riders = eda_raw["refunds_audit"]["top_refund_rate_riders"][:10]
    monthly_ring = eda_deep["hyderabad_refund_ring"]["ring_suspect_ge3_summary"]["monthly_trend"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FIG_W_WIDE, FIG_H_STD))
    r_ids = [f"{r['rider_id']} ({r['city'][:3]})" for r in top_riders][::-1]
    r_rates = [r["refund_rate"] * PCT_SCALE for r in top_riders][::-1]
    r_cols = [PALETTE["crimson"] if val > 15 else PALETTE["slate_light"] for val in r_rates]
    bars = ax1.barh(np.arange(len(r_ids)), r_rates, color=r_cols, height=0.64)
    for bar, val in zip(bars, r_rates):
        ax1.text(val + 0.5, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=ANNOT_SIZE, fontweight="bold" if val > 15 else "normal")
    ax1.set_xlim(0, 35)
    ax1.set_yticks(np.arange(len(r_ids)), r_ids, fontsize=TICK_SIZE)
    ax1.set_xlabel("Order Refund Rate (%)", fontsize=LABEL_SIZE)
    ax1.set_title("5.5× Cliff Isolates Exact 4 Colluding Riders", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.xaxis.grid(True, linestyle="--", alpha=0.8)

    m_labels = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    ring_map = {m["month_ist"]: m["refund_inr"] / LAKH_DIVISOR for m in monthly_ring}
    m_keys = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
    m_vals = [ring_map.get(k, 0.0) for k in m_keys]
    b2 = ax2.bar(np.arange(len(m_labels)), m_vals, color=PALETTE["crimson"], width=0.58)
    for bar, val in zip(b2, m_vals):
        if val > 0:
            ax2.text(bar.get_x() + bar.get_width() / 2, val + 0.2, f"₹{val:.2f}L", ha="center", va="bottom", fontsize=ANNOT_SIZE, fontweight="bold", color=PALETTE["crimson"])
    ax2.set_ylim(0, 8.6)
    ax2.set_xticks(np.arange(len(m_labels)), m_labels, fontsize=TICK_SIZE)
    ax2.set_ylabel("Ring Refunds (₹ Lakh)", fontsize=LABEL_SIZE)
    ax2.set_title("126 Ring Accounts (9 Devices): ₹20.64L Stolen", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    _clean_axes(ax2)

    fig.tight_layout(w_pad=2.5)
    _save_fig(fig, out_dir, "fig5_hyderabad_ring.png")


def plot_fig6_store_sla_and_retention(analysis: dict[str, Any], out_dir: Path) -> None:
    """Plot B03 weekly late explosion vs 25% threshold and A5 late-order repeat penalty."""
    a6 = analysis["part_a"]["A6"]
    a5 = analysis["part_a"]["A5"]
    city_a5 = analysis["part_b"]["july_and_oct_sla_diagnostics"]["within_city_a5_repeat_pct"]
    wk_items = sorted(a6["weekly_late_series"].items())
    wks = [k[5:] for k, _ in wk_items]
    vals = [v for _, v in wk_items]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FIG_W_WIDE, FIG_H_STD), gridspec_kw={"width_ratios": [1.3, 1.0]})
    x = np.arange(len(wks))
    ax1.plot(x, vals, color=PALETTE["crimson"], linewidth=2.4, marker="o", markersize=3.5, label="Store B03 Weekly Late %")
    ax1.axhline(25.0, color=PALETTE["amber"], linestyle="--", linewidth=1.3, label="25% Threshold")
    jump_idx = [k for k, _ in wk_items].index(a6["first_week_above_25pct_monday"])
    ax1.scatter([jump_idx], [vals[jump_idx]], color=PALETTE["ink"], s=55, zorder=5)
    ax1.annotate(
        f"First >25%:\n2026-09-07 ({vals[jump_idx]:.1f}%)",
        (jump_idx, vals[jump_idx]),
        xytext=(jump_idx - 12, 58),
        arrowprops={"arrowstyle": "->", "color": PALETTE["ink"], "lw": 1.0},
        fontsize=ANNOT_SIZE,
        fontweight="bold",
    )
    ax1.set_ylim(0, 82)
    step = 4
    ax1.set_xticks(x[::step], wks[::step], rotation=35, ha="right", fontsize=7.8)
    ax1.set_ylabel("Late Delivery Share (%)", fontsize=LABEL_SIZE)
    ax1.set_title("Store B03 Collapse (7 Pickers, 68.6% Nov Late)", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax1.legend(frameon=False, fontsize=8, loc="upper left")
    _clean_axes(ax1)

    cities = ["Overall (A5)", "Bengaluru", "Mumbai", "Hyderabad", "Delhi", "Pune"]
    ontime = [a5["ontime_repeat_30d_pct"]] + [city_a5[c]["ontime_pct"] for c in cities[1:]]
    late = [a5["late_repeat_30d_pct"]] + [city_a5[c]["late_pct"] for c in cities[1:]]
    xc = np.arange(len(cities))
    w = 0.36
    ax2.bar(xc - w / 2, ontime, width=w, color=PALETTE["emerald"], label="On-time 1st Order")
    ax2.bar(xc + w / 2, late, width=w, color=PALETTE["crimson"], label="Late 1st Order")
    ax2.text(0, 76, "−13.2 pp", ha="center", fontsize=ANNOT_SIZE, fontweight="bold", color=PALETTE["crimson"])
    ax2.set_ylim(0, 88)
    ax2.set_xticks(xc, cities, rotation=22, ha="right", fontsize=TICK_SIZE)
    ax2.set_ylabel("30-Day Repeat Rate (%)", fontsize=LABEL_SIZE)
    ax2.set_title("Cost of Being Late: −13.2 pp Cohort Retention", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax2.legend(frameon=False, fontsize=8, loc="upper right")
    _clean_axes(ax2)

    fig.tight_layout(w_pad=2.2)
    _save_fig(fig, out_dir, "fig6_store_sla_and_retention.png")


def plot_fig7_marketing_cac_and_did(analysis: dict[str, Any], out_dir: Path) -> None:
    """Plot October CAC & payback alongside the 3-metro influencer DiD organic check."""
    a10 = analysis["part_a"]["A10"]["cac_by_channel"]
    ch_rows = {
        r["channel"]: r
        for r in analysis["part_b"]["channel_ltv_and_payback"]["channel_unit_economics_excl_ring"]
    }
    did = analysis["part_b"]["influencer_halo_test"]["october_metro_blitz_did"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FIG_W_WIDE, FIG_H_STD), gridspec_kw={"width_ratios": [1.25, 1.0]})
    ch_names = ["Referral", "Meta Ads", "Google Ads", "Influencer"]
    ch_keys = ["referral", "meta_ads", "google_ads", "influencer"]
    cacs = [a10[k] for k in ch_keys]
    cols = [PALETTE["emerald"], PALETTE["cobalt"], PALETTE["slate"], PALETTE["crimson"]]
    bars = ax1.bar(np.arange(len(ch_names)), cacs, color=cols, width=0.55)
    for bar, k, val in zip(bars, ch_keys, cacs):
        pb = ch_rows[k]["orders_to_payback_oct_cac"]
        pb_txt = f"({pb:.1f} orders)" if pb else "(>160 orders)"
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 90, f"₹{val:,.0f}\n{pb_txt}", ha="center", va="bottom", fontsize=ANNOT_SIZE, fontweight="bold", color=PALETTE["crimson"] if k == "influencer" else PALETTE["ink"])
    ax1.set_ylim(0, 4450)
    ax1.set_xticks(np.arange(len(ch_names)), ch_names, fontsize=TICK_SIZE)
    ax1.set_ylabel("October 2026 CAC (₹ / signup)", fontsize=LABEL_SIZE)
    ax1.set_title("Oct Paid CAC & Pre-FEST50 Payback Orders", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    _clean_axes(ax1)

    groups = ["3 Blitz Metros\n(BLR, DEL, MUM)\n₹8.14L Inf Spend", "4 Control Cities\n(HYD, JAI, LKO, PUN)\n₹1.47L Inf Spend"]
    growths = [did["treated_sep_to_oct_organic_growth_pct"], did["control_sep_to_oct_organic_growth_pct"]]
    b2 = ax2.bar(np.arange(2), growths, color=[PALETTE["crimson"], PALETTE["emerald"]], width=0.46)
    for bar, val in zip(b2, growths):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 1.2, f"+{val:.1f}%", ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax2.set_ylim(0, 56)
    ax2.set_xticks(np.arange(2), groups, fontsize=TICK_SIZE)
    ax2.set_ylabel("Sep→Oct Organic Signup Growth (%)", fontsize=LABEL_SIZE)
    ax2.set_title("Influencer DiD Test: Zero Organic Halo", fontsize=TITLE_SIZE, fontweight="bold", loc="left", pad=10)
    ax2.text(
        0.5,
        0.84,
        f"DiD = {did['did_organic_halo_pp']:+.1f} pp\n(within-city p = 0.72)",
        transform=ax2.transAxes,
        ha="center",
        fontsize=8.5,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "#FEF2F2", "edgecolor": PALETTE["crimson_soft"]},
    )
    _clean_axes(ax2)

    fig.tight_layout(w_pad=2.5)
    _save_fig(fig, out_dir, "fig7_marketing_cac_and_did.png")


def main() -> None:
    """Generate all seven publication-grade charts from verified analysis JSON."""
    config = load_config(REPO_ROOT / "configs" / "kirana10.yaml")
    analysis_path = REPO_ROOT / config.paths.experiments_dir / "kirana10_analysis.json"
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    out_dir = REPO_ROOT / config.paths.figures_dir

    _configure_style()
    plot_fig1_dashboard_vs_reality(analysis, out_dir)
    plot_fig2_margin_bridge(analysis, out_dir)
    plot_fig3_fest50_splitting(analysis, out_dir)
    plot_fig4_simpsons_paradox(analysis, out_dir)
    plot_fig5_hyderabad_ring(analysis, out_dir)
    plot_fig6_store_sla_and_retention(analysis, out_dir)
    plot_fig7_marketing_cac_and_did(analysis, out_dir)
    print(f"Generated 7 editorial figures in {out_dir}")


if __name__ == "__main__":
    main()
