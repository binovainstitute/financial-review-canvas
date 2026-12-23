/**
 * Binova Financial Review Canvas - Core Diagnostic Engine (v1.0.0)
 * Copyright 2026 Binova Institute (PT Inovasi Berdampak Besar)
 * Licensed under the Apache License, Version 2.0 (see LICENSE-CODE-APACHE-2.0.txt & NOTICE)
 * https://binovainstitute.com/financial-review-canvas/
 *
 * Zero-dependency ESM module with 100% deterministic parity to
 * skills/financial-review-expert/scripts/frc_calc.py.
 * MCP-Server ready: exports evaluateFinancialReview, formatMarkdownReport, and roundHalfUp.
 */

export function roundHalfUp(value, digits = 2) {
  const factor = Math.pow(10, digits);
  const sign = value < 0 ? -1 : 1;
  // Add small epsilon to mitigate binary floating-point representation drift (e.g. 1.005 * 100)
  const scaled = Math.abs(value) * factor;
  const rounded = Math.floor(scaled + 0.5) / factor;
  const result = sign * rounded;
  return Object.is(result, -0) ? 0 : result;
}

function num(obj, key) {
  if (!obj || obj[key] === undefined || obj[key] === null) return null;
  return Number(obj[key]);
}

function deriveIncomeFields(p) {
  const rev = num(p, "revenue");
  let cogs = num(p, "cogs");
  let gp = num(p, "grossProfit");
  if (gp === null && rev !== null && cogs !== null) gp = rev - cogs;
  if (cogs === null && rev !== null && gp !== null) cogs = rev - gp;

  const opex = num(p, "opex");
  let ebit = num(p, "ebit");
  if (ebit === null && gp !== null && opex !== null) ebit = gp - opex;

  const interest = num(p, "interestExpense");
  let ebt = num(p, "ebt");
  if (ebt === null && ebit !== null && interest !== null) ebt = ebit - interest;

  const ni = num(p, "netIncome");
  return {
    revenue: rev,
    cogs,
    grossProfit: gp,
    opex,
    ebit,
    interestExpense: interest,
    ebt,
    netIncome: ni,
  };
}

function pyFloat(v) {
  if (typeof v !== "number") return String(v);
  return Number.isInteger(v) ? v.toFixed(1) : String(v);
}

function formatComma0(val) {
  return Math.round(val).toLocaleString("en-US");
}

export function evaluateFinancialReview(payload) {
  if (!payload || typeof payload !== "object" || !payload.current || typeof payload.current !== "object") {
    throw new Error("Payload must include a 'current' period object.");
  }

  const currency = String(payload.currency ?? "IDR");
  const periodDays = Number(payload.periodDays || 365);
  if (periodDays <= 0) {
    throw new Error("periodDays must be greater than 0.");
  }

  const curRaw = payload.current;
  const priRaw = payload.prior && typeof payload.prior === "object" ? payload.prior : null;

  const cur = deriveIncomeFields(curRaw);
  const pri = priRaw ? deriveIncomeFields(priRaw) : null;

  if (cur.revenue === null) {
    throw new Error("Missing required input: current.revenue");
  }

  const rev = cur.revenue;
  const redFlags = [];
  const pillarStatuses = {};

  // -------------------------------------------------------------------------
  // PILLAR 1: Common-Size P&L & Operating Leverage
  // -------------------------------------------------------------------------
  let p1;
  if (rev <= 0) {
    p1 = {
      status: "CRITICAL",
      reason: "Zero or negative revenue; margins cannot be safely sustained.",
      revenue: roundHalfUp(rev, 2),
      gpmPct: "CRITICAL (Zero/Negative Revenue)",
      opmPct: "CRITICAL (Zero/Negative Revenue)",
      npmPct: "CRITICAL (Zero/Negative Revenue)",
    };
    redFlags.push("Zero or negative revenue reported in current period.");
  } else {
    const gpmPct = cur.grossProfit !== null ? roundHalfUp((cur.grossProfit / rev) * 100.0, 2) : null;
    const cogsPct = cur.cogs !== null ? roundHalfUp((cur.cogs / rev) * 100.0, 2) : null;
    const opexPct = cur.opex !== null ? roundHalfUp((cur.opex / rev) * 100.0, 2) : null;
    const opmPct = cur.ebit !== null ? roundHalfUp((cur.ebit / rev) * 100.0, 2) : null;
    const npmPct = cur.netIncome !== null ? roundHalfUp((cur.netIncome / rev) * 100.0, 2) : null;

    p1 = {
      revenue: roundHalfUp(rev, 2),
      cogsPct: cogsPct !== null ? cogsPct : "MISSING",
      gpmPct: gpmPct !== null ? gpmPct : "MISSING",
      opexPct: opexPct !== null ? opexPct : "MISSING",
      opmPct: opmPct !== null ? opmPct : "MISSING",
      npmPct: npmPct !== null ? npmPct : "MISSING",
    };

    let revGrowthPct = null;
    let opexGrowthPct = null;
    let gpmDeltaPp = null;

    if (pri && pri.revenue !== null && pri.revenue > 0) {
      revGrowthPct = roundHalfUp(((rev - pri.revenue) / pri.revenue) * 100.0, 2);
      p1.revenueGrowthPct = revGrowthPct;
      if (cur.opex !== null && pri.opex !== null && pri.opex > 0) {
        opexGrowthPct = roundHalfUp(((cur.opex - pri.opex) / pri.opex) * 100.0, 2);
        p1.opexGrowthPct = opexGrowthPct;
      }
      if (gpmPct !== null && pri.grossProfit !== null) {
        const priGpm = (pri.grossProfit / pri.revenue) * 100.0;
        gpmDeltaPp = roundHalfUp(gpmPct - priGpm, 2);
        p1.gpmDeltaPp = gpmDeltaPp;
      }
    } else {
      p1.periodComparison = "MISSING (provide prior period for YoY/QoQ growth)";
    }

    const negOpLev = revGrowthPct !== null && opexGrowthPct !== null && opexGrowthPct > revGrowthPct;
    const marginErosion = gpmDeltaPp !== null && gpmDeltaPp <= -2.0;
    if (negOpLev) {
      redFlags.push(`Negative operating leverage: OPEX grew ${pyFloat(opexGrowthPct)}% vs Revenue growth ${pyFloat(revGrowthPct)}%.`);
    }
    if (marginErosion) {
      redFlags.push(`Silent margin erosion: GPM dropped ${pyFloat(gpmDeltaPp)} percentage points.`);
    }

    if ((opmPct !== null && opmPct <= 0) || (npmPct !== null && npmPct <= 0)) {
      p1.status = "CRITICAL";
      redFlags.push("Core operations or bottom-line profitability is negative (OPM/NPM <= 0%).");
    } else if (negOpLev || marginErosion) {
      p1.status = "CAUTION";
    } else if (gpmPct === null && opmPct === null && npmPct === null) {
      p1.status = "MISSING";
    } else {
      p1.status = "SAFE";
    }
  }
  pillarStatuses.pillar1_commonSize = p1.status;

  // -------------------------------------------------------------------------
  // PILLAR 2: Profit-to-Cash Bridge & Fake Cash Trap Screen
  // -------------------------------------------------------------------------
  const ni = cur.netIncome;
  const ocf = num(curRaw, "ocf");
  const capex = num(curRaw, "capex");
  let fakeCashTrap = false;
  let qoiVal = null;
  let p2;

  if (ni !== null && ocf !== null) {
    const cashGap = roundHalfUp(ocf - ni, 2);
    const fcf = capex !== null ? roundHalfUp(ocf - capex, 2) : "MISSING";
    let p2Status;
    let p2Note;

    if (ni <= 0 && ocf > 0) {
      fakeCashTrap = true;
      p2Status = "CRITICAL";
      p2Note = "Fake Cash Trap signal: positive OCF during a Net Loss (NAYZ pattern).";
      redFlags.push(p2Note);
    } else if (ni <= 0 && ocf <= 0) {
      p2Status = "CRITICAL";
      p2Note = "Simultaneous Net Loss and negative Operating Cash Flow.";
      redFlags.push(p2Note);
    } else {
      qoiVal = roundHalfUp(ocf / ni, 2);
      if (qoiVal >= 1.0) {
        p2Status = "SAFE";
        p2Note = "Healthy profit-to-cash conversion (QoI >= 1.0x).";
      } else if (qoiVal >= 0.8) {
        p2Status = "CAUTION";
        p2Note = "Mild profit-to-cash lag (QoI 0.80x to 0.99x).";
      } else {
        p2Status = "CRITICAL";
        p2Note = `Paper profit warning: QoI is ${pyFloat(qoiVal)}x (< 0.80x); cash is stuck in working capital.`;
        redFlags.push(p2Note);
      }
    }

    p2 = {
      status: p2Status,
      netIncome: roundHalfUp(ni, 2),
      ocf: roundHalfUp(ocf, 2),
      cashGap,
      qoi: qoiVal !== null ? qoiVal : "N/A (Net Loss)",
      fcf,
      fakeCashTrap,
      note: p2Note,
    };
  } else {
    const missingInputs = [];
    if (ni === null) missingInputs.push("netIncome");
    if (ocf === null) missingInputs.push("ocf");
    p2 = { status: "MISSING", missingInputs };
  }
  pillarStatuses.pillar2_profitToCash = p2.status;

  // -------------------------------------------------------------------------
  // PILLAR 3: 3-Factor & 5-Factor DuPont ROE
  // -------------------------------------------------------------------------
  const totalAssets = num(curRaw, "totalAssets");
  const totalEquity = num(curRaw, "totalEquity");
  const negativeEquity = totalEquity !== null && totalEquity <= 0;
  let leverageInflatedRoe = false;
  let p3;

  if (negativeEquity) {
    p3 = {
      status: "CRITICAL",
      totalEquity: roundHalfUp(totalEquity, 2),
      negativeEquity: true,
      leverageInflatedRoe: false,
      note: "Negative or zero total equity indicates balance-sheet insolvency; ROE ratio is not meaningful.",
    };
    redFlags.push("Negative or zero book equity (insolvency warning).");
  } else if (ni !== null && rev > 0 && totalAssets !== null && totalAssets > 0 && totalEquity !== null) {
    const npmRatio = ni / rev;
    const assetTurnover = rev / totalAssets;
    const eqMultiplier = totalAssets / totalEquity;
    const roePct = roundHalfUp((ni / totalEquity) * 100.0, 2);
    const npmPctVal = roundHalfUp(npmRatio * 100.0, 2);
    const emVal = roundHalfUp(eqMultiplier, 2);
    const atVal = roundHalfUp(assetTurnover, 2);

    const qoiWeak = (qoiVal !== null && qoiVal < 0.8) || fakeCashTrap;
    leverageInflatedRoe = emVal > 2.5 && roePct > 0 && (npmPctVal < 10.0 || qoiWeak);
    if (leverageInflatedRoe) {
      redFlags.push(
        `Leverage-Inflated ROE: Equity Multiplier is ${pyFloat(emVal)}x (> 2.5x) while NPM is ${pyFloat(npmPctVal)}% / QoI is weak.`
      );
    }

    let p3Status;
    if (roePct <= 0) {
      p3Status = "CRITICAL";
    } else if (emVal > 2.5 || roePct < 15.0) {
      p3Status = "CAUTION";
    } else {
      p3Status = "SAFE";
    }

    p3 = {
      status: p3Status,
      roePct,
      threeFactor: {
        netMarginPct: npmPctVal,
        assetTurnover: atVal,
        equityMultiplier: emVal,
      },
      equityMultiplierAlert: emVal > 2.5,
      leverageInflatedRoe,
      negativeEquity: false,
    };

    const ebit = cur.ebit;
    const ebt = cur.ebt;
    if (ebit !== null && ebt !== null) {
      if (ebit > 0 && ebt > 0) {
        p3.fiveFactor = {
          taxBurden: roundHalfUp(ni / ebt, 2),
          interestBurden: roundHalfUp(ebt / ebit, 2),
          ebitMarginPct: roundHalfUp((ebit / rev) * 100.0, 2),
          assetTurnover: atVal,
          equityMultiplier: emVal,
        };
      } else {
        p3.fiveFactor = "N/A (Negative or zero EBIT/EBT)";
      }
    } else {
      p3.fiveFactor = "MISSING (provide ebit and ebt/interestExpense)";
    }
  } else {
    const missingP3 = [];
    if (ni === null) missingP3.push("netIncome");
    if (totalAssets === null) missingP3.push("totalAssets");
    if (totalEquity === null) missingP3.push("totalEquity");
    p3 = {
      status: "MISSING",
      missingInputs: missingP3,
      negativeEquity: false,
      leverageInflatedRoe: false,
    };
  }
  pillarStatuses.pillar3_dupontRoe = p3.status;

  // -------------------------------------------------------------------------
  // PILLAR 4: Working Capital, CCC & Nominal Cash Leakage
  // -------------------------------------------------------------------------
  const ar = num(curRaw, "accountsReceivable");
  const inv = num(curRaw, "inventory");
  const ap = num(curRaw, "accountsPayable");
  const cash = num(curRaw, "cash");
  const cl = num(curRaw, "currentLiabilities");

  const dso = ar !== null && rev > 0 ? roundHalfUp((ar / rev) * periodDays, 1) : null;
  const dio = inv !== null && cur.cogs !== null && cur.cogs > 0 ? roundHalfUp((inv / cur.cogs) * periodDays, 1) : null;
  const dpo = ap !== null && cur.cogs !== null && cur.cogs > 0 ? roundHalfUp((ap / cur.cogs) * periodDays, 1) : null;
  const ccc = dso !== null && dio !== null && dpo !== null ? roundHalfUp(dso + dio - dpo, 1) : null;
  const quickRatio =
    cash !== null && ar !== null && cl !== null && cl > 0 ? roundHalfUp((cash + ar) / cl, 2) : null;

  let p4;
  if (dso === null && quickRatio === null) {
    p4 = {
      status: "MISSING",
      missingInputs: ["accountsReceivable", "inventory", "accountsPayable", "currentLiabilities"],
    };
  } else {
    let p4Status = "SAFE";
    if ((dso !== null && dso > 90.0) || (quickRatio !== null && quickRatio < 1.0)) {
      p4Status = "CRITICAL";
    } else if ((dso !== null && dso > 70.0) || (quickRatio !== null && quickRatio < 1.5)) {
      p4Status = "CAUTION";
    }

    if (dso !== null && dso > 70.0) {
      redFlags.push(`Slow receivables collection: DSO is ${pyFloat(dso)} days (> 70 days threshold).`);
    }
    if (quickRatio !== null && quickRatio < 1.0) {
      redFlags.push(`Short-term liquidity strain: Quick Ratio is ${pyFloat(quickRatio)}x (< 1.0x).`);
    }

    p4 = {
      status: p4Status,
      completeness: ccc !== null ? "OK" : "PARTIAL",
      dsoDays: dso !== null ? dso : "MISSING",
      dsoAlert: dso !== null ? dso > 70.0 : false,
      dioDays: dio !== null ? dio : "MISSING",
      dpoDays: dpo !== null ? dpo : "MISSING",
      cccDays: ccc !== null ? ccc : "MISSING",
      quickRatio: quickRatio !== null ? quickRatio : "MISSING",
    };

    if (priRaw && pri && pri.revenue !== null && pri.revenue > 0) {
      const leakage = {};
      const priAr = num(priRaw, "accountsReceivable");
      if (dso !== null && priAr !== null) {
        const priDso = (priAr / pri.revenue) * periodDays;
        const dsoDelta = roundHalfUp(dso - priDso, 1);
        const cashLockedDso = roundHalfUp(dsoDelta * (rev / periodDays), 2);
        leakage.dsoDeltaDays = dsoDelta;
        leakage.cashLockedByDso = cashLockedDso;
        if (dsoDelta >= 10.0) {
          redFlags.push(
            `Receivables bloat: DSO rose +${pyFloat(dsoDelta)} days, locking ${currency} ${formatComma0(cashLockedDso)} in cash.`
          );
        }
      }
      const priInv = num(priRaw, "inventory");
      if (dio !== null && priInv !== null && pri.cogs !== null && pri.cogs > 0 && cur.cogs !== null) {
        const priDio = (priInv / pri.cogs) * periodDays;
        const dioDelta = roundHalfUp(dio - priDio, 1);
        const cashLockedDio = roundHalfUp(dioDelta * (cur.cogs / periodDays), 2);
        leakage.dioDeltaDays = dioDelta;
        leakage.cashLockedByDio = cashLockedDio;
      }
      const priAp = num(priRaw, "accountsPayable");
      if (dpo !== null && priAp !== null && pri.cogs !== null && pri.cogs > 0 && cur.cogs !== null) {
        const priDpo = (priAp / pri.cogs) * periodDays;
        const dpoDelta = roundHalfUp(dpo - priDpo, 1);
        const cashReleasedDpo = roundHalfUp(dpoDelta * (cur.cogs / periodDays), 2);
        leakage.dpoDeltaDays = dpoDelta;
        leakage.cashReleasedByDpo = cashReleasedDpo;
      }
      p4.cashLeakage = Object.keys(leakage).length > 0 ? leakage : "MISSING (prior working capital items omitted)";
    } else {
      p4.cashLeakage = "MISSING (provide prior period for cash leakage delta)";
    }
  }
  pillarStatuses.pillar4_workingCapital = p4.status;

  // -------------------------------------------------------------------------
  // PILLAR 5: Solvency (DER, ICR) & Private Altman Z'-Score
  // -------------------------------------------------------------------------
  const ibDebt = num(curRaw, "interestBearingDebt");
  const ebit = cur.ebit;
  const intExp = cur.interestExpense;

  let derVal = null;
  let derTier = "MISSING";
  if (ibDebt !== null && totalEquity !== null) {
    if (totalEquity <= 0) {
      derTier = "CRITICAL (Negative/Zero Equity)";
    } else {
      derVal = roundHalfUp(ibDebt / totalEquity, 2);
      derTier =
        derVal <= 1.0 ? "SAFE (<= 1.0x)" : derVal <= 1.5 ? "CAUTION (1.01x - 1.5x)" : "CRITICAL (> 1.5x)";
    }
  }

  let icrVal = "MISSING";
  let icrTier = "MISSING";
  if (ebit !== null && intExp !== null) {
    if (intExp === 0) {
      if (ebit > 0) {
        icrVal = "Debt-Free (Zero Interest)";
        icrTier = "SAFE (Zero Interest Expense)";
      } else {
        icrVal = "N/A (Operating Loss)";
        icrTier = "CRITICAL (Operating Loss)";
      }
    } else if (intExp > 0) {
      const icrNum = roundHalfUp(ebit / intExp, 2);
      icrVal = icrNum;
      icrTier =
        icrNum >= 3.0 ? "SAFE (>= 3.0x)" : icrNum >= 2.0 ? "CAUTION (2.0x - 2.99x)" : "CRITICAL (< 2.0x)";
    }
  }

  const ca = num(curRaw, "currentAssets");
  const re = num(curRaw, "retainedEarnings");
  const tl = num(curRaw, "totalLiabilities");
  let zDistress = false;
  let altmanBlock =
    "MISSING (requires currentAssets, currentLiabilities, retainedEarnings, ebit, totalEquity, totalLiabilities, totalAssets)";

  if (
    ca !== null &&
    cl !== null &&
    re !== null &&
    ebit !== null &&
    totalEquity !== null &&
    tl !== null &&
    tl > 0 &&
    totalAssets !== null &&
    totalAssets > 0
  ) {
    const x1 = (ca - cl) / totalAssets;
    const x2 = re / totalAssets;
    const x3 = ebit / totalAssets;
    const x4 = totalEquity / tl;
    const x5 = rev / totalAssets;
    const zPrime = roundHalfUp(0.717 * x1 + 0.847 * x2 + 3.107 * x3 + 0.42 * x4 + 0.998 * x5, 2);
    let zZone;
    if (zPrime > 2.9) {
      zZone = "SAFE (> 2.90)";
    } else if (zPrime >= 1.23) {
      zZone = "GREY ZONE (1.23 - 2.90)";
    } else {
      zZone = "DISTRESS (< 1.23)";
      zDistress = true;
      redFlags.push(`Private Altman Z'-Score is ${pyFloat(zPrime)} (< 1.23 Distress Zone).`);
    }
    altmanBlock = { zPrimeScore: zPrime, zone: zZone };
  }

  let p5;
  if (derTier === "MISSING" && icrTier === "MISSING" && typeof altmanBlock === "string") {
    p5 = {
      status: "MISSING",
      missingInputs: ["interestBearingDebt", "totalEquity", "ebit", "interestExpense"],
    };
  } else {
    let p5Status;
    if (derTier.includes("CRITICAL") || icrTier.includes("CRITICAL") || zDistress) {
      p5Status = "CRITICAL";
      if (derTier.includes("CRITICAL")) {
        redFlags.push(`High leverage risk: Interest-Bearing DER is ${derVal !== null ? pyFloat(derVal) : "N/A"} (${derTier}).`);
      }
      if (icrTier.includes("CRITICAL")) {
        redFlags.push(`Thin interest coverage: ICR is ${typeof icrVal === 'number' ? pyFloat(icrVal) : icrVal} (${icrTier}).`);
      }
    } else if (
      derTier.includes("CAUTION") ||
      icrTier.includes("CAUTION") ||
      (typeof altmanBlock === "object" && altmanBlock.zone.includes("GREY"))
    ) {
      p5Status = "CAUTION";
    } else {
      p5Status = "SAFE";
    }

    p5 = {
      status: p5Status,
      derRatio: derVal !== null ? derVal : "MISSING",
      derTier,
      icrRatio: icrVal,
      icrTier,
      altmanZPrime: altmanBlock,
    };
  }
  pillarStatuses.pillar5_solvency = p5.status;

  // -------------------------------------------------------------------------
  // LOCKED HEALTH GRADE (A to F)
  // -------------------------------------------------------------------------
  const statuses = Object.values(pillarStatuses);
  const critCount = statuses.filter((s) => s === "CRITICAL").length;
  const cautCount = statuses.filter((s) => s === "CAUTION").length;
  const bothLoss = ni !== null && ni <= 0 && ocf !== null && ocf <= 0;

  let grade;
  let gradeLabel;
  if (critCount >= 3 || negativeEquity || bothLoss) {
    grade = "F";
    gradeLabel = "Critical Distress / Insolvency Risk";
  } else if (critCount === 2 || fakeCashTrap || zDistress) {
    grade = "D";
    gradeLabel = "High Risk / Restructure Required";
  } else if (critCount === 1 || cautCount >= 3) {
    grade = "C";
    gradeLabel = "Fragile / Margin or Working-Capital Strain";
  } else if (cautCount >= 1) {
    grade = "B";
    gradeLabel = "Healthy with Watch-Items";
  } else {
    grade = "A";
    gradeLabel = "Strong & Expansion-Ready";
  }

  // -------------------------------------------------------------------------
  // 4-NUMBER BASELINE HANDOFF TO FINANCIAL DECISION CANVAS
  // -------------------------------------------------------------------------
  const restrictedCash = num(curRaw, "restrictedCash");
  let safeCash;
  let safeCashNote;
  if (cash !== null) {
    if (restrictedCash !== null) {
      safeCash = roundHalfUp(cash - restrictedCash, 2);
      safeCashNote = "Verified unrestricted cash after deducting restricted cash.";
    } else {
      safeCash = roundHalfUp(cash, 2);
      safeCashNote =
        "WARNING: restrictedCash not provided; deduct Output VAT, tax reserves, and customer deposits before Gate 1.";
    }
  } else {
    safeCash = "MISSING";
    safeCashNote = "Provide cash balance to compute Gate 1 runway.";
  }

  const monthsInPeriod = periodDays / (365.0 / 12.0);
  const handoff = {
    unrestrictedSafeCash: safeCash,
    safeCashNote,
    grossMarginPct: p1.gpmPct !== undefined ? p1.gpmPct : "MISSING",
    dsoDays: p4.dsoDays !== undefined ? p4.dsoDays : "MISSING",
    debtHeadroom: {
      derRatio: derVal !== null ? derVal : "MISSING",
      icrRatio: icrVal,
      status: p5.status,
    },
    fdcQuickEngineSeed: {
      cashBalance: safeCash,
      monthlyRevenue: rev > 0 ? roundHalfUp(rev / monthsInPeriod, 2) : 0,
      grossMarginPct: p1.gpmPct !== undefined ? p1.gpmPct : "MISSING",
      monthlyFixedCost: cur.opex !== null ? roundHalfUp(cur.opex / monthsInPeriod, 2) : "MISSING",
      monthlyFixedCostEstimate: cur.opex !== null ? roundHalfUp(cur.opex / monthsInPeriod, 2) : "MISSING",
      cashFromReceivablesOnly: fakeCashTrap,
    },
  };

  return {
    currency,
    periodDays,
    healthGrade: {
      grade,
      label: gradeLabel,
      criticalPillars: critCount,
      cautionPillars: cautCount,
    },
    pillars: {
      pillar1_commonSize: p1,
      pillar2_profitToCash: p2,
      pillar3_dupontRoe: p3,
      pillar4_workingCapital: p4,
      pillar5_solvency: p5,
    },
    redFlags,
    fdcBaselineHandoff: handoff,
    attribution: "Financial Review Canvas by Binova Institute (https://binovainstitute.com/financial-review-canvas/)",
  };
}

export function formatMarkdownReport(res) {
  const hg = res.healthGrade;
  const p = res.pillars;
  const ho = res.fdcBaselineHandoff;
  const cur = res.currency;

  const dsoRaw = p.pillar4_workingCapital.dsoDays ?? "MISSING";
  const cccRaw = p.pillar4_workingCapital.cccDays ?? "MISSING";
  const dsoStr = typeof dsoRaw === "number" ? `${dsoRaw}d` : dsoRaw;
  const cccStr = typeof cccRaw === "number" ? `${cccRaw}d` : cccRaw;

  const lines = [
    `## Financial Review Health Grade: ${hg.grade} (${hg.label})`,
    `Critical Pillars: ${hg.criticalPillars} | Caution Pillars: ${hg.cautionPillars} | Currency: ${cur}`,
    "",
    "### 5-Pillar Diagnostic Scorecard",
    "| Pillar | Status | Key Metrics |",
    "| :--- | :--- | :--- |",
    `| 1. Common-Size P&L | ${p.pillar1_commonSize.status} | GPM=${p.pillar1_commonSize.gpmPct}%, OPM=${p.pillar1_commonSize.opmPct}%, NPM=${p.pillar1_commonSize.npmPct}% |`,
    `| 2. Profit-to-Cash Bridge | ${p.pillar2_profitToCash.status} | QoI=${p.pillar2_profitToCash.qoi ?? "MISSING"}, FakeCashTrap=${p.pillar2_profitToCash.fakeCashTrap ?? "MISSING"} |`,
    `| 3. DuPont ROE | ${p.pillar3_dupontRoe.status} | ROE=${p.pillar3_dupontRoe.roePct ?? "MISSING"}%, LeverageInflated=${p.pillar3_dupontRoe.leverageInflatedRoe ?? false} |`,
    `| 4. Working Capital & CCC | ${p.pillar4_workingCapital.status} | DSO=${dsoStr}, CCC=${cccStr}, QuickRatio=${p.pillar4_workingCapital.quickRatio ?? "MISSING"} |`,
    `| 5. Solvency & Credit | ${p.pillar5_solvency.status} | DER=${p.pillar5_solvency.derRatio ?? "MISSING"}, ICR=${p.pillar5_solvency.icrRatio ?? "MISSING"} |`,
    "",
    "### Red Flags Triggered",
  ];

  if (res.redFlags && res.redFlags.length > 0) {
    for (const rf of res.redFlags) {
      lines.push(`- ${rf}`);
    }
  } else {
    lines.push("- None triggered.");
  }

  lines.push(
    "",
    "### 4-Number Baseline Handoff to Financial Decision Canvas",
    `- **Unrestricted Safe Cash:** ${ho.unrestrictedSafeCash} (${ho.safeCashNote})`,
    `- **Gross Profit Margin (GPM %):** ${ho.grossMarginPct}`,
    `- **Days Sales Outstanding (DSO):** ${ho.dsoDays}`,
    `- **Debt Headroom:** DER=${ho.debtHeadroom.derRatio}, ICR=${ho.debtHeadroom.icrRatio} (${ho.debtHeadroom.status})`,
    "",
    `*${res.attribution}*`
  );

  return lines.join("\n");
}
