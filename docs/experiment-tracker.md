# Kirana10 Experiment & Verification Tracker

> Local Markdown replacement for Google Sheets per user instructions. Only verified measured runs are recorded here.

## Run Registry

| Run ID | Date (IST) | Script / Module | Scope / Changed Factor | Key Measured Metrics | Status | Artifact Path |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `eda-raw@r1` | 2026-12-20 | `scripts/run_eda.py` | Full raw 6-table schema, dupes, QA/S000, POS, refunds, stores, sessions, spend audit | 498,666 raw orders; 2,886 exact dupes; 4 Hyd riders >27%; B03 68.6% late; v5.0 Simpson's paradox | `VERIFIED` | `experiments/eda_raw_audit.json` |
| `eda-deep@r1` | 2026-12-20 | `scripts/run_deep_eda.py` | Exact POS cutover, dashboard match, 126-acct ring bijection, monthly CM bridge | P01–P03 cutover exact `2026-09-15` IST (21,321 rows, 0 frac); CM/order `+₹18.13` -> `-₹69.92` | `VERIFIED` | `experiments/eda_deep_probes.json` |
| `analysis@r1` | 2026-12-20 | `scripts/run_analysis.py` | Formal cleaner, Part A exact solver, zero-residual waterfall, DiD & 90-day sizing | A1–A10 solved; audited by `ml-quality-check` (Part A 10/10 PASS; Part B 90-day sizing REVISE) | `SUPERSEDED` | `experiments/kirana10_analysis.json` |
| `analysis@r2` | 2026-12-20 | `scripts/run_analysis.py` | Applied all P0/P1/P2 `ml-quality-check` fixes (disjoint 90-day sizing, true mean-shift rider excess, unbiased FEST50 cohort, Tier-1 Nov v5.0 remaining share) | 6/6 `pytest` PASS; zero-residual waterfall (`-1.42e-14`); disjoint 90-day recovery `+₹65.71L/mo`; 11-page A4 PDF & React dashboard built | `VERIFIED_FINAL` | `experiments/kirana10_analysis.json`, `outputs/submissions/Team_Sharingan_Round1.pdf` |

## Part A Answer Verification Ledger (Independently Audited: 10/10 PASS)

| Q | Metric Description | Run ID | Verified Value | Independent Audit Status |
| :--- | :--- | :--- | :--- | :--- |
| A1 | Clean delivered orders (Apr–Nov 2026 IST) | `analysis@r2` | `473,660` | **PASS** (exact match) |
| A2 | October 2026 net revenue (₹) | `analysis@r2` | `₹24,441,777` (`24,441,776.73`) | **PASS** (exact match) |
| A3 | Avg CM/order Sep 2026 & Nov 2026 (₹) | `analysis@r2` | `Sep: ₹18.13 · Nov: −₹69.92` | **PASS** (exact match) |
| A4 | July cohort size & 30-day repeat % | `analysis@r2` | `7,297 · 71.50%` | **PASS** (exact match) |
| A5 | Apr–Aug repeat % (late vs on-time first order) | `analysis@r2` | `Late: 58.52% · On-time: 71.75%` | **PASS** (strict `>` verified) |
| A6 | Broken store_id & first Monday > 25% late | `analysis@r2` | `B03 · 2026-09-07` | **PASS** (exact match) |
| A7 | Collusive rider_ids, customer accounts, ₹ refunded | `analysis@r2` | `RD1598, RD6214, RD8567, RD9255 · 126 · ₹2,064,098` | **PASS** (3-method 100% bijection) |
| A8 | v4.9 vs v5.0 conv %, city-weighted diff (pp), verdict | `analysis@r2` | `v4.9: 10.227% · v5.0: 7.731% · +0.736 pp · better` | **PASS** (all 7 cities & city×month positive) |
| A9 | FEST50 % existing customers, Aug–Sep vs Oct–Nov avg GMV | `analysis@r2` | `67.31% · Aug–Sep: ₹432.09 · Oct–Nov: ₹388.13` | **PASS** (primary + cross-check logged) |
| A10 | Oct 2026 CAC by paid channel, cheapest & most expensive | `analysis@r2` | `google: ₹224.82 · meta: ₹181.06 · referral: ₹115.74 · influencer: ₹3,711.42 · referral · influencer` | **PASS** (exact match) |
