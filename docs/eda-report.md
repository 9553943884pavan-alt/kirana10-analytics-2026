# Forensic EDA Report — Kirana10 Raw Dataset Audit

> Generated from verified runs `experiments/eda_raw_audit.json` (`scripts/run_eda.py`) and `experiments/eda_deep_probes.json` (`scripts/run_deep_eda.py`). All figures are measured directly on `data/raw/`.

## 1. Raw Dataset Inventory & Integrity

| Table | Raw Rows | Cols | Exact Dup Rows | Primary Key Dupes | Null Columns | Date / Range (IST) |
| :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| `orders.csv` | 498,666 | 14 | **2,886** | **2,886** (`0` conflicts) | `coupon_code` (298,971), `delivered_minutes` & `rider_id` (19,788 — exactly all cancelled rows) | `2026-04-01 00:08` to `2026-11-30 23:59` |
| `customers.csv` | 83,091 | 6 | 0 | 0 | None | `2026-01-01 00:08` to `2026-11-30 23:54` |
| `refunds.csv` | 16,761 | 5 | 0 | 0 | None | Matches clean orders (`66` on QA/S000 excluded orders) |
| `stores.csv` | 26 | 5 | 0 | 0 | None | 25 real dark stores + lab store `S000` |
| `marketing_spend.csv` | 5,761 | 4 | 0 | N/A | None | `2026-04-01` to `2026-11-30` |
| `app_sessions_daily.csv` | 2,169 | 5 | 0 | N/A | None | `2026-04-01` to `2026-11-30` (`4.9` & `5.0`) |

**Zero corruption checks passed:** `0` negative/zero `gmv`, `0` negative `discount`, `0` `discount > gmv`, `0` negative `delivery_fee`, `0` `delivered_minutes <= 0`, `0` delivered orders missing `delivered_minutes`, `0` cancelled orders with `delivered_minutes`, `0` refunds on cancelled orders, `0` duplicate `refund_id`s, `0` orders with multiple refund rows, `0` `refund > gmv` (once Pune paise is fixed).

---

## 2. Verified Data Quality Bugs (Cleaning Rules)

1. **Exact Retry Duplicates (`orders.csv`):**
   - `2,886` exact full-row duplicates (`498,666 -> 495,780` unique `order_id`s).
   - `0` conflicting duplicate `order_id`s (`drop_duplicates()` removes 100% of duplicate keys).
2. **Test Accounts & Lab Store (`QA*` & `S000`):**
   - `240` `QA*` accounts in `customers.csv` (`82,851` real non-QA accounts).
   - In raw `orders.csv`, `2,550` rows belong to `QA*` accounts (which completely enclose all `1,787` `S000` lab-store rows, plus `763` QA orders at regular stores).
   - Coupon `TESTFREE` (`1,261` deduplicated rows) is **100% QA accounts** (`0` real customers).
3. **UTC -> IST Timezone Boundary (`Asia/Kolkata`, UTC+05:30):**
   - `29` raw orders have UTC timestamps on `2026-03-31 18:38–23:59Z`, which are `2026-04-01` in IST.
   - Once converted to IST, **100%** of orders fall strictly inside `2026-04-01` to `2026-11-30` IST (`0` spillover into December IST).
4. **Pune POS Billing Migration (Paise vs Rupees — Exact 100x Cutover):**
   - Affected stores: **exactly `P01`, `P02`, `P03`** (all 3 Pune dark stores).
   - Exact cutover boundary: **`2026-09-15 00:00:00+05:30` IST** (`2026-09-14T18:30:00Z`).
   - Affected rows: **`21,321`** deduplicated non-QA rows — **0 fractional GMV values** (100% integer paise), min GMV = `6,491` paise (`₹64.91`), `delivery_fee` = `1500/2500/4000` paise (`₹15/₹25/₹40`), `discount` = `15,000` paise (`₹150`).
   - All 22 other stores have max GMV = `₹2,320.85` and max `delivery_fee` = `₹40.00`.
   - **Critical Edge Case Caught:** `9` post-cutover Pune orders have `gmv` between `6,491` and `9,980` paise (`< 10,000`), all with `delivery_fee` of `2500` or `4000` paise. Using the exact store + date rule `(store_id in {P01, P02, P03}) & (date_ist >= 2026-09-15)` fixes all `21,321` rows cleanly — avoiding the 9-row bug a naive `gmv > 10000` threshold would introduce.

---

## 3. Core Business Findings Uncovered in EDA

### A. Dashboard Trust Audit (`₹2.04 Cr -> ₹3.70 Cr`, `+81%`)
- **Raw unfixed `orders.csv` export** explodes to **₹39.94 Cr** in November (`+1,854%`) due to Pune paise (`₹36.24 Cr` inflation across `P01/P02/P03`).
- **CEO's BI Dashboard (`₹2.04 Cr` Apr -> `₹3.70 Cr` Nov, `+81%`)** matches `SUM(gmv)` on **all rows (including cancelled, duplicates, QA/S000) after paise normalization**:
  - `raw_all_utc_fixed_pos`: `₹2.0414 Cr` (Apr) -> `₹3.6968 Cr` (Nov), **`+81.09%`** (exact match to CEO's rounded headline!).
- **Clean Delivered GMV (IST):** `₹1.9417 Cr` (Apr) -> `₹3.5266 Cr` (Nov), `+81.63%` — meaning dashboard GMV overstates clean delivered GMV by ~`₹17.5 Lakh` in November (cancelled orders ~4%, duplicates ~0.6%, QA/S000 ~0.5%).
- **The Deeper Illusion:** Clean **Net Revenue** grew only **+41.3%** (`₹1.90 Cr` -> `₹2.68 Cr`), NOT +81%, while **Total Contribution Margin collapsed from `+₹13.57 Lakh` (Apr) and `+₹10.59 Lakh` (Sep) to `-₹62.25 Lakh` (Nov)** (`74.5%` of November orders lost money!).

### B. Anatomy of the September -> November CM/Order Collapse (`+₹18.13` -> `-₹69.92`, `-₹88.05/order`)

| CM Line Item (₹/delivered order) | Apr 2026 | Sep 2026 | Oct 2026 | Nov 2026 | Δ (Nov − Sep) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Delivered Orders | 45,572 | 58,386 | 82,858 | 89,033 | +30,647 (+52.5%) |
| Avg GMV (AOV) | ₹426.07 | ₹430.54 | ₹391.80 | ₹396.10 | -₹34.44 |
| **Gross Margin (`0.24 × GMV`)** | **+₹102.26** | **+₹103.33** | **+₹94.03** | **+₹95.06** | **-₹8.27** |
| **− Discounts** | -₹12.14 | -₹15.69 | -₹98.64 | -₹96.91 | **-₹81.22** |
| **+ Delivery Fee** | +₹2.40 | +₹2.43 | +₹1.82 | +₹1.94 | **-₹0.49** |
| **− Rider Payout (`32 + 1.5×min`)** | -₹47.43 | -₹47.80 | -₹49.30 | -₹49.24 | **-₹1.44** |
| **− Packaging** | -₹6.00 | -₹6.00 | -₹6.00 | -₹6.00 | ₹0.00 |
| **− Payment Gateway (`1.8%` digital)** | -₹6.17 | -₹6.20 | -₹4.39 | -₹4.48 | **+₹1.72** |
| **− Refunds (order month)** | -₹3.13 | -₹11.95 | -₹11.72 | -₹10.29 | **+₹1.66** |
| **= Contribution Margin / Order** | **+₹29.78** | **+₹18.13** | **-₹74.19** | **-₹69.92** | **-₹88.05** |
| % Orders with CM < 0 | 20.58% | 25.08% | 75.40% | 74.48% | +49.40 pp |

### C. Five Distinct Root Causes Verified in Raw Data
1. **`FEST50` Discount Design & Order-Splitting Cannibalization (Biggest Driver: `-₹81.22/order` discount + `-₹8.27/order` AOV drop):**
   - `FEST50` launched 1 Oct 2026 with **flat ₹150 discount** on baskets as low as `₹299` (`96,277` delivered orders in Oct–Nov, **`₹1.444 Cr`** total discount!).
   - Basket size (`avg_gmv`) dropped from `₹430.54` (Sep) to `₹391.80` (Oct) and `avg_items` dropped from `4.86` to `4.42` — clear behavioral signature of existing customers splitting baskets to claim `₹150` repeatedly.
2. **Hyderabad Organized Insider Refund Ring (`₹20.64 Lakh` — 90% of Hyderabad refunds, 58% of company refunds!):**
   - **4 colluding riders** at stores `H02` and `H03`: **`RD1598`** (29.5% refund rate), **`RD8567`** (28.2%), **`RD9255`** (27.9%), **`RD6214`** (27.5%) — vs max `5.1%` for every other rider in the company!
   - **Exact 100% bijection on `126` customer accounts**: all `126` share **only `9` `device_id`s** and **`2` `pincode`s**, pay **`100%` UPI**, claim **`100%` `item_missing`**, have **`~₹745` avg GMV** (2× normal), and show a completely empty gap (`0` accounts with 3–8 ring-rider refunds; all `126` have `9–37` ring-rider refunds).
   - Started Aug 2026 (`₹1.90L`), escalated Sep (`₹5.07L`), Oct (`₹7.15L`), Nov (`₹6.51L`) -> **`₹20,64,098.22`** total refunded across all riders (`₹17,33,666.22` via the 4 colluding riders).
3. **App `v5.0` — Textbook Simpson's Paradox (DO NOT ROLL BACK!):**
   - Pooled Sep–Nov conversion looks worse: `v4.9` = **10.227%** vs `v5.0` = **7.731%** (`-2.496 pp`).
   - Within **every single one of the 7 cities**, `v5.0` beats `v4.9` by **+0.67 to +0.77 pp**! Pooled reversal occurs purely because `67%` of `v5.0` sessions are in lower-converting Tier-2 cities (`Pune`, `Jaipur`, `Lucknow`) vs only `4.6%` of `v4.9` sessions.
4. **Store `B03` Operational Collapse + Network-Wide Oct–Nov Congestion:**
   - **`B03` (Bengaluru)** has the smallest picker staff (`7` `current_pickers`, `443` Nov orders/picker) and collapsed from `2.6%` late (Aug) -> **`43.3%`** (Sep) -> **`68.3%`** (Oct) -> **`68.6%`** (Nov, `17.76 min` avg delivery!).
   - Simultaneously, **all other 24 stores** saw late rates double from `2.94%` (Sep) to `5.94%` (Oct) and `5.74%` (Nov) under the `FEST50` volume surge (plus a July network spike to `5.56%` to diagnose further).
5. **Marketing Channel Economics & `influencer` Spend Shock:**
   - October headline CAC preview: `referral` **`₹115.74`** (cheapest), `meta_ads` `₹181.06`, `google_ads` `₹224.82`, `influencer` **`₹3,711.42`** (most expensive — `₹9.61L` spend for `259` attributed signups!).
   - **Open forensic check for Cycle 2:** Test whether `influencer` spend drives unattributed `organic` signups (controlling for city & festive timing — raw city×day `r = 0.536` is city-size confounded), AND inspect the `106` non-Hyderabad shared-device accounts (`52` Mumbai, `39` Bengaluru, `9` Delhi, `6` Pune) for potential referral/`WELCOME100` multi-account abuse!
