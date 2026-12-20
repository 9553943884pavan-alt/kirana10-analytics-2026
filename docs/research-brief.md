# Research Brief: Kirana10 Unit Economics & Forensic Analytics

> Research synthesis (Loop A & Loop B). Grounded in primary papers retrieved via `alphaxiv` and industry FP&A / quick-commerce benchmarks. Hypotheses remain `UNTESTED` until measured on `data/raw/`.

## 1. Problem & Success Metric
- **Task:** Forensic business analytics across 6 relational operational tables (1 Apr – 30 Nov 2026, IST) for a 10-minute quick-commerce grocery app (Kirana10).
- **Primary Units of Analysis:** Order (`order_id`), Customer (`customer_id`), Device (`device_id`), Dark Store (`store_id`), Rider (`rider_id`), City × Day × App Version (`app_sessions_daily`), City × Day × Channel (`marketing_spend`).
- **Evaluation Criteria:**
  - Part A (40 marks): Exact numerical accuracy on A1–A10 (±0.5% numeric, ±0.2 pp percentages).
  - Part B (60 marks + 5 bonus): Diagnosis (20), Quantification with an exact additive Sep→Nov CM/order waterfall (15), Actionable ₹-sized 90-day recommendations (15), Executive communication (10), Interactive dashboard (+5).

## 2. Methodological Pillars & Literature Synthesis

| Analytical Pillar | Academic / Industry Source | Protocol Fit | Planned Application to Kirana10 | Limitations / Caveats |
| :--- | :--- | :--- | :--- | :--- |
| **Exact Additive Margin Bridge** | McKinsey Pocket Margin Waterfall & Kitagawa / Shapley exact decomposition | Exact fit — Kirana10's Finance CM equation is strictly linear per delivered order | Decompose `CM_Nov - CM_Sep` identically (`₹0.00` residual) across Gross Margin (`0.24*GMV`), Discounts (`FEST50` vs other), Delivery Fee, Rider Time (`1.50*delivered_minutes`), PG Fee, and Refunds (Hyderabad ring vs organic), plus exact Mix vs Rate split | Per-order bridge isolates unit margin; pair with monthly total ₹ impact (`ΔCM/order × orders`) for CEO's 90-day sizing |
| **Insider Refund Ring & Promo Abuse Graph Detection** | [PromoGuardian (Meituan/PKU/UIUC, 2025)](https://www.alphaxiv.org/abs/2510.12652?utm_source=alphaxiv-mcp&utm_medium=mcp); [SliceNDice (Columbia/Snap, 2019)](https://www.alphaxiv.org/abs/1908.07087?utm_source=alphaxiv-mcp&utm_medium=mcp); [Relational GNNs for Super-App Fraud (Rappi/UCB, 2021)](https://www.alphaxiv.org/abs/2107.13673?utm_source=alphaxiv-mcp&utm_medium=mcp) | Strong conceptual fit — Kirana10 has `rider_id`, `customer_id`, `device_id`, `pincode`, `refunds` | Build bipartite `(rider_id, customer_id)` refund graphs, test per-rider binomial excess refund rates, inspect shared `device_id` / `pincode` / refund reasons / timing clusters to cleanly separate collusive ring from normal refunds (A7 & marketing abuse) | Dataset is ~5 lakh rows — deterministic graph components + statistical anomaly thresholds (z-score / Fisher exact / concentration ratio) are more transparent, auditable, and exact for A7 than black-box GNNs |
| **Simpson's Paradox & Stratified App Rollout Evaluation** | [De-paradox Tree (2026)](https://www.alphaxiv.org/abs/2603.02174?utm_source=alphaxiv-mcp&utm_medium=mcp); [Finding Non-Redundant Simpson's Paradox (2025)](https://www.alphaxiv.org/abs/2511.00748?utm_source=alphaxiv-mcp&utm_medium=mcp); [Beyond Simpson's Paradox (2026)](https://www.alphaxiv.org/abs/2606.22711?utm_source=alphaxiv-mcp&utm_medium=mcp) | Exact fit for A8 (`app_sessions_daily.csv`) | Compare pooled `4.9` vs `5.0` conversion against city-stratified (`5.0`-session-weighted) difference, AND check city × date rollout timing (temporal confounding check) to quantify confidence in the rollback verdict | Observational rollout (not randomized user-level A/B); verify both city-level and city×week consistency to bound confounding risk |
| **Delivery Reliability & Long-Term Repeat Retention** | [What is the Long-Term Value of Reliability? / Chronos LTV (Uber & Stanford, 2026)](https://www.alphaxiv.org/abs/2606.11526?utm_source=alphaxiv-mcp&utm_medium=mcp) | High fit for A4, A5, A6 & 90-day ROI | Quantify exact 30-day repeat penalty of late first orders (`A5`), isolate store-level capacity degradation (`A6` + picker utilization), and convert prevented late orders into retained LTV + saved rider minutes (`₹1.50/min`) | Observational first-order lateness could correlate with city/hour; verify within-city / within-store lateness repeat penalty in Part B for causal confidence |
| **Coupon Cannibalization & Non-Incremental Attribution** | [CanniUplift (2026)](https://www.alphaxiv.org/abs/2607.05242?utm_source=alphaxiv-mcp&utm_medium=mcp); [FunnelCausalNet (Alibaba, 2026)](https://www.alphaxiv.org/abs/2608.11675?utm_source=alphaxiv-mcp&utm_medium=mcp); [Attributed, But Not Incremental (TikTok, 2026)](https://www.alphaxiv.org/abs/2606.26690?utm_source=alphaxiv-mcp&utm_medium=mcp) | High fit for A9 (`FEST50`) & A10 (Marketing CAC) | Separate existing-customer subsidy (`FEST50` cannibalization + AOV dilution) from genuinely incremental new demand; contrast headline October CAC (`A10`) against device-deduplicated CAC, conversion-to-first-order, retention, and payback/LTV by channel | Pre-post comparison on existing customers can include seasonal Diwali/festive effects; compare `FEST50` users vs non-`FEST50` existing customers (difference-in-differences) |
| **Quick-Commerce Dark-Store Unit Economics** | Indian q-commerce industry playbooks (Blinkit/Zepto CM0–CM2 structure) | Direct domain fit | Frame board recommendations around concrete q-commerce levers: basket AOV / minimum cart thresholds for coupons, picker staffing at bottleneck stores, rider-refund collusion controls, and LTV-weighted marketing reallocation | Keep all numbers 100% grounded in Kirana10's Finance cost model (`76%` COGS, `₹32 + ₹1.50/min` rider, `₹6` pack, `1.8%` PG) |

## 3. High-Priority EDA Plan (Pre-Cleaning Forensic Audit)
Before writing any Part A solver, our reusable EDA script (`scripts/run_eda.py`) must measure and verify:
1. **Exact table shapes, dtypes, nulls, and key uniqueness** across all 6 CSVs.
2. **Duplicate anatomy:** Exact full-row duplicates vs duplicate `order_id`s (and check `customers`, `refunds`, `stores`, `marketing_spend`, `app_sessions_daily` for duplicates too!).
3. **Test data anatomy:** Exact count & GMV of `QA*` customer accounts and `S000` store rows (and check for any overlap or other anomalous store/customer IDs).
4. **Timezone boundary impact:** Compare UTC vs IST (`Asia/Kolkata`) monthly order counts and date range boundaries (especially 31 Mar UTC -> 1 Apr IST and 30 Nov UTC -> 1 Dec IST!).
5. **POS billing migration anomaly:** Detect exact stores, exact cutover dates/timestamps, and exact affected columns (`gmv`, `discount`, `delivery_fee`?) and scaling factor (`100x` paise vs rupees?) by comparing distributions and `refunds.amount_inr / orders.gmv` ratios!
6. **Dashboard reconciliation check:** Reproduce CEO's ₹2.04 Cr (April) and ₹3.70 Cr (November) headline numbers to discover the exact BI dashboard query bug(s).
7. **Hidden patterns ("some that are not in the notes"):**
   - Multi-account `device_id` clusters by `acquisition_channel` and `coupon_code` (referral/WELCOME100/FEST50 farming?).
   - Refund anomalies by city, store, `rider_id`, `customer_id`, `device_id`, `reason`, `payment_method`, and refund-to-GMV ratio (>100%?).
   - Store operational anomalies: `stores.csv` open dates, `area_sqft`, `current_pickers` vs monthly order volume, late rate trends, cancellation rate trends, `promised_minutes` shifts (`10` vs `15`).
   - `app_sessions_daily.csv` city × version × month rollout curves.
   - `marketing_spend.csv` monthly spend spikes, missing days, city/channel shifts, and non-ordering signups.

## 4. Open Methodological Questions (To Resolve From EDA)
1. Does the POS migration affect only `gmv`, or also `discount` and `delivery_fee`? Is the cutover clean by `store_id` + timestamp (or date), and is it strictly `100x`?
2. Are there partial/near duplicates on `order_id` (e.g., different `status` or timestamps), or strictly exact full-row duplicates?
3. Are there any duplicate `refund_id`s, refunds on cancelled orders, refunds exceeding `gmv`, or refunds on `QA`/`S000` orders?
4. Do any orders fall outside `2026-04-01` to `2026-11-30` once converted to IST (e.g., late-night 30 Nov UTC rolling into 1 Dec IST)?
5. How sharp is the separation of the Hyderabad insider refund ring in A7 (exact bipartite component vs statistical cutoff)?

## Sources
- PromoGuardian: https://www.alphaxiv.org/abs/2510.12652?utm_source=alphaxiv-mcp&utm_medium=mcp
- SliceNDice: https://www.alphaxiv.org/abs/1908.07087?utm_source=alphaxiv-mcp&utm_medium=mcp
- Relational GNNs for Fraud Detection in a Super-App Environment: https://www.alphaxiv.org/abs/2107.13673?utm_source=alphaxiv-mcp&utm_medium=mcp
- De-paradox Tree: https://www.alphaxiv.org/abs/2603.02174?utm_source=alphaxiv-mcp&utm_medium=mcp
- Finding Non-Redundant Simpson's Paradox: https://www.alphaxiv.org/abs/2511.00748?utm_source=alphaxiv-mcp&utm_medium=mcp
- Beyond Simpson's Paradox: https://www.alphaxiv.org/abs/2606.22711?utm_source=alphaxiv-mcp&utm_medium=mcp
- What is the Long-Term Value of Reliability? (Chronos LTV): https://www.alphaxiv.org/abs/2606.11526?utm_source=alphaxiv-mcp&utm_medium=mcp
- CanniUplift: https://www.alphaxiv.org/abs/2607.05242?utm_source=alphaxiv-mcp&utm_medium=mcp
- FunnelCausalNet: https://www.alphaxiv.org/abs/2608.11675?utm_source=alphaxiv-mcp&utm_medium=mcp
- Attributed, But Not Incremental: https://www.alphaxiv.org/abs/2606.26690?utm_source=alphaxiv-mcp&utm_medium=mcp
