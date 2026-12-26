# Financial Review Canvas (v1.0.0)

**Open-Source 5-Pillar Trailing Financial Diagnostic & CFO Check-Up Toolkit** by **Binova Institute (PT Inovasi Berdampak Besar)**.

Before stress-testing a new CapEx, branch expansion, hiring plan, or debt commitment in the [Financial Decision Canvas](https://binovainstitute.com/financial-decision-canvas/), diagnose your trailing 3 to 24 month financial statements first with the **Financial Review Canvas** to detect Fake Cash Traps, Leverage-Inflated ROE, working capital cash leakage, and solvency pressure.

- **Official Page**: https://binovainstitute.com/financial-review-canvas/
- **Open Access Google Drive Folder**: https://drive.google.com/drive/folders/1yp9V6MqkF_b6b2z4yC31nl-GNcOUBqII
- **6-Tab Google Sheets Auto-Diagnostic Workbook**: https://docs.google.com/spreadsheets/d/1QTzZKxMTL3Pm3uRlMJaOWTl9vwrO8M3F9akKeVdvX2I/edit
- **Companion Framework (Forward Stress-Testing)**: https://github.com/binovainstitute/financial-decision-canvas

## What Is Included

| Asset | Path / Location | Purpose |
| :--- | :--- | :--- |
| **Fillable PDF #1** | `canvas-pdf/Financial_Review_Canvas_Executive_Checkup.pdf` | 5-Pillar check-up + Locked Health Grade (A to F) + 4-Number Handoff |
| **Fillable PDF #2** | `canvas-pdf/Financial_Review_12_Red_Flags_and_90Day_Fix_Plan.pdf` | 12 structural red flags checklist + 90-day cash release plan |
| **Offline HTML App** | `app/Financial_Review_Canvas_App.html` | 100% client-side, zero-network diagnostic app with IDX FY2025 presets |
| **6-Tab Google Sheet** | [Open Workbook](https://docs.google.com/spreadsheets/d/1QTzZKxMTL3Pm3uRlMJaOWTl9vwrO8M3F9akKeVdvX2I/edit) | Pre-loaded with MYOR IDX FY2025 sample + live cross-tab formulas |
| **Node.js Core Engine** | `core/engine.mjs` + `core/engine.test.mjs` | Zero-dependency ESM module, MCP-Server ready, 100% parity with Python |
| **AI CFO Skill** | `skills/financial-review-expert/` | Modular agentic skill (`SKILL.md`, `SKILL-chat.md`, Python engine & linter) |
| **IDX FY2025 Benchmarks** | `datasets/idx-fy2025-benchmarks.json` | Audited public benchmarks (`NAYZ`, `PPGL`, `MIKA`, `MYOR`) |

## The 5 Diagnostic Pillars

1. **Common-Size P&L & Operating Leverage**: Tracks GPM %, OPM %, NPM %, and flags negative operating leverage (OPEX growing faster than revenue) or silent margin erosion (GPM drop >= 2.0 pp).
2. **Profit-to-Cash Bridge & Fake Cash Trap Screen**: Measures Quality of Income (`OCF / Net Income`), Free Cash Flow, and detects the Fake Cash Trap (positive OCF during a Net Loss).
3. **3-Factor & 5-Factor DuPont ROE**: Decomposes ROE into Net Margin, Asset Turnover, and Equity Multiplier, flagging Leverage-Inflated ROE (`Equity Multiplier > 2.5x` with weak margin or QoI).
4. **Working Capital, CCC & Nominal Cash Leakage**: Computes DSO, DIO, DPO, Cash Conversion Cycle, Quick Ratio, and exact nominal cash locked by DSO/DIO expansion vs prior period.
5. **Solvency (DER, ICR) & Private Altman Z'-Score**: Evaluates Interest-Bearing DER, Interest Coverage Ratio, and Private-Firm Altman Z'-Score (`> 2.90` Safe, `1.23 to 2.90` Grey Zone, `< 1.23` Distress).

## 4-Number Baseline Handoff to Financial Decision Canvas

Every completed review outputs 4 verified baseline numbers ready for Gates 1 to 4 of the **Financial Decision Canvas**:
1. **Unrestricted Safe Cash** (Total Cash minus Output VAT, tax reserves, and customer deposits)
2. **Gross Profit Margin (GPM %)**
3. **Days Sales Outstanding (DSO)**
4. **Debt Headroom (DER & ICR)**

## Quick Verification

```bash
npm test
```

Runs all 8 Node.js edge-case tests with 100% cross-language parity against Python `frc_calc.py`, plus the static & chat-parity linter.


## Binova Open-Source Decision Ecosystem

Use Financial Review Canvas together with the other zero-dependency frameworks from Binova Institute:
- **Step 1 (Pre-Launch Idea & Pricing Validation):** [Business Simulator (v1.0.0)](https://github.com/binovainstitute/business-simulator) ([Web Page](https://binovainstitute.com/business-simulator/)) - validate market demand, WTP, and correlated unit economics before capital commitment.
- **Step 2 (Historical Financial Audit):** **Financial Review Canvas (v1.0.0)** (this repository) - audit trailing statements and extract 4 verified baseline numbers.
- **Step 3 (Capital Allocation Stress-Test):** [Financial Decision Canvas (v1.2.0)](https://github.com/binovainstitute/financial-decision-canvas) ([Web Page](https://binovainstitute.com/financial-decision-canvas/)) - stress-test CapEx, expansion, hiring, and debt across 5 gates.

## License & Corporate Training

- **Content, Canvases, PDFs, Sheets, Datasets & Skill Docs**: CC BY-SA 4.0 (`LICENSE-CONTENT`)
- **Code, HTML App, Node.js & Python Engines**: Apache 2.0 (`LICENSE`)
- **100% Private Internal Corporate Use**: Free to use internally without sharing confidential company data.
- **Executive Workshops & Corporate Training**: https://tally.so/r/0V8M0Q | `info@binovainstitute.com`
