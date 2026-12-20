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
- **Current stage:** Cycle 1 complete (Workspace organized + Loop A/B Research + Comprehensive Raw & Deep Forensic EDA); ready for user confirmation/answers to proceed into Cycle 2 (formal Cleaner, Part A Exact Solver, Margin Bridge & Hidden-Pattern Causal Checks).
- **Confirmed completed work:**
  - Full 10-page PDF extracted into `competition/problem.md` and `competition/rules.md`; workspace organized cleanly in `C:\Users\Pavan\Downloads\Analyics Challenge`.
  - Loop A/B literature & methodology synthesis written to `docs/research-brief.md` (alphaXiv + industry FP&A).
  - Config-driven Python EDA package (`src/kirana10/config.py`, `eda_profiler.py`, `deep_eda.py`, `scripts/run_eda.py`, `run_deep_eda.py`, `tests/test_config.py`) built and verified (`audit_python_quality.py --strict`: 0 errors, 0 warnings; `pytest`: 1 passed).
  - Verified raw & deep EDA outputs persisted to `experiments/eda_raw_audit.json`, `experiments/eda_deep_probes.json`, and `docs/eda-report.md`.
- **Pending work:** User answers to clarifying questions (team name/code, report layout, dashboard target), Cycle 2 formal Part A solver + pytest invariant suite + influencer halo/device abuse causal checks, Cycle 3 Part B Board Report + charts + PDF + interactive dashboard + independent `ml-quality-check` audit.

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
