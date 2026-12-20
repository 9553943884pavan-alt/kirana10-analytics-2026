# Hack4Hack Analytics Challenge 2026 — Round 1: The Kirana10 Case

> Source of truth: [Analytics_Challenge_2026_Round1_Problem_Statement.pdf](Analytics_Challenge_2026_Round1_Problem_Statement.pdf) (10 pages).

## 1. Business Situation
- **Company:** Kirana10 (fictional 10-minute quick-commerce grocery app, 25 real dark stores + 1 lab store `S000` across 7 cities: Bengaluru, Mumbai, Delhi, Hyderabad, Pune, Lucknow, Jaipur).
- **Period:** 1 April 2026 to 30 November 2026 (8 months, ~4.99 lakh raw order rows).
- **Core Mystery:** The BI dashboard claims monthly GMV grew from **₹2.04 crore in April** to **₹3.70 crore in November (+81%)**, celebrating festive campaign (`FEST50`), new app (`v5.0`), and store expansion. Yet Finance reports that in **October and November**, Kirana10 **lost money on almost every delivered order**.
- **CEO Ananya Rao's 6 Questions:**
  1. How much of our "growth" is real? Can I trust the dashboard?
  2. Why did contribution margin per order collapse, and how much does each cause explain?
  3. The product team says `v5.0` hurt conversion and wants to roll it back. Are they right?
  4. Ops in Hyderabad say refunds are "just noise". Are they?
  5. Where should the next rupee of marketing go?
  6. What exactly should we do in the next 90 days?

## 2. Dataset Schema (`data/raw/`)
1. `orders.csv` (~4.99 lakh rows): `order_id`, `customer_id`, `store_id`, `order_ts_utc`, `items`, `gmv`, `discount`, `coupon_code`, `delivery_fee`, `promised_minutes`, `delivered_minutes`, `rider_id`, `payment_method`, `status` (`delivered` or `cancelled`).
2. `customers.csv` (~83,000 rows): `customer_id`, `signup_ts_utc`, `city`, `acquisition_channel` (`organic`, `referral`, `google_ads`, `meta_ads`, `influencer`), `device_id` (hashed), `pincode`.
3. `refunds.csv` (~16,800 rows): `refund_id`, `order_id`, `refund_ts_utc`, `amount_inr`, `reason`.
4. `stores.csv` (26 rows): `store_id`, `city`, `open_date`, `area_sqft`, `current_pickers`.
5. `marketing_spend.csv` (~5,800 rows, daily): `date_ist`, `city`, `channel`, `spend_inr`.
6. `app_sessions_daily.csv` (~2,200 rows, daily): `date_ist`, `city`, `app_version` (`4.9` or `5.0`), `sessions`, `orders_placed`.

## 3. Data Engineering Handover Notes (Known & Hinted Issues)
1. **Timezone:** All `*_utc` columns are UTC; **every business answer uses IST (UTC+05:30)**, and **weeks start on Monday**.
2. **Ingestion Retries:** Pipeline retries on warehouse timeouts ("We think it's fine.") -> suspected duplicate rows.
3. **Test Data:** Engineering test accounts start with `QA` (`customer_id`), and lab store `S000` is not a real store.
4. **POS Billing Migration:** Some stores moved to a new billing (POS) system during the year; refunds system was NOT changed and always records rupees -> suspected currency/unit scaling bug (e.g., paise vs rupees = 100x) in `orders.csv`!
5. **App Sessions Source:** `app_sessions_daily.csv` comes from app analytics, not the orders DB; use for conversion questions only.
6. **Store Headcount:** `current_pickers` is today's headcount only (no history).
7. **Marketing Attribution:** Marketing credits each customer to `acquisition_channel` (potential multi-account / referral / device abuse or quality trap).
8. **Hidden Patterns Warning:** *"Don't stop at 'cleaning'. Each problem in the notes above (and some that are not in the notes) moves the numbers the CEO is looking at."*

## 4. Finance Cost Model (Per Clean Delivered Order)
Cancelled orders have zero revenue and zero cost (exclude them).

| Line | Formula / Rule |
| :--- | :--- |
| Net revenue | `gmv - discount + delivery_fee` |
| − Cost of goods (COGS) | `0.76 * gmv` |
| − Rider payout | `32 + 1.50 * delivered_minutes` |
| − Packaging | `6` per order |
| − Payment gateway | `0.018 * net_revenue` for `UPI` and `card` only (`0` for `COD`) |
| − Refunds | Sum of `amount_inr` from `refunds.csv` on that `order_id`, attributed to the **order's IST month** |
| **= Contribution Margin (CM)** | `net_revenue - cogs - rider_payout - packaging - payment_gateway - refunds` |

- **"Late" definition:** `delivered_minutes > promised_minutes + 5`.
- **"Clean data" definition (Part A):** exact duplicate rows removed, `QA` accounts and store `S000` removed, and every amount in rupees. Unless a question says otherwise, use clean **delivered** orders only.

## 5. Part A Questions (40 Marks, 4 Marks Each)
- **A1 (Real orders):** Clean delivered orders between 1 April and 30 November 2026 (IST) -> integer.
- **A2 (October revenue):** Total net revenue (`gmv - discount + delivery_fee`) of clean delivered orders placed in October 2026 (IST) -> ₹ rounded to nearest rupee.
- **A3 (The collapse):** Average CM per delivered order for September 2026 and November 2026 (IST order month) -> two ₹ values (2 decimals).
- **A4 (Do they come back?):** Customers who signed up on or after 1 April 2026 (IST) and whose first delivered order was in July 2026 (IST): cohort size (integer) and % placing next delivered order within 30 days (`<= 720 hours`) of first -> integer and % (2 decimals).
- **A5 (The cost of being late):** Same definition as A4, for customers whose first delivered order was between 1 April and 31 August 2026 (IST): 30-day repeat % for late first order vs on-time first order -> two % (2 decimals).
- **A6 (The broken store):** Store with highest share of late deliveries in November 2026 (IST), and Monday date (`YYYY-MM-DD`, IST) of the first week its weekly late share went above 25%.
- **A7 ("Just noise"?):** Refund-abusing group with inside help -> list of `rider_id`s involved, integer count of customer accounts in the group, and total ₹ refunded (nearest rupee) to those accounts over the whole period.
- **A8 (v5.0: roll back or not?):** 1 Sep – 30 Nov 2026 (IST): overall conversion (`orders_placed / sessions`) for `4.9` and `5.0` (% to 3 decimals), city-level `(conv_5.0 - conv_4.9)` weighted by each city's `5.0` sessions (percentage points to 3 decimals), and one word (`better` or `worse`).
- **A9 (Who used FEST50?):** Of all clean delivered orders with coupon `FEST50`, % placed by customers who already had a clean delivered order before 1 October 2026 (IST) (2 decimals); and for those existing customers, their average `gmv` per delivered order in Aug–Sep 2026 vs Oct–Nov 2026 (two ₹ values, 2 decimals).
- **A10 (The next marketing rupee):** October 2026 CAC for each paid channel (`google_ads`, `meta_ads`, `referral`, `influencer`) = October spend ÷ non-QA accounts signed up in October (IST) with that `acquisition_channel` -> four ₹ values (2 decimals), cheapest channel name, most expensive channel name.

## 6. Part B Requirements (60 Marks + up to 5 Bonus)
- Up to 12 pages (A4 or 16:9 slides), not counting page 1 (answer sheet) and appendix.
- Must include:
  1. Dashboard trust audit: rebuild monthly GMV & orders from clean data and explain gap from dashboard figures in ₹.
  2. Margin bridge waterfall: September CM/order -> November CM/order, quantifying ₹/order for every cause (bars MUST add up).
  3. Verdicts on `FEST50`, app `v5.0`, Hyderabad refunds, store operations, and marketing channels — each with a number and a confidence statement ("how sure you are and why").
  4. 90-day plan: 3 to 5 ranked actions with estimated monthly ₹ impact and measurement metric.
- Bonus (+5 marks): working interactive dashboard (e.g., Streamlit, Power BI, Tableau, Looker Studio) linked in submission.
