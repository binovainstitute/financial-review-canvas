#!/usr/bin/env python3
"""
Gate A Automated Edge-Case Test Suite & Static Parity Linter for financial-review-expert.
Runs in < 2 seconds with 0 LLM tokens to catch math edge cases, formatting drift,
orphan files, and SKILL.md vs SKILL-chat.md rule parity before any subagent red-team pass.

Licensed under the Apache License, Version 2.0.
"""

from __future__ import annotations

import sys
from pathlib import Path

from frc_calc import evaluate_financial_review, format_markdown_report

SKILL_DIR = Path(__file__).resolve().parents[1]


def run_edge_case_tests() -> None:
    # 1. NAYZ Fake Cash Trap (Positive OCF during Net Loss)
    nayz = evaluate_financial_review({
        "currency": "IDR",
        "periodDays": 365,
        "current": {
            "revenue": 23_860_000_000,
            "cogs": 17_180_000_000,
            "opex": 10_200_000_000,
            "interestExpense": 120_000_000,
            "netIncome": -4_290_000_000,
            "ocf": 12_200_000_000,
            "capex": 6_500_000_000,
            "cash": 9_500_000_000,
            "accountsReceivable": 268_000_000,
            "totalAssets": 85_000_000_000,
            "totalLiabilities": 19_100_000_000,
            "interestBearingDebt": 66_000_000,
            "totalEquity": 65_900_000_000,
        },
    })
    assert nayz["pillars"]["pillar2_profitToCash"]["fakeCashTrap"] is True
    assert nayz["healthGrade"]["grade"] in ("D", "F")
    assert nayz["fdcBaselineHandoff"]["fdcQuickEngineSeed"]["cashFromReceivablesOnly"] is True

    # 2. MIKA Grade A Healthy Company (Zero Interest / Virtually Debt-Free)
    mika = evaluate_financial_review({
        "currency": "IDR",
        "periodDays": 365,
        "current": {
            "revenue": 5_368_320_000_000,
            "cogs": 2_429_700_000_000,
            "opex": 1_284_100_000_000,
            "interestExpense": 0,
            "netIncome": 1_364_810_000_000,
            "ocf": 1_934_750_000_000,
            "capex": 975_900_000_000,
            "cash": 2_540_000_000_000,
            "restrictedCash": 140_000_000_000,
            "accountsReceivable": 734_000_000_000,
            "inventory": 120_000_000_000,
            "accountsPayable": 310_000_000_000,
            "currentAssets": 3_400_000_000_000,
            "currentLiabilities": 754_000_000_000,
            "retainedEarnings": 5_100_000_000_000,
            "totalAssets": 8_200_000_000_000,
            "totalLiabilities": 950_000_000_000,
            "interestBearingDebt": 7_000_000_000,
            "totalEquity": 7_250_000_000_000,
        },
    })
    assert mika["healthGrade"]["grade"] == "A"
    assert mika["pillars"]["pillar5_solvency"]["icrTier"] == "SAFE (Zero Interest Expense)"
    assert mika["pillars"]["pillar5_solvency"]["altmanZPrime"]["zone"] == "SAFE (> 2.90)"
    assert mika["fdcBaselineHandoff"]["unrestrictedSafeCash"] == 2_400_000_000_000.0

    # 3. Zero Revenue Division-by-Zero Guard
    zero_rev = evaluate_financial_review({
        "currency": "USD",
        "current": {"revenue": 0, "cogs": 0, "opex": 50_000, "netIncome": -50_000, "ocf": -45_000},
    })
    assert zero_rev["pillars"]["pillar1_commonSize"]["status"] == "CRITICAL"
    assert zero_rev["healthGrade"]["grade"] == "F"

    # 4. Negative Equity Insolvency Guard
    neg_eq = evaluate_financial_review({
        "currency": "USD",
        "current": {
            "revenue": 1_000_000,
            "cogs": 600_000,
            "opex": 300_000,
            "netIncome": 50_000,
            "ocf": 60_000,
            "totalAssets": 800_000,
            "totalLiabilities": 950_000,
            "interestBearingDebt": 500_000,
            "totalEquity": -150_000,
        },
    })
    assert neg_eq["pillars"]["pillar3_dupontRoe"]["negativeEquity"] is True
    assert neg_eq["pillars"]["pillar3_dupontRoe"]["status"] == "CRITICAL"
    assert neg_eq["healthGrade"]["grade"] == "F"

    # 5. Leverage-Inflated ROE Detection (Equity Multiplier > 2.5x + thin NPM)
    lev_roe = evaluate_financial_review({
        "currency": "USD",
        "current": {
            "revenue": 10_000_000,
            "cogs": 7_500_000,
            "opex": 1_800_000,
            "interestExpense": 350_000,
            "netIncome": 300_000,
            "ocf": 200_000,
            "totalAssets": 8_000_000,
            "totalLiabilities": 6_400_000,
            "interestBearingDebt": 4_000_000,
            "totalEquity": 1_600_000,
        },
    })
    assert lev_roe["pillars"]["pillar3_dupontRoe"]["threeFactor"]["equityMultiplier"] == 5.0
    assert lev_roe["pillars"]["pillar3_dupontRoe"]["leverageInflatedRoe"] is True
    assert lev_roe["pillars"]["pillar2_profitToCash"]["status"] == "CRITICAL"

    # 6. Multi-Period Working Capital Cash Leakage + Negative Operating Leverage
    leak = evaluate_financial_review({
        "currency": "IDR",
        "periodDays": 365,
        "prior": {
            "revenue": 20_000_000_000,
            "cogs": 12_000_000_000,
            "opex": 4_000_000_000,
            "accountsReceivable": 2_739_726_027,  # ~50d
            "inventory": 1_315_068_493,           # ~40d
            "accountsPayable": 986_301_370,       # ~30d
        },
        "current": {
            "revenue": 24_000_000_000,            # +20%
            "cogs": 15_120_000_000,               # GPM dropped 3pp (40% -> 37%)
            "opex": 5_200_000_000,                # +30% (> 20% rev growth)
            "netIncome": 2_500_000_000,
            "ocf": 1_500_000_000,                 # QoI 0.60x
            "accountsReceivable": 5_589_041_096,  # ~85d (+35d)
            "inventory": 2_485_479_452,           # ~60d (+20d)
            "accountsPayable": 1_242_739_726,     # ~30d
        },
    })
    assert leak["pillars"]["pillar1_commonSize"]["status"] == "CAUTION"
    assert leak["pillars"]["pillar4_workingCapital"]["dsoAlert"] is True
    assert leak["pillars"]["pillar4_workingCapital"]["cashLeakage"]["dsoDeltaDays"] == 35.0
    assert leak["pillars"]["pillar4_workingCapital"]["cashLeakage"]["cashLockedByDso"] > 2_000_000_000

    # 7. Partial Single-Period Input -> Strict MISSING (Never 0)
    partial = evaluate_financial_review({
        "currency": "USD",
        "current": {
            "revenue": 500_000,
            "cogs": 200_000,
            "accountsReceivable": 110_000,  # ~80.3d DSO, no DIO/DPO
        },
    })
    assert partial["pillars"]["pillar2_profitToCash"]["status"] == "MISSING"
    assert partial["pillars"]["pillar3_dupontRoe"]["status"] == "MISSING"
    assert partial["pillars"]["pillar4_workingCapital"]["completeness"] == "PARTIAL"
    assert partial["pillars"]["pillar4_workingCapital"]["dsoAlert"] is True
    assert partial["pillars"]["pillar4_workingCapital"]["cccDays"] == "MISSING"
    assert partial["pillars"]["pillar5_solvency"]["status"] == "MISSING"

    # 8. Markdown report renders cleanly without errors
    md = format_markdown_report(mika)
    assert "Financial Review Health Grade: A" in md
    assert "4-Number Baseline Handoff" in md

    assert "MISSINGd" not in format_markdown_report(partial)
    assert nayz["pillars"]["pillar3_dupontRoe"]["fiveFactor"] == "N/A (Negative or zero EBIT/EBT)"
    assert lev_roe["fdcBaselineHandoff"]["fdcQuickEngineSeed"]["monthlyRevenue"] == 833333.33
    print("GATE A MATH TESTS: 8/8 EDGE-CASE SCENARIOS PASSED!")


def run_static_and_parity_linter() -> None:
    expected_files = [
        "SKILL.md",
        "SKILL-chat.md",
        "README.md",
        "references/frc-diagnostics.md",
        "references/red-flags-and-anchors.md",
        "scripts/frc_calc.py",
        "scripts/test_and_lint.py",
        "assets/frc-report-template.md",
    ]
    errors = []

    for rel in expected_files:
        p = SKILL_DIR / rel
        if not p.exists():
            errors.append(f"Missing expected file: {rel}")
            continue
        txt = p.read_text(encoding="utf-8")
        if "\u2014" in txt:
            errors.append(f"Em-dash found in {rel}")
        if "\u2013" in txt:
            errors.append(f"En-dash found in {rel}")
        forbidden_privacy = "uu " + "pdp"
        if forbidden_privacy in txt.lower():
            errors.append(f"Forbidden privacy-law mention found in {rel}")

    skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    chat_md = (SKILL_DIR / "SKILL-chat.md").read_text(encoding="utf-8")

    # Line count cap (< 500 lines)
    skill_lines = len(skill_md.splitlines())
    if skill_lines >= 500:
        errors.append(f"SKILL.md exceeds 500 lines ({skill_lines})")

    # Orphan file check: all references/scripts/assets (except README & test script) referenced in SKILL.md
    for ref_target in (
        "SKILL-chat.md",
        "references/frc-diagnostics.md",
        "references/red-flags-and-anchors.md",
        "scripts/frc_calc.py",
        "assets/frc-report-template.md",
    ):
        if ref_target not in skill_md:
            errors.append(f"Orphan file not referenced in SKILL.md: {ref_target}")

    # Rule parity check between SKILL.md and SKILL-chat.md
    parity_tokens = [
        "Fake Cash Trap",
        "Leverage-Inflated ROE",
        "MISSING",
        "BCG",
        "PP No. 20 Tahun 2026",
        "11%",
        "6.25%",
        "NAYZ",
        "PPGL",
        "MIKA",
        "MYOR",
    ]
    for token in parity_tokens:
        if token not in chat_md:
            errors.append(f"SKILL-chat.md parity drift: missing '{token}'")

    if errors:
        for e in errors:
            print(f"LINT ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)

    print(f"GATE A STATIC & PARITY LINTER: PASSED! (SKILL.md={skill_lines} lines, 0 dashes, 0 forbidden strings, 0 orphans, 100% chat parity)")


if __name__ == "__main__":
    run_edge_case_tests()
    run_static_and_parity_linter()
