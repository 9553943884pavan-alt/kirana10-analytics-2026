# Scientific Research State — Kirana10 Analytics Challenge 2026

> Coordinator-owned Scientific Brain V2 state. Updated after Cycle 1 (Research + Raw & Deep Forensic EDA).

## Research Question
Why does Kirana10's BI dashboard report +81% GMV growth (₹2.04 Cr Apr -> ₹3.70 Cr Nov) while Finance reports negative contribution margin per delivered order in Oct–Nov 2026, and what exact ₹ value does each data artifact and operational/commercial cause explain?

## Known Facts / Assumptions / Unknowns / Constraints
- **Verified Measured Facts (Cycle 1):**
  - Raw `orders.csv`: `498,666` rows -> `2,886` exact duplicates (`0` key conflicts), `2,550` QA/S000 rows (`S000` is a strict subset of `QA*`), `100%` of `TESTFREE` rows belong to `QA*`.
  - Exact POS paise migration: stores `P01`, `P02`, `P03` on/after `2026-09-15` IST (`21,321` rows, `0` fractional GMV, `9` small baskets `<10,000` paise caught by exact date+store rule).
  - Clean delivered orders Apr–Nov 2026 IST: `473,660` (`100%` within window after UTC->IST shift of 29 March-UTC rows).
  - Monthly CM/order: `+₹29.78` (Apr) -> `+₹18.13` (Sep) -> `-₹74.19` (Oct) -> `-₹69.92` (Nov) (`-₹88.05/order` drop Sep->Nov).
  - `FEST50` discount: flat `₹150` off on `≥₹299` baskets (`96,277` orders, `₹1.444 Cr` total discount in Oct–Nov; `-₹81.22/order` in Sep->Nov bridge).
  - Hyderabad refund ring: exact bijection of `4` riders (`RD1598`, `RD6214`, `RD8567`, `RD9255` at `H02`/`H03`) <-> `126` accounts <-> `9` devices <-> `2` pincodes <-> `100%` UPI & `100%` `item_missing` <-> `₹20,64,098.22` refunded.
  - App `v5.0`: pooled `7.731%` vs `v4.9` `10.227%`, yet `v5.0` beats `v4.9` by `+0.67` to `+0.77 pp` in all 7 cities (Simpson's paradox from Tier-2 rollout skew).
  - Broken store `B03` (Bengaluru, `7` pickers): late rate surged `2.6%` (Aug) -> `43.3%` (Sep) -> `68.6%` (Nov, `17.76 min` avg).
- **Remaining Unknowns (To Measure in Cycle 2):**
  - Exact `influencer` organic halo (within-city daily/weekly DiD regression controlling for city size & Oct festive lift).
  - Nature of the `106` shared-device accounts outside Hyderabad (`52` Mumbai, `39` Bengaluru, `9` Delhi, `6` Pune) — referral/`WELCOME100` abuse or benign family devices?
  - Cause of the July network late-rate spike (`5.56%` excl. B03) and Oct–Nov non-B03 late doubling (`2.94%` -> `5.94%`).
  - Exact A1–A10 answers & cross-check invariants, plus exact sub-decomposition of Sep->Nov margin bridge (order splitting vs mix vs B03 vs network congestion vs Hyderabad ring).

## Competing Hypotheses Status (Post-Cycle 1)
- **H1 (Dashboard Inflation / Phantom Growth):** `REVISED & SUPPORTED` — Raw CSV export has `₹36.24 Cr` Pune paise bug; CEO's `₹2.04 Cr -> ₹3.70 Cr` (+81%) matches rupee-normalized ALL rows (including cancelled/dupes/QA), overstating clean delivered GMV (`₹3.53 Cr`) by `₹17.5L` in Nov — AND masking that Net Revenue only grew `+41.3%` while CM collapsed from `+₹13.6L` to `-₹62.3L`!
- **H2 (FEST50 Margin Erosion & Cannibalization):** `SUPPORTED` — `-₹81.22/order` discount + `-₹8.27/order` AOV drop (`₹430.54 -> ₹396.10`, items `4.86 -> 4.47`) explains >100% of the Sep->Nov unit margin drop; A9 will quantify exact existing-customer share & order-splitting AOV drop.
- **H3 (Simpson's Paradox on App v5.0):** `SUPPORTED` — Confirmed across all 7 cities (`+0.67` to `+0.77 pp` lift within every city vs `-2.50 pp` pooled).
- **H4 (Organized Insider Refund Ring in Hyderabad):** `SUPPORTED` — Exact 100% bijection across `4` riders, `126` accounts, `9` devices, `₹20.64L`.
- **H5 (Dark-Store Capacity Bottleneck & SLA->Retention Spiral):** `SUPPORTED (PARTIAL)` — `B03` collapse (`68.6%` late, `7` pickers) and Oct–Nov network late doubling verified; A5 retention penalty and July spike diagnosis pending Cycle 2.
- **H6 (Marketing Channel Illusion / Influencer Halo vs Waste):** `ACTIVE (TESTING IN CYCLE 2)` — Headline Oct CAC is `referral ₹115.74` vs `influencer ₹3,711.42`; within-city controlled DiD needed to test whether influencer spend leaks into `organic` signups (as hinted by handover note #7) or is pure waste.

## Current Confidence & Uncertainty
- **Confidence:** `high` on data-cleaning rules, POS cutover, refund ring, `v5.0` Simpson's paradox, `B03` failure, and top-line CM bridge; `moderate` on influencer organic halo and non-Hyderabad shared-device abuse (pending Cycle 2 causal checks).

## Iteration Budget & Stopping Check
- **Cycle:** `1 / 3` complete. High positive expected information gain remains for Cycle 2 (exact Part A solver + tests + hidden-pattern causal checks) and Cycle 3 (Part B Board Report + exact waterfall + interactive Streamlit dashboard + `ml-quality-check`).

## Best Next Action & Justification
- **Action:** Clarify team metadata & deliverable preferences with the user, then proceed into Cycle 2 (`src/kirana10/cleaner.py`, `src/kirana10/part_a_solver.py`, `src/kirana10/margin_bridge.py`, `tests/`, and hidden-pattern causal checks).

## Iteration Delta (What Changed and Why)
- **Cycle 1 (2026-12-20):** Executed alphaXiv + web research (`docs/research-brief.md`) and two verified Python EDA passes (`experiments/eda_raw_audit.json`, `experiments/eda_deep_probes.json`, `docs/eda-report.md`). Moved H1–H4 from `UNTESTED` to `SUPPORTED`, revised H1 after discovering the dashboard already matches paise-fixed all-orders GMV (`₹2.0414 Cr -> ₹3.6968 Cr`), and isolated the exact `P01–P03` `2026-09-15` cutover and `126`-account / `9`-device / `4`-rider bijection.
