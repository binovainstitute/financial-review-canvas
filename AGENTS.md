# AGENTS.md - Binova Financial Review Canvas (v1.0.0)

Deterministic 5-Pillar trailing financial statement diagnostic engine and AI skill by Binova Institute.

## When to Invoke
- Trigger `skills/financial-review-expert/SKILL.md` for trailing 3 to 24 month P&L, Balance Sheet, and Cash Flow audits, Common-Size YoY/QoQ, Profit-to-Cash Bridge, DuPont ROE, Working Capital cash leakage, Private Altman Z'-Score, and 4-Number Baseline Handoff.
- Do NOT invoke for evaluating a specific upcoming CapEx/expansion decision (use `binovainstitute/financial-decision-canvas`).

## Hard Guardrails
1. Always compute via `skills/financial-review-expert/scripts/frc_calc.py` or `core/engine.mjs` (0 external dependencies, 100% stdlib).
2. Never soften locked Health Grades (`A` through `F`).
3. Mark absent inputs strictly as `MISSING` (never assume `0`).
4. Apply Indonesia 2026 tax/rate anchors only for Indonesia cases; keep non-Indonesia cases strictly isolated.
5. Zero em-dashes, zero en-dashes, zero fabricated quotes, Clean-Room IP only.

## Verification
Run `npm test` to verify 100% Python-Node parity and guardrail hygiene.
