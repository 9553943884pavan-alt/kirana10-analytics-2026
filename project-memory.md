# Project Memory — Kirana10 Analytics Challenge 2026 (Round 1)

> Narrative source of truth. Numeric measured values belong in `project-memory.json` and verified run artifacts. Local Markdown workflow (no Colab, no Google Drive/Docs/Sheets).

## Goal and competition
- **Competition:** Hack4Hack Analytics Challenge 2026 — Round 1: The Kirana10 Case
- **Problem type and objective:** Forensic business analytics, data engineering quality audit, unit economics margin bridge decomposition, causal/observational diagnostics (Simpson's paradox, coupon cannibalization, insider refund collusion, SLA degradation, channel CAC/LTV), and executive board storytelling.
- **Evaluation protocol and success criterion:**
  - Part A (40 marks): 10 exact answers (A1–A10), marked within ±0.5% (or ±0.2 pp for percentages).
  - Part B (60 marks): Up to 12-page Board Report (Diagnosis 20, Quantification 15, Recommendations 15, Communication 10).
  - Bonus (+5 marks): Working interactive dashboard linked in submission.
- **Deadline & constraints:** Wed 30 Dec 2026, 11:59 PM IST. Use only provided dataset (`data/raw/`). Reproducible code required.
- **Canonical project location:** Local workspace `C:\Users\Pavan\Downloads\Analyics Challenge` (docs in `docs/`, reusable Python in `src/kirana10/` and `scripts/`).

## Data and domain understanding
- **Raw tables (`data/raw/`):** `orders.csv`, `customers.csv`, `refunds.csv`, `stores.csv`, `marketing_spend.csv`, `app_sessions_daily.csv`.
- **Known/hinted risks from handover notes:** UTC vs IST boundary shift, retry duplicates, `QA` accounts & `S000` lab store, POS currency/unit migration (paise vs rupees), `app_sessions_daily` conversion confounding, unrecorded hidden anomalies ("some that are not in the notes").

## Current status
- **Current stage:** Round 1 Deliverables Complete & Verified (Part A 10/10 independently audited PASS, Part B 9-page A4 Board Report + Answer Sheet + Appendix rendered as `Team_Sharingan_Round1.pdf`, interactive React dashboard built & visually verified, public GitHub repo pushed at commit `e21175a`).
- **Confirmed completed work:**
  - Verified reusable Python pipeline (`src/kirana10/*`, `scripts/*`, `tests/*`): `6/6 pytest` passed; `audit_python_quality.py --strict` passed on core package (`src/` + `tests/`).
  - Independent `ml-quality-check` peer review completed (all 10 Part A answers exact PASS; all P0/P1/P2 Part B sizing & causal remediations applied and re-verified).
  - 7 editorial 300-DPI PNG figures + 11-page A4 portrait PDF (`outputs/submissions/Team_Sharingan_Round1.pdf`) rendered and visually inspected page-by-page.
  - Anti-AI-slop interactive dashboard (`dashboard/`: React + TypeScript + Tailwind v4 + shadcn/ui + Magic UI + Aceternity UI + Recharts) built (`dist/` 0 errors) and visually verified via Playwright (0 console/page errors).
  - Public GitHub repository created and pushed: `https://github.com/9553943884pavan-alt/kirana10-analytics-2026` (raw CSVs excluded via `.gitignore`).
  - Live interactive dashboard deployed on Render and verified via Playwright (`HTTP 200`, `0` errors): `https://kirana10-board-dashboard.onrender.com` (`srv-dcjtm0jtqb8s73f7nol0`).
- **Pending work:** Final user upload of `Team_Sharingan_Round1.pdf`, public GitHub link, and live Render dashboard URL to the Hack4Hack Submission tab before Wed 30 Dec 2026, 11:59 PM IST.

## Research State (Scientific Brain V2)
See [docs/research-state.md](docs/research-state.md) for the live adaptive reasoning state, competing hypotheses, falsification criteria, and iteration deltas.

## Decisions and experiments
- Tracked in [docs/experiment-tracker.md](docs/experiment-tracker.md) and `experiments/`.

## Specialist handoffs
- None dispatched yet; Coordinator completing initial organization, research, and raw data profiling before targeted specialist reviews (`ml-quality-check`).

## Sync and deliverables
- Local Markdown-only mode per user instruction (no Google Drive/Docs/Sheets, no Colab).
- Submission deliverables target: `outputs/submissions/` (Answer sheet + Board report PDF, reproducible Python repo, optional interactive dashboard).

## Blockers / next action
- **Blocker:** None.
- **Next action:** Execute Loop A literature & methodological research (`alphaxiv` + `search_web`), then build config-driven reusable Python EDA scripts to inspect all 6 CSV tables and uncover every data anomaly and business pattern.
