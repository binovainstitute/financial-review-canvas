# Financial Review Expert (Open-Source AI Agent Skill)

[![Agent Skills Standard](https://img.shields.io/badge/Standard-agentskills.io-191839.svg)](https://agentskills.io/)
[![Content License: CC BY-SA 4.0](https://img.shields.io/badge/Docs_License-CC_BY--SA_4.0-lightgrey.svg)](../../LICENSE-CONTENT-CC-BY-SA-4.0.txt)
[![Code License: Apache 2.0](https://img.shields.io/badge/Scripts_License-Apache_2.0-blue.svg)](../../LICENSE-CODE-APACHE-2.0.txt)

An open-source, `agentskills.io`-compliant CFO financial statement diagnostic partner by **[Binova Institute](https://binovainstitute.com/financial-review-canvas/)**. Built as the companion skill to [`financial-decision-expert`](https://github.com/binovainstitute/financial-decision-canvas), it turns trailing 3 to 24 month financial statements (P&L, Balance Sheet, Cash Flow) into a deterministic **5-Pillar Executive Medical Check-Up** and hands off **4 verified baseline numbers** directly into the **Financial Decision Canvas**.

- **Language:** Default English with **automatic user-language matching** (Indonesian, English, or any other language).
- **Dual Edition:** Full modular package (`SKILL.md` + `references/` + `scripts/` + `assets/`) for agentic tools with Python execution, plus a single-file **Chat-Lite Edition** (`SKILL-chat.md`) for standard chat interfaces.

## Package Structure

```text
skills/financial-review-expert/
├── SKILL.md                        # Full Edition (<200 lines, agentskills.io YAML frontmatter)
├── SKILL-chat.md                   # Chat-Lite Edition (single script-free file for Gemini Chat / Gem)
├── README.md                       # This installation & usage guide
├── references/
│   ├── frc-diagnostics.md          # 5 Diagnostic Pillars, Altman Z'-Score, Health Grade & IDX benchmarks
│   └── red-flags-and-anchors.md    # 12 Red Flags, Dec 2026 Indonesia anchors, Privacy & Clean-Room IP
├── scripts/
│   ├── frc_calc.py                 # Zero-dependency Python 3 diagnostic & baseline handoff engine
│   └── test_and_lint.py            # Automated Gate A edge-case suite + static & parity linter
└── assets/
    └── frc-report-template.md      # 1-Page Executive Medical Check-Up & FDC Handoff template
```

## 3 Ways to Install & Use

### Path 1: Gemini Chat, Custom Gem, Claude Projects, or ChatGPT Custom GPT (No Coding)
1. Open [`SKILL-chat.md`](SKILL-chat.md) and copy the entire file.
2. Paste it into your **Gemini Custom Gem**, **Claude Project**, or **ChatGPT Custom GPT** instructions.
3. Paste anonymized P&L, Balance Sheet, and Cash Flow figures (1 to 3 periods) and ask for a **Financial Review Canvas** check-up in English or Bahasa Indonesia.

### Path 2: Gemini Task, Claude.ai Skills, or ZIP Upload
1. Download the repository ZIP (`Code -> Download ZIP`) and compress the `skills/financial-review-expert/` folder as `financial-review-expert.zip`.
2. Upload the skill folder/ZIP to your Skills Manager.

### Path 3: Gemini CLI, Claude Code, Cursor, or Local Developer Setup

```bash
git clone https://github.com/binovainstitute/financial-review-canvas.git
cd financial-review-canvas

# Run automated edge-case tests and static parity linter
npm test
```

Run the diagnostic engine directly from CLI:

```bash
python3 -B skills/financial-review-expert/scripts/frc_calc.py \
  --format markdown \
  --json-str '{"currency":"IDR","periodDays":365,"current":{"revenue":23860000000,"cogs":17180000000,"opex":10200000000,"netIncome":-4290000000,"ocf":12200000000,"capex":6500000000,"cash":9500000000,"accountsReceivable":268000000,"totalAssets":85000000000,"totalLiabilities":19100000000,"interestBearingDebt":66000000,"totalEquity":65900000000}}'
```

## Licensing & Disclaimer

- Documentation, references, and templates: **CC BY-SA 4.0** (attribution to **Binova Institute** required).
- Calculation scripts and tests: **Apache 2.0**.
- Private internal corporate usage never requires publishing confidential financial statements.
- Educational decision-support tool only; not a statutory audit, certified tax filing, or legal advice.
