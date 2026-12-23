# Financial Review Canvas: 5 Diagnostic Pillars & Benchmarks

> Publisher: Binova Institute (PT Inovasi Berdampak Besar) | License: CC BY-SA 4.0
> Official Toolkit: https://binovainstitute.com/financial-review-canvas/

## Table of Contents

1. Role in the Binova Open-Source CFO Suite
2. The 5 Diagnostic Pillars & Thresholds
3. Locked Health Grade Rules (A to F)
4. 4-Number Baseline Handoff to Financial Decision Canvas
5. Audited Public Benchmarks (IDX FY2025)

## 1. Role in the Binova Open-Source CFO Suite

- **Financial Review Canvas (`financial-review-expert`):** Backward-looking **Medical Check-Up** of trailing 3 to 24 month financial statements (P&L, Balance Sheet, Cash Flow). Exposes margin drift, working capital cash leakage, Fake Cash Traps, and balance-sheet fragility.
- **Financial Decision Canvas (`financial-decision-expert`):** Forward-looking **5-Gate Decision Stress-Test** for a specific upcoming capital commitment (CapEx, branch, hiring, debt, or large contract). Consumes the 4 verified baseline numbers produced here.

## 2. The 5 Diagnostic Pillars & Thresholds

### Pillar 1: Common-Size P&L & Operating Leverage
- **Formulas:**
  - `COGS % = (COGS / Revenue) * 100`
  - `GPM % = (Gross Profit / Revenue) * 100`
  - `OPEX % = (OPEX / Revenue) * 100`
  - `OPM % = (EBIT / Revenue) * 100`
  - `NPM % = (Net Income / Revenue) * 100`
- **Multi-Period Operating Leverage:** Compare `OPEX Growth %` vs `Revenue Growth %`.
  - **SAFE:** Positive operating margin AND (`OPEX Growth <= 50% of Revenue Growth` during expansion, or OPEX reduced faster than revenue drop).
  - **CAUTION:** Positive operating margin, but OPEX growing faster than revenue (negative operating leverage) or GPM compressed by `>= 2.0pp`.
  - **CRITICAL:** `Revenue <= 0`, OR `EBIT <= 0` (Operating Loss), OR `NPM <= 0%`.

### Pillar 2: Profit-to-Cash Bridge & Fake Cash Trap Screen
- **Formulas:**
  - `Cash Gap = OCF - Net Income`
  - `Quality of Income (QoI) = OCF / Net Income` (defined when `Net Income > 0`)
  - `Free Cash Flow (FCF) = OCF - CapEx`
- **Thresholds:**
  - **SAFE:** `Net Income > 0` AND `QoI >= 1.0x`.
  - **CAUTION:** `Net Income > 0` AND `0.8x <= QoI < 1.0x`.
  - **CRITICAL:** `Net Income <= 0` OR `QoI < 0.8x`.
- **Fake Cash Trap Rule (NAYZ Pattern):** Whenever `OCF > 0` while `Net Income <= 0`, flag **CRITICAL: Fake Cash Trap**. Positive cash flow during a net loss typically signals one-off receivables liquidation, inventory fire-sales, or stretched payables rather than healthy earnings.

### Pillar 3: 3-Factor & 5-Factor DuPont ROE Breakdown
- **3-Factor Formula:**
  - `ROE = Net Profit Margin (NI / Rev) x Asset Turnover (Rev / Total Assets) x Equity Multiplier (Total Assets / Total Equity)`
- **5-Factor Formula (when EBIT & EBT are provided):**
  - `ROE = Tax Burden (NI / EBT) x Interest Burden (EBT / EBIT) x EBIT Margin (EBIT / Rev) x Asset Turnover x Equity Multiplier`
- **Thresholds & Fragility Flags:**
  - **Insolvency Guard:** If `Total Equity <= 0`, classify immediately as **CRITICAL (Negative or Zero Equity)** without dividing by zero.
  - **Leverage-Inflated ROE Warning:** Flag explicitly whenever `Equity Multiplier > 2.5x` is driving ROE while `NPM < 10.0%` or `QoI < 0.8x`. High ROE created by heavy debt collapses rapidly when revenue dips.
  - **SAFE:** `ROE >= 15.0%` AND `Equity Multiplier <= 2.5x` AND `NPM > 0%`.
  - **CAUTION:** `0% < ROE < 15.0%` OR (`ROE >= 15.0%` with `Equity Multiplier > 2.5x`).
  - **CRITICAL:** `ROE <= 0%` OR `Total Equity <= 0`.

### Pillar 4: Working Capital, CCC & Nominal Cash Leakage
- **Formulas (using `periodDays`, default `365`; use `90` for Qtr or `180` for 6M):**
  - `DSO = (Accounts Receivable / Revenue) * periodDays`
  - `DIO = (Inventory / COGS) * periodDays`
  - `DPO = (Accounts Payable / COGS) * periodDays`
  - `CCC = DSO + DIO - DPO`
  - `Quick Ratio = (Cash + Accounts Receivable) / Current Liabilities`
- **Nominal Cash Leakage (Multi-Period):**
  - `Cash Locked by DSO Change = (Current DSO - Prior DSO) * (Current Revenue / periodDays)`
  - `Cash Locked by DIO Change = (Current DIO - Prior DIO) * (Current COGS / periodDays)`
  - `Cash Released by DPO Change = (Current DPO - Prior DPO) * (Current COGS / periodDays)`
  - Positive DSO/DIO cash locked means extra rupiah/dollars were absorbed out of the bank account simply because collections or inventory slowed down.
- **Thresholds:**
  - **SAFE:** `DSO <= 70d` AND (if Quick Ratio present, `>= 1.5x`).
  - **CAUTION:** `DSO 71d to 90d` OR (`Quick Ratio 1.0x to 1.49x`).
  - **CRITICAL:** `DSO > 90d` OR (`Quick Ratio < 1.0x`).
  - **Partial Rule:** If `DSO` is available without `DIO`/`DPO`, return `status = "PARTIAL"`, fire `dsoAlert` if `DSO > 70d`, and keep `CCC` as `MISSING`.

### Pillar 5: Solvency, Debt Service & Private Altman Z'-Score
- **Formulas:**
  - `Interest-Bearing DER = Interest-Bearing Debt / Total Equity`
  - `ICR = EBIT / Interest Expense`
  - **Altman Z'-Score (Private Firm Model, 1983):**
    - `Z' = 0.717*X1 + 0.847*X2 + 3.107*X3 + 0.420*X4 + 0.998*X5`
    - `X1 = (Current Assets - Current Liabilities) / Total Assets`
    - `X2 = Retained Earnings / Total Assets`
    - `X3 = EBIT / Total Assets`
    - `X4 = Book Value of Equity / Total Liabilities`
    - `X5 = Revenue / Total Assets`
- **Thresholds:**
  - **DER:** `SAFE <= 1.0x`, `CAUTION 1.01x to 1.5x`, `CRITICAL > 1.5x` (or `Total Equity <= 0`).
  - **ICR:** `SAFE >= 3.0x` (or `Interest Expense == 0` with `EBIT > 0`), `CAUTION 2.0x to 2.99x`, `CRITICAL < 2.0x`.
  - **Altman Z'-Score:** `SAFE > 2.90`, `GREY ZONE 1.23 to 2.90`, `DISTRESS < 1.23`. Omit and mark `MISSING` if any of the 5 inputs is absent.

## 3. Locked Health Grade Rules (A to F)

Never soften a mathematically triggered Health Grade:
- **Grade A (Strong & Expansion-Ready):** 0 Critical pillars and 0 Caution pillars across evaluated pillars.
- **Grade B (Healthy with Watch-Items):** 0 Critical pillars and 1 to 2 Caution pillars.
- **Grade C (Fragile / Margin or Working-Capital Strain):** 0 Critical pillars with >= 3 Caution pillars, OR exactly 1 Critical pillar (provided it is not Fake Cash Trap, Negative Equity, or Z' Distress).
- **Grade D (High Risk / Restructure Required):** 2 Critical pillars, OR **Fake Cash Trap** detected, OR **Altman Z' Distress (`< 1.23`)**.
- **Grade F (Critical Distress / Insolvency Risk):** >= 3 Critical pillars, OR **Negative/Zero Equity**, OR simultaneous Operating Loss and Negative OCF.

## 4. 4-Number Baseline Handoff to Financial Decision Canvas

Every completed audit must output these 4 verified baselines ready for `financial-decision-expert`:
1. **Unrestricted Safe Cash:** `Cash - Restricted Cash` (warn if restricted cash such as Output VAT or customer deposits was not separated).
2. **Gross Profit Margin (GPM %):** Verified baseline for Gate 2 BEP & Margin of Safety.
3. **Days Sales Outstanding (DSO):** Verified baseline for Gate 1 cash velocity.
4. **Debt Headroom (DER & ICR):** Verified baseline for Gate 5 borrowing capacity.

## 5. Audited Public Benchmarks (IDX FY2025)

| Ticker | Company | Key FY2025 Profile | Health Grade | Core Diagnostic Lesson |
| :--- | :--- | :--- | :--- | :--- |
| **NAYZ** | PT Hassana Boga Sejahtera Tbk (F&B, Medium) | Sales IDR 23.86B (-31.9%), GPM 28.0%, Net Loss -IDR 4.29B, OCF +IDR 12.20B | **Grade D/F** | **Fake Cash Trap:** Positive OCF from one-off receivables liquidation masked severe operating losses. |
| **PPGL** | PT Prima Globalindo Logistik Tbk (Logistics, Medium) | Sales IDR 175.0B (-17.5%), Net Income IDR 7.1B, OCF IDR 23.1B (QoI 3.25x), DSO 83d, ROE 9.25% | **Grade C** | Strong cash collection, but shrinking top line and long DSO require reversible leasing over heavy CapEx. |
| **MIKA** | PT Mitra Keluarga Karyasehat Tbk (Healthcare, Large) | Sales IDR 5,368.3B (+10.1%), GPM 54.7%, NPM 25.4%, QoI 1.42x, Quick Ratio 4.34x, ROE 18.8%, DER 0.001x | **Grade A** | Clean 5-pillar health: thick margins, strong cash conversion, deep reserves, virtually debt-free. |
| **MYOR** | PT Mayora Indah Tbk (FMCG, Large) | Sales IDR 38,680B (+7.2%), GPM 22.0%, Net Income IDR 2,860B, OCF IDR 1,520B (QoI 0.53x), DSO 81.6d, ICR 6.27x | **Grade B/C** | Paper-profit warning (QoI 0.53x) and 81.6d DSO; margin & interest-cost recovery rebounded net income +31.2% in 9M 2026. |
