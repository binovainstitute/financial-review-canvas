#!/usr/bin/env python3
"""
Binova Financial Review Expert - Deterministic Diagnostic Engine (v1.0.0)
Copyright 2026 Binova Institute (PT Inovasi Berdampak Besar)
Licensed under the Apache License, Version 2.0 (see LICENSE-CODE-APACHE-2.0.txt & NOTICE)
https://binovainstitute.com/financial-review-canvas/

Zero-dependency Python 3 standard library engine for the 5-Pillar Financial Review Canvas:
1. Common-Size P&L & Operating Leverage (single or multi-period)
2. Profit-to-Cash Bridge & Fake Cash Trap Screen
3. 3-Factor & 5-Factor DuPont ROE + Leverage-Inflated ROE Detection
4. Working Capital, CCC & Nominal Cash Leakage Calculator
5. Solvency (DER, ICR) & Private-Firm Altman Z'-Score
Plus locked Health Grade (A to F) and 4-Number Baseline Handoff to Financial Decision Canvas.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional


def _r(value: float, digits: int = 2) -> float:
    """Deterministic half-up rounding."""
    quant = Decimal("1" if digits == 0 else "0." + "0" * digits)
    return float(Decimal(str(value)).quantize(quant, rounding=ROUND_HALF_UP))


def _num(d: Optional[Dict[str, Any]], key: str) -> Optional[float]:
    if not d or d.get(key) is None:
        return None
    return float(d[key])


def _derive_income_fields(p: Dict[str, Any]) -> Dict[str, Optional[float]]:
    rev = _num(p, "revenue")
    cogs = _num(p, "cogs")
    gp = _num(p, "grossProfit")
    if gp is None and rev is not None and cogs is not None:
        gp = rev - cogs
    if cogs is None and rev is not None and gp is not None:
        cogs = rev - gp
    opex = _num(p, "opex")
    ebit = _num(p, "ebit")
    if ebit is None and gp is not None and opex is not None:
        ebit = gp - opex
    interest = _num(p, "interestExpense")
    ebt = _num(p, "ebt")
    if ebt is None and ebit is not None and interest is not None:
        ebt = ebit - interest
    ni = _num(p, "netIncome")
    return {
        "revenue": rev,
        "cogs": cogs,
        "grossProfit": gp,
        "opex": opex,
        "ebit": ebit,
        "interestExpense": interest,
        "ebt": ebt,
        "netIncome": ni,
    }


def evaluate_financial_review(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run all 5 Pillars of the Financial Review Canvas deterministically."""
    if "current" not in payload or not isinstance(payload["current"], dict):
        raise ValueError("Payload must include a 'current' period object.")

    currency = str(payload.get("currency", "IDR"))
    period_days = float(payload.get("periodDays", 365) or 365)
    if period_days <= 0:
        raise ValueError("periodDays must be greater than 0.")

    cur_raw = payload["current"]
    pri_raw = payload.get("prior") if isinstance(payload.get("prior"), dict) else None

    cur = _derive_income_fields(cur_raw)
    pri = _derive_income_fields(pri_raw) if pri_raw else None

    if cur["revenue"] is None:
        raise ValueError("Missing required input: current.revenue")

    rev = cur["revenue"]
    red_flags: List[str] = []
    pillar_statuses: Dict[str, str] = {}

    # -------------------------------------------------------------------------
    # PILLAR 1: Common-Size P&L & Operating Leverage
    # -------------------------------------------------------------------------
    if rev <= 0:
        p1: Dict[str, Any] = {
            "status": "CRITICAL",
            "reason": "Zero or negative revenue; margins cannot be safely sustained.",
            "revenue": _r(rev, 2),
            "gpmPct": "CRITICAL (Zero/Negative Revenue)",
            "opmPct": "CRITICAL (Zero/Negative Revenue)",
            "npmPct": "CRITICAL (Zero/Negative Revenue)",
        }
        red_flags.append("Zero or negative revenue reported in current period.")
    else:
        gpm_pct = _r((cur["grossProfit"] / rev) * 100.0, 2) if cur["grossProfit"] is not None else None
        cogs_pct = _r((cur["cogs"] / rev) * 100.0, 2) if cur["cogs"] is not None else None
        opex_pct = _r((cur["opex"] / rev) * 100.0, 2) if cur["opex"] is not None else None
        opm_pct = _r((cur["ebit"] / rev) * 100.0, 2) if cur["ebit"] is not None else None
        npm_pct = _r((cur["netIncome"] / rev) * 100.0, 2) if cur["netIncome"] is not None else None

        p1 = {
            "revenue": _r(rev, 2),
            "cogsPct": cogs_pct if cogs_pct is not None else "MISSING",
            "gpmPct": gpm_pct if gpm_pct is not None else "MISSING",
            "opexPct": opex_pct if opex_pct is not None else "MISSING",
            "opmPct": opm_pct if opm_pct is not None else "MISSING",
            "npmPct": npm_pct if npm_pct is not None else "MISSING",
        }

        # Multi-period growth & operating leverage
        rev_growth_pct: Optional[float] = None
        opex_growth_pct: Optional[float] = None
        gpm_delta_pp: Optional[float] = None
        if pri and pri["revenue"] is not None and pri["revenue"] > 0:
            rev_growth_pct = _r(((rev - pri["revenue"]) / pri["revenue"]) * 100.0, 2)
            p1["revenueGrowthPct"] = rev_growth_pct
            if cur["opex"] is not None and pri["opex"] is not None and pri["opex"] > 0:
                opex_growth_pct = _r(((cur["opex"] - pri["opex"]) / pri["opex"]) * 100.0, 2)
                p1["opexGrowthPct"] = opex_growth_pct
            if gpm_pct is not None and pri["grossProfit"] is not None:
                pri_gpm = (pri["grossProfit"] / pri["revenue"]) * 100.0
                gpm_delta_pp = _r(gpm_pct - pri_gpm, 2)
                p1["gpmDeltaPp"] = gpm_delta_pp
        else:
            p1["periodComparison"] = "MISSING (provide prior period for YoY/QoQ growth)"

        # Independent multi-period red-flag checks (fire even if OPM/NPM is already negative)
        neg_op_lev = rev_growth_pct is not None and opex_growth_pct is not None and opex_growth_pct > rev_growth_pct
        margin_erosion = gpm_delta_pp is not None and gpm_delta_pp <= -2.0
        if neg_op_lev:
            red_flags.append(
                f"Negative operating leverage: OPEX grew {opex_growth_pct}% vs Revenue growth {rev_growth_pct}%."
            )
        if margin_erosion:
            red_flags.append(f"Silent margin erosion: GPM dropped {gpm_delta_pp} percentage points.")

        # Status classification
        if (opm_pct is not None and opm_pct <= 0) or (npm_pct is not None and npm_pct <= 0):
            p1["status"] = "CRITICAL"
            red_flags.append("Core operations or bottom-line profitability is negative (OPM/NPM <= 0%).")
        elif neg_op_lev or margin_erosion:
            p1["status"] = "CAUTION"
        elif gpm_pct is None and opm_pct is None and npm_pct is None:
            p1["status"] = "MISSING"
        else:
            p1["status"] = "SAFE"

    pillar_statuses["pillar1_commonSize"] = p1["status"]

    # -------------------------------------------------------------------------
    # PILLAR 2: Profit-to-Cash Bridge & Fake Cash Trap Screen
    # -------------------------------------------------------------------------
    ni = cur["netIncome"]
    ocf = _num(cur_raw, "ocf")
    capex = _num(cur_raw, "capex")
    fake_cash_trap = False
    qoi_val: Optional[float] = None

    if ni is not None and ocf is not None:
        cash_gap = _r(ocf - ni, 2)
        fcf = _r(ocf - capex, 2) if capex is not None else "MISSING"
        if ni <= 0 and ocf > 0:
            fake_cash_trap = True
            p2_status = "CRITICAL"
            p2_note = "Fake Cash Trap signal: positive OCF during a Net Loss (NAYZ pattern)."
            red_flags.append(p2_note)
        elif ni <= 0 and ocf <= 0:
            p2_status = "CRITICAL"
            p2_note = "Simultaneous Net Loss and negative Operating Cash Flow."
            red_flags.append(p2_note)
        else:
            qoi_val = _r(ocf / ni, 2)
            if qoi_val >= 1.0:
                p2_status = "SAFE"
                p2_note = "Healthy profit-to-cash conversion (QoI >= 1.0x)."
            elif qoi_val >= 0.8:
                p2_status = "CAUTION"
                p2_note = "Mild profit-to-cash lag (QoI 0.80x to 0.99x)."
            else:
                p2_status = "CRITICAL"
                p2_note = f"Paper profit warning: QoI is {qoi_val}x (< 0.80x); cash is stuck in working capital."
                red_flags.append(p2_note)

        p2: Dict[str, Any] = {
            "status": p2_status,
            "netIncome": _r(ni, 2),
            "ocf": _r(ocf, 2),
            "cashGap": cash_gap,
            "qoi": qoi_val if qoi_val is not None else "N/A (Net Loss)",
            "fcf": fcf,
            "fakeCashTrap": fake_cash_trap,
            "note": p2_note,
        }
    else:
        p2 = {
            "status": "MISSING",
            "missingInputs": [k for k in ("netIncome", "ocf") if (ni is None if k == "netIncome" else ocf is None)],
        }

    pillar_statuses["pillar2_profitToCash"] = p2["status"]

    # -------------------------------------------------------------------------
    # PILLAR 3: 3-Factor & 5-Factor DuPont ROE
    # -------------------------------------------------------------------------
    total_assets = _num(cur_raw, "totalAssets")
    total_equity = _num(cur_raw, "totalEquity")
    negative_equity = total_equity is not None and total_equity <= 0
    leverage_inflated_roe = False

    if negative_equity:
        p3: Dict[str, Any] = {
            "status": "CRITICAL",
            "totalEquity": _r(total_equity, 2),
            "negativeEquity": True,
            "leverageInflatedRoe": False,
            "note": "Negative or zero total equity indicates balance-sheet insolvency; ROE ratio is not meaningful.",
        }
        red_flags.append("Negative or zero book equity (insolvency warning).")
    elif ni is not None and rev > 0 and total_assets is not None and total_assets > 0 and total_equity is not None:
        npm_ratio = ni / rev
        asset_turnover = rev / total_assets
        eq_multiplier = total_assets / total_equity
        roe_pct = _r((ni / total_equity) * 100.0, 2)
        npm_pct_val = _r(npm_ratio * 100.0, 2)
        em_val = _r(eq_multiplier, 2)
        at_val = _r(asset_turnover, 2)

        qoi_weak = (qoi_val is not None and qoi_val < 0.8) or fake_cash_trap
        leverage_inflated_roe = (em_val > 2.5) and (roe_pct > 0) and (npm_pct_val < 10.0 or qoi_weak)
        if leverage_inflated_roe:
            red_flags.append(
                f"Leverage-Inflated ROE: Equity Multiplier is {em_val}x (> 2.5x) while NPM is {npm_pct_val}% / QoI is weak."
            )

        if roe_pct <= 0:
            p3_status = "CRITICAL"
        elif em_val > 2.5 or roe_pct < 15.0:
            p3_status = "CAUTION"
        else:
            p3_status = "SAFE"

        p3 = {
            "status": p3_status,
            "roePct": roe_pct,
            "threeFactor": {
                "netMarginPct": npm_pct_val,
                "assetTurnover": at_val,
                "equityMultiplier": em_val,
            },
            "equityMultiplierAlert": em_val > 2.5,
            "leverageInflatedRoe": leverage_inflated_roe,
            "negativeEquity": False,
        }

        # Optional 5-Factor DuPont
        ebit = cur["ebit"]
        ebt = cur["ebt"]
        if ebit is not None and ebt is not None:
            if ebit > 0 and ebt > 0:
                p3["fiveFactor"] = {
                    "taxBurden": _r(ni / ebt, 2),
                    "interestBurden": _r(ebt / ebit, 2),
                    "ebitMarginPct": _r((ebit / rev) * 100.0, 2),
                    "assetTurnover": at_val,
                    "equityMultiplier": em_val,
                }
            else:
                p3["fiveFactor"] = "N/A (Negative or zero EBIT/EBT)"
        else:
            p3["fiveFactor"] = "MISSING (provide ebit and ebt/interestExpense)"
    else:
        missing_p3 = []
        if ni is None:
            missing_p3.append("netIncome")
        if total_assets is None:
            missing_p3.append("totalAssets")
        if total_equity is None:
            missing_p3.append("totalEquity")
        p3 = {
            "status": "MISSING",
            "missingInputs": missing_p3,
            "negativeEquity": False,
            "leverageInflatedRoe": False,
        }

    pillar_statuses["pillar3_dupontRoe"] = p3["status"]

    # -------------------------------------------------------------------------
    # PILLAR 4: Working Capital, CCC & Nominal Cash Leakage
    # -------------------------------------------------------------------------
    ar = _num(cur_raw, "accountsReceivable")
    inv = _num(cur_raw, "inventory")
    ap = _num(cur_raw, "accountsPayable")
    cash = _num(cur_raw, "cash")
    cl = _num(cur_raw, "currentLiabilities")

    dso = _r((ar / rev) * period_days, 1) if (ar is not None and rev > 0) else None
    dio = _r((inv / cur["cogs"]) * period_days, 1) if (inv is not None and cur["cogs"] is not None and cur["cogs"] > 0) else None
    dpo = _r((ap / cur["cogs"]) * period_days, 1) if (ap is not None and cur["cogs"] is not None and cur["cogs"] > 0) else None
    ccc = _r(dso + dio - dpo, 1) if (dso is not None and dio is not None and dpo is not None) else None
    quick_ratio = _r(((cash or 0.0) + (ar or 0.0)) / cl, 2) if (cash is not None and ar is not None and cl is not None and cl > 0) else None

    if dso is None and quick_ratio is None:
        p4: Dict[str, Any] = {
            "status": "MISSING",
            "missingInputs": ["accountsReceivable", "inventory", "accountsPayable", "currentLiabilities"],
        }
    else:
        p4_status = "SAFE"
        if (dso is not None and dso > 90.0) or (quick_ratio is not None and quick_ratio < 1.0):
            p4_status = "CRITICAL"
        elif (dso is not None and dso > 70.0) or (quick_ratio is not None and quick_ratio < 1.5):
            p4_status = "CAUTION"

        if dso is not None and dso > 70.0:
            red_flags.append(f"Slow receivables collection: DSO is {dso} days (> 70 days threshold).")
        if quick_ratio is not None and quick_ratio < 1.0:
            red_flags.append(f"Short-term liquidity strain: Quick Ratio is {quick_ratio}x (< 1.0x).")

        p4 = {
            "status": p4_status,
            "completeness": "OK" if ccc is not None else "PARTIAL",
            "dsoDays": dso if dso is not None else "MISSING",
            "dsoAlert": (dso > 70.0) if dso is not None else False,
            "dioDays": dio if dio is not None else "MISSING",
            "dpoDays": dpo if dpo is not None else "MISSING",
            "cccDays": ccc if ccc is not None else "MISSING",
            "quickRatio": quick_ratio if quick_ratio is not None else "MISSING",
        }

        # Nominal Cash Leakage vs Prior Period
        if pri_raw and pri and pri["revenue"] is not None and pri["revenue"] > 0:
            leakage: Dict[str, Any] = {}
            pri_ar = _num(pri_raw, "accountsReceivable")
            if dso is not None and pri_ar is not None:
                pri_dso = (pri_ar / pri["revenue"]) * period_days
                dso_delta = _r(dso - pri_dso, 1)
                cash_locked_dso = _r(dso_delta * (rev / period_days), 2)
                leakage["dsoDeltaDays"] = dso_delta
                leakage["cashLockedByDso"] = cash_locked_dso
                if dso_delta >= 10.0:
                    red_flags.append(
                        f"Receivables bloat: DSO rose +{dso_delta} days, locking {currency} {cash_locked_dso:,.0f} in cash."
                    )
            pri_inv = _num(pri_raw, "inventory")
            if dio is not None and pri_inv is not None and pri["cogs"] is not None and pri["cogs"] > 0 and cur["cogs"] is not None:
                pri_dio = (pri_inv / pri["cogs"]) * period_days
                dio_delta = _r(dio - pri_dio, 1)
                cash_locked_dio = _r(dio_delta * (cur["cogs"] / period_days), 2)
                leakage["dioDeltaDays"] = dio_delta
                leakage["cashLockedByDio"] = cash_locked_dio
            pri_ap = _num(pri_raw, "accountsPayable")
            if dpo is not None and pri_ap is not None and pri["cogs"] is not None and pri["cogs"] > 0 and cur["cogs"] is not None:
                pri_dpo = (pri_ap / pri["cogs"]) * period_days
                dpo_delta = _r(dpo - pri_dpo, 1)
                cash_released_dpo = _r(dpo_delta * (cur["cogs"] / period_days), 2)
                leakage["dpoDeltaDays"] = dpo_delta
                leakage["cashReleasedByDpo"] = cash_released_dpo
            p4["cashLeakage"] = leakage if leakage else "MISSING (prior working capital items omitted)"
        else:
            p4["cashLeakage"] = "MISSING (provide prior period for cash leakage delta)"

    pillar_statuses["pillar4_workingCapital"] = p4["status"]

    # -------------------------------------------------------------------------
    # PILLAR 5: Solvency (DER, ICR) & Private Altman Z'-Score
    # -------------------------------------------------------------------------
    ib_debt = _num(cur_raw, "interestBearingDebt")
    ebit = cur["ebit"]
    int_exp = cur["interestExpense"]

    der_val: Optional[float] = None
    der_tier = "MISSING"
    if ib_debt is not None and total_equity is not None:
        if total_equity <= 0:
            der_tier = "CRITICAL (Negative/Zero Equity)"
        else:
            der_val = _r(ib_debt / total_equity, 2)
            der_tier = "SAFE (<= 1.0x)" if der_val <= 1.0 else ("CAUTION (1.01x - 1.5x)" if der_val <= 1.5 else "CRITICAL (> 1.5x)")

    icr_val: Any = "MISSING"
    icr_tier = "MISSING"
    if ebit is not None and int_exp is not None:
        if int_exp == 0:
            if ebit > 0:
                icr_val = "Debt-Free (Zero Interest)"
                icr_tier = "SAFE (Zero Interest Expense)"
            else:
                icr_val = "N/A (Operating Loss)"
                icr_tier = "CRITICAL (Operating Loss)"
        elif int_exp > 0:
            icr_num = _r(ebit / int_exp, 2)
            icr_val = icr_num
            icr_tier = "SAFE (>= 3.0x)" if icr_num >= 3.0 else ("CAUTION (2.0x - 2.99x)" if icr_num >= 2.0 else "CRITICAL (< 2.0x)")

    # Private Altman Z'-Score
    ca = _num(cur_raw, "currentAssets")
    re = _num(cur_raw, "retainedEarnings")
    tl = _num(cur_raw, "totalLiabilities")
    z_distress = False
    altman_block: Any = "MISSING (requires currentAssets, currentLiabilities, retainedEarnings, ebit, totalEquity, totalLiabilities, totalAssets)"
    if (
        ca is not None
        and cl is not None
        and re is not None
        and ebit is not None
        and total_equity is not None
        and tl is not None
        and tl > 0
        and total_assets is not None
        and total_assets > 0
    ):
        x1 = (ca - cl) / total_assets
        x2 = re / total_assets
        x3 = ebit / total_assets
        x4 = total_equity / tl
        x5 = rev / total_assets
        z_prime = _r(0.717 * x1 + 0.847 * x2 + 3.107 * x3 + 0.420 * x4 + 0.998 * x5, 2)
        if z_prime > 2.90:
            z_zone = "SAFE (> 2.90)"
        elif z_prime >= 1.23:
            z_zone = "GREY ZONE (1.23 - 2.90)"
        else:
            z_zone = "DISTRESS (< 1.23)"
            z_distress = True
            red_flags.append(f"Private Altman Z'-Score is {z_prime} (< 1.23 Distress Zone).")
        altman_block = {"zPrimeScore": z_prime, "zone": z_zone}

    if der_tier == "MISSING" and icr_tier == "MISSING" and isinstance(altman_block, str):
        p5: Dict[str, Any] = {
            "status": "MISSING",
            "missingInputs": ["interestBearingDebt", "totalEquity", "ebit", "interestExpense"],
        }
    else:
        if "CRITICAL" in der_tier or "CRITICAL" in icr_tier or z_distress:
            p5_status = "CRITICAL"
            if "CRITICAL" in der_tier:
                red_flags.append(f"High leverage risk: Interest-Bearing DER is {der_val if der_val is not None else 'N/A'} ({der_tier}).")
            if "CRITICAL" in icr_tier:
                red_flags.append(f"Thin interest coverage: ICR is {icr_val} ({icr_tier}).")
        elif "CAUTION" in der_tier or "CAUTION" in icr_tier or (isinstance(altman_block, dict) and "GREY" in altman_block["zone"]):
            p5_status = "CAUTION"
        else:
            p5_status = "SAFE"

        p5 = {
            "status": p5_status,
            "derRatio": der_val if der_val is not None else "MISSING",
            "derTier": der_tier,
            "icrRatio": icr_val,
            "icrTier": icr_tier,
            "altmanZPrime": altman_block,
        }

    pillar_statuses["pillar5_solvency"] = p5["status"]

    # -------------------------------------------------------------------------
    # LOCKED HEALTH GRADE (A to F)
    # -------------------------------------------------------------------------
    crit_count = sum(1 for s in pillar_statuses.values() if s == "CRITICAL")
    caut_count = sum(1 for s in pillar_statuses.values() if s == "CAUTION")
    both_loss = (ni is not None and ni <= 0) and (ocf is not None and ocf <= 0)

    if crit_count >= 3 or negative_equity or both_loss:
        grade = "F"
        grade_label = "Critical Distress / Insolvency Risk"
    elif crit_count == 2 or fake_cash_trap or z_distress:
        grade = "D"
        grade_label = "High Risk / Restructure Required"
    elif crit_count == 1 or caut_count >= 3:
        grade = "C"
        grade_label = "Fragile / Margin or Working-Capital Strain"
    elif caut_count >= 1:
        grade = "B"
        grade_label = "Healthy with Watch-Items"
    else:
        grade = "A"
        grade_label = "Strong & Expansion-Ready"

    # -------------------------------------------------------------------------
    # 4-NUMBER BASELINE HANDOFF TO FINANCIAL DECISION CANVAS
    # -------------------------------------------------------------------------
    restricted_cash = _num(cur_raw, "restrictedCash")
    if cash is not None:
        if restricted_cash is not None:
            safe_cash: Any = _r(cash - restricted_cash, 2)
            safe_cash_note = "Verified unrestricted cash after deducting restricted cash."
        else:
            safe_cash = _r(cash, 2)
            safe_cash_note = "WARNING: restrictedCash not provided; deduct Output VAT, tax reserves, and customer deposits before Gate 1."
    else:
        safe_cash = "MISSING"
        safe_cash_note = "Provide cash balance to compute Gate 1 runway."

    months_in_period = period_days / (365.0 / 12.0)
    handoff = {
        "unrestrictedSafeCash": safe_cash,
        "safeCashNote": safe_cash_note,
        "grossMarginPct": p1.get("gpmPct", "MISSING"),
        "dsoDays": p4.get("dsoDays", "MISSING"),
        "debtHeadroom": {
            "derRatio": der_val if der_val is not None else "MISSING",
            "icrRatio": icr_val,
            "status": p5["status"],
        },
        "fdcQuickEngineSeed": {
            "cashBalance": safe_cash,
            "monthlyRevenue": _r(rev / months_in_period, 2) if rev > 0 else 0,
            "grossMarginPct": p1.get("gpmPct", "MISSING"),
            "monthlyFixedCost": _r(cur["opex"] / months_in_period, 2) if cur["opex"] is not None else "MISSING",
            "monthlyFixedCostEstimate": _r(cur["opex"] / months_in_period, 2) if cur["opex"] is not None else "MISSING",
            "cashFromReceivablesOnly": fake_cash_trap,
        },
    }

    return {
        "currency": currency,
        "periodDays": period_days,
        "healthGrade": {
            "grade": grade,
            "label": grade_label,
            "criticalPillars": crit_count,
            "cautionPillars": caut_count,
        },
        "pillars": {
            "pillar1_commonSize": p1,
            "pillar2_profitToCash": p2,
            "pillar3_dupontRoe": p3,
            "pillar4_workingCapital": p4,
            "pillar5_solvency": p5,
        },
        "redFlags": red_flags,
        "fdcBaselineHandoff": handoff,
        "attribution": "Financial Review Canvas by Binova Institute (https://binovainstitute.com/financial-review-canvas/)",
    }


def format_markdown_report(res: Dict[str, Any]) -> str:
    hg = res["healthGrade"]
    p = res["pillars"]
    ho = res["fdcBaselineHandoff"]
    cur = res["currency"]

    lines: List[str] = [
        f"## Financial Review Health Grade: {hg['grade']} ({hg['label']})",
        f"Critical Pillars: {hg['criticalPillars']} | Caution Pillars: {hg['cautionPillars']} | Currency: {cur}",
        "",
        "### 5-Pillar Diagnostic Scorecard",
        "| Pillar | Status | Key Metrics |",
        "| :--- | :--- | :--- |",
        f"| 1. Common-Size P&L | {p['pillar1_commonSize']['status']} | GPM={p['pillar1_commonSize'].get('gpmPct')}%, OPM={p['pillar1_commonSize'].get('opmPct')}%, NPM={p['pillar1_commonSize'].get('npmPct')}% |",
        f"| 2. Profit-to-Cash Bridge | {p['pillar2_profitToCash']['status']} | QoI={p['pillar2_profitToCash'].get('qoi', 'MISSING')}, FakeCashTrap={p['pillar2_profitToCash'].get('fakeCashTrap', 'MISSING')} |",
        f"| 3. DuPont ROE | {p['pillar3_dupontRoe']['status']} | ROE={p['pillar3_dupontRoe'].get('roePct', 'MISSING')}%, LeverageInflated={p['pillar3_dupontRoe'].get('leverageInflatedRoe', False)} |",
        f"| 4. Working Capital & CCC | {p['pillar4_workingCapital']['status']} | DSO={p['pillar4_workingCapital'].get('dsoDays', 'MISSING')}{'d' if isinstance(p['pillar4_workingCapital'].get('dsoDays'), (int, float)) else ''}, CCC={p['pillar4_workingCapital'].get('cccDays', 'MISSING')}{'d' if isinstance(p['pillar4_workingCapital'].get('cccDays'), (int, float)) else ''}, QuickRatio={p['pillar4_workingCapital'].get('quickRatio', 'MISSING')} |",
        f"| 5. Solvency & Credit | {p['pillar5_solvency']['status']} | DER={p['pillar5_solvency'].get('derRatio', 'MISSING')}, ICR={p['pillar5_solvency'].get('icrRatio', 'MISSING')} |",
        "",
        "### Red Flags Triggered",
    ]
    if res["redFlags"]:
        for rf in res["redFlags"]:
            lines.append(f"- {rf}")
    else:
        lines.append("- None triggered.")

    lines.extend([
        "",
        "### 4-Number Baseline Handoff to Financial Decision Canvas",
        f"- **Unrestricted Safe Cash:** {ho['unrestrictedSafeCash']} ({ho['safeCashNote']})",
        f"- **Gross Profit Margin (GPM %):** {ho['grossMarginPct']}",
        f"- **Days Sales Outstanding (DSO):** {ho['dsoDays']}",
        f"- **Debt Headroom:** DER={ho['debtHeadroom']['derRatio']}, ICR={ho['debtHeadroom']['icrRatio']} ({ho['debtHeadroom']['status']})",
        "",
        f"*{res['attribution']}*",
    ])
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Binova Financial Review Expert - 5-Pillar Diagnostic Engine")
    parser.add_argument("--input", help="Path to JSON input file (reads stdin if omitted)")
    parser.add_argument("--json-str", help="Inline JSON string input")
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="Output format")
    args = parser.parse_args(argv)

    if args.json_str:
        payload = json.loads(args.json_str)
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            payload = json.load(f)
    else:
        payload = json.load(sys.stdin)

    result = evaluate_financial_review(payload)
    if args.format == "markdown":
        print(format_markdown_report(result))
    else:
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
