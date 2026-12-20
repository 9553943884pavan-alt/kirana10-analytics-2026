# Kirana10 Analytics Challenge 2026 — Team_Sharingan (`1B7377`)

Reproducible Python analytics pipeline, audited Part A solver (`A1–A10`), zero-residual September→November margin bridge, A4 Board Report PDF (`Team_Sharingan_Round1.pdf`), and interactive React dashboard (`shadcn/ui` + Magic UI + Aceternity UI) for **Hack4Hack Analytics Challenge 2026 (Round 1: The Kirana10 Case)**.

- **Live Interactive Dashboard (Bonus):** https://kirana10-board-dashboard.onrender.com
- **Submission PDF:** [outputs/submissions/Team_Sharingan_Round1.pdf](outputs/submissions/Team_Sharingan_Round1.pdf)

## Verified Part A Answers (`A1–A10`)

| Q | Metric | Verified Answer |
| :--- | :--- | :--- |
| **A1** | Clean delivered orders (Apr–Nov 2026 IST) | `473,660` |
| **A2** | October 2026 net revenue (₹) | `₹24,441,777` |
| **A3** | Avg CM/order: Sep 2026 · Nov 2026 | `Sep: ₹18.13 · Nov: −₹69.92` |
| **A4** | July cohort size · 30-day repeat % | `7,297 · 71.50%` |
| **A5** | Repeat % late first order · on-time first order | `Late: 58.52% · On-time: 71.75%` |
| **A6** | Broken store · first IST Monday > 25% late | `B03 · 2026-09-07` |
| **A7** | Collusive riders · accounts · ₹ refunded | `RD1598, RD6214, RD8567, RD9255 · 126 · ₹2,064,098` |
| **A8** | App v4.9 · v5.0 conv · city-weighted diff · verdict | `v4.9: 10.227% · v5.0: 7.731% · +0.736 pp · better` |
| **A9** | FEST50 % existing · avg GMV Aug–Sep · Oct–Nov | `67.31% · Aug–Sep: ₹432.09 · Oct–Nov: ₹388.13` |
| **A10** | Oct 2026 CAC by channel · cheapest · most expensive | `google: ₹224.82 · meta: ₹181.06 · referral: ₹115.74 · influencer: ₹3,711.42 · referral · influencer` |

## Reproducing From Raw Files

1. Place the six unmodified Hack4Hack CSV files (`orders.csv`, `customers.csv`, `refunds.csv`, `stores.csv`, `marketing_spend.csv`, `app_sessions_daily.csv`) into `data/raw/`. *(Raw dataset files are excluded from this repository per Hack4Hack competition rules.)*
2. Install Python 3.12+ dependencies and run the config-driven pipeline:

```bash
pip install -r requirements.txt
python scripts/run_analysis.py --config configs/kirana10.yaml
pytest -q
```

3. Regenerate the 7 publication figures and the 11-page A4 PDF (`outputs/submissions/Team_Sharingan_Round1.pdf`):

```bash
python scripts/generate_charts.py
python scripts/build_board_report_pdf.py
```

4. Launch the interactive Board Intelligence dashboard (`dashboard/`):

```bash
cd dashboard
npm install
npm run dev
```

## Project Layout

```text
├── configs/kirana10.yaml           # Frozen Pydantic-validated config (zero hardcoding)
├── src/kirana10/                   # Reusable OOP/functional Python package
│   ├── config.py                   # Pydantic v2 config schema
│   ├── eda_profiler.py             # Raw 6-table forensic profiler
│   ├── deep_eda.py                 # Cutover, fraud ring, and unit-economics probes
│   ├── cleaner.py                  # Deterministic cleaner & Finance CM enricher
│   ├── part_a_solver.py            # Exact Part A (A1–A10) solver
│   └── margin_bridge.py            # Zero-residual waterfall, DiD & disjoint 90-day sizing
├── scripts/                        # Thin CLI entrypoints (EDA, analysis, charts, A4 PDF)
├── tests/                          # Pytest invariants (6/6 passing)
├── docs/                           # Research brief, EDA audit, experiment tracker & state
├── dashboard/                      # Interactive React + Tailwind + shadcn/ui + Magic UI + Aceternity UI app
└── outputs/                        # 300-DPI figures & Team_Sharingan_Round1.pdf
```
