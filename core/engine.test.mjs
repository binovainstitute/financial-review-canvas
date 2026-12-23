import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { evaluateFinancialReview, formatMarkdownReport } from "./engine.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PY_SCRIPT = path.resolve(__dirname, "../skills/financial-review-expert/scripts/frc_calc.py");

function runPython(payload) {
  const out = execFileSync("python3", ["-B", PY_SCRIPT, "--json-str", JSON.stringify(payload)], {
    encoding: "utf-8",
  });
  return JSON.parse(out);
}

const CASES = [
  {
    name: "1. Zero revenue safety",
    payload: { currency: "IDR", current: { revenue: 0, netIncome: -50, ocf: -20 } },
    check: (r) => {
      assert.equal(r.pillars.pillar1_commonSize.status, "CRITICAL");
      assert.equal(r.healthGrade.grade, "F");
    },
  },
  {
    name: "2. Negative equity insolvency",
    payload: {
      currency: "IDR",
      current: {
        revenue: 1000,
        cogs: 700,
        opex: 250,
        netIncome: 20,
        ocf: 30,
        totalAssets: 800,
        totalEquity: -100,
        interestBearingDebt: 500,
      },
    },
    check: (r) => {
      assert.equal(r.pillars.pillar3_dupontRoe.negativeEquity, true);
      assert.equal(r.healthGrade.grade, "F");
    },
  },
  {
    name: "3. Fake Cash Trap (NAYZ pattern)",
    payload: {
      currency: "IDR",
      current: {
        revenue: 23860,
        cogs: 17179,
        opex: 10971,
        ebit: -4290,
        netIncome: -4290,
        ocf: 12200,
        totalAssets: 55000,
        totalEquity: 35000,
        cash: 14000,
        accountsReceivable: 4200,
        currentLiabilities: 12000,
      },
    },
    check: (r) => {
      assert.equal(r.pillars.pillar2_profitToCash.fakeCashTrap, true);
      assert.ok(["D", "F"].includes(r.healthGrade.grade));
    },
  },
  {
    name: "4. Leverage-Inflated ROE",
    payload: {
      currency: "USD",
      current: {
        revenue: 10000,
        cogs: 7000,
        opex: 2100,
        ebit: 900,
        interestExpense: 300,
        netIncome: 450,
        ocf: 300,
        totalAssets: 12000,
        totalEquity: 3000,
        interestBearingDebt: 5500,
      },
    },
    check: (r) => {
      assert.equal(r.pillars.pillar3_dupontRoe.leverageInflatedRoe, true);
      assert.equal(r.pillars.pillar5_solvency.status, "CRITICAL");
    },
  },
  {
    name: "5. Debt-free healthy company (MIKA pattern)",
    payload: {
      currency: "IDR",
      current: {
        revenue: 5368,
        cogs: 2432,
        opex: 1200,
        ebit: 1736,
        interestExpense: 0,
        ebt: 1736,
        netIncome: 1363,
        ocf: 1935,
        capex: 450,
        cash: 2500,
        restrictedCash: 100,
        accountsReceivable: 400,
        inventory: 120,
        accountsPayable: 250,
        currentAssets: 3200,
        currentLiabilities: 668,
        retainedEarnings: 4200,
        totalAssets: 8500,
        totalLiabilities: 1250,
        totalEquity: 7250,
        interestBearingDebt: 7,
      },
    },
    check: (r) => {
      assert.equal(r.healthGrade.grade, "A");
      assert.equal(r.pillars.pillar5_solvency.icrRatio, "Debt-Free (Zero Interest)");
      assert.equal(r.fdcBaselineHandoff.unrestrictedSafeCash, 2400);
    },
  },
  {
    name: "6. Multi-period YoY cash leakage & negative operating leverage",
    payload: {
      currency: "IDR",
      periodDays: 365,
      prior: {
        revenue: 10000,
        cogs: 6000,
        opex: 2000,
        accountsReceivable: 1500,
        inventory: 1000,
        accountsPayable: 800,
      },
      current: {
        revenue: 11000,
        cogs: 7040,
        opex: 2600,
        ebit: 1360,
        interestExpense: 200,
        netIncome: 900,
        ocf: 650,
        cash: 900,
        accountsReceivable: 2400,
        inventory: 1400,
        accountsPayable: 850,
        currentLiabilities: 2200,
        totalAssets: 9000,
        totalEquity: 4500,
        interestBearingDebt: 2000,
      },
    },
    check: (r) => {
      assert.equal(r.pillars.pillar1_commonSize.revenueGrowthPct, 10);
      assert.equal(r.pillars.pillar1_commonSize.opexGrowthPct, 30);
      assert.ok(r.pillars.pillar4_workingCapital.cashLeakage.cashLockedByDso > 0);
    },
  },
  {
    name: "7. Partial data (P&L only)",
    payload: {
      currency: "USD",
      current: { revenue: 500, cogs: 250, opex: 150, netIncome: 80 },
    },
    check: (r) => {
      assert.equal(r.pillars.pillar1_commonSize.status, "SAFE");
      assert.equal(r.pillars.pillar2_profitToCash.status, "MISSING");
      assert.equal(r.pillars.pillar4_workingCapital.status, "MISSING");
      assert.equal(r.pillars.pillar5_solvency.status, "MISSING");
    },
  },
  {
    name: "8. Altman Z'-Score Distress Zone",
    payload: {
      currency: "USD",
      current: {
        revenue: 400,
        cogs: 320,
        opex: 120,
        ebit: -40,
        interestExpense: 25,
        netIncome: -65,
        ocf: -10,
        cash: 30,
        accountsReceivable: 60,
        currentAssets: 110,
        currentLiabilities: 260,
        retainedEarnings: -150,
        totalAssets: 500,
        totalLiabilities: 460,
        totalEquity: 40,
        interestBearingDebt: 200,
      },
    },
    check: (r) => {
      assert.ok(r.pillars.pillar5_solvency.altmanZPrime.zPrimeScore < 1.23);
      assert.equal(r.healthGrade.grade, "F");
    },
  },
];

let passed = 0;
for (const tc of CASES) {
  const jsRes = evaluateFinancialReview(tc.payload);
  tc.check(jsRes);

  const pyRes = runPython(tc.payload);
  assert.deepEqual(jsRes, pyRes, `Python/Node parity mismatch on case: ${tc.name}`);

  const md = formatMarkdownReport(jsRes);
  assert.ok(md.includes("## Financial Review Health Grade:"), `Markdown report invalid on: ${tc.name}`);
  passed += 1;
}

console.log(`ALL ${passed}/${CASES.length} NODE ENGINE TESTS & PYTHON PARITY CHECKS PASSED.`);
