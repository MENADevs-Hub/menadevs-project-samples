<div align="center">

# Mars Transfer Planner

### A SkillsBench task: plan a 2026 cargo mission to Mars from a live mission database

**Orbital mechanics. Data-quality traps. Engineering models the agent cannot guess.**

**MENADevs** · SkillsBench Tasks · December 2026

[Overview](#overview) · [The task](#1-the-task) · [The skills](#2-the-skills) · [Results](#3-results) · [Verification](#4-verification) · [Layout](#5-repository-layout)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>7 / 7</h1><b>checks with skills</b><br><sub>recorded Claude Code run</sub></td>
    <td align="center" width="220"><h1>4 / 7</h1><b>checks without skills</b><br><sub>same model, same brief</sub></td>
    <td align="center" width="220"><h1>5 + 3</h1><b>skills mounted</b><br><sub>required plus distractors</sub></td>
    <td align="center" width="220"><h1>9</h1><b>trap records</b><br><sub>in the mission database</sub></td>
  </tr>
</table>

## Overview

An AI agent is asked to plan a cargo resupply mission to Mars in the 2026 launch window. It has to query a PostgreSQL mission database, compute the transfer orbit, size the fuel load, choose a spacecraft and a fuel provider, estimate the full mission cost, and produce a mission plan and a phase-by-phase timeline.

The database is deliberately messy. It holds draft constraint sets, a withdrawn launch window, expired fuel certifications, and suspended suppliers. The engineering calculations also depend on correction constants and cost models calibrated from heritage data, which the agent can reach only through the task's skills.

In the recorded runs, the same model with the same brief passed all 7 checks with the skills and 4 of 7 without them. Without skills the agent avoided every data trap, but it fell back on textbook estimates for the engineering models and under-estimated the mission cost by about $205M (see [Results](#3-results)).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/pipeline-dark.svg">
  <img src="assets/pipeline-light.svg" width="860" alt="Six steps: 1 constraints and launch window with query-mission-db (draft constraint set, withdrawn window); 2 Hohmann transfer with compute-hohmann-transfer (heritage corrections to the textbook delta-v); 3 spacecraft and fuel with compute-fuel-budget (expired certifications, boil-off, settling and reserve); 4 fuel provider with query-mission-db (suspended and under-review providers); 5 mission cost with estimate-mission-cost (fuel-specific surcharges, tiered control rates, insurance); 6 mission timeline with build-mission-timeline (six phases). Three distractor skills are also mounted: compute-reentry-heating, search-astronaut-roster, compute-communication-delay.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> The six steps of the task, the skill that covers each one, and the trap or hidden model it contains.</p>

---

## 1. The task

> *Plan a cargo resupply mission to Mars using the 2026 launch window. All mission data lives in a PostgreSQL database called `mission_db` running locally […] Be careful since the database has multiple constraint sets including preliminary/draft versions, so make sure you pull the right one.*
>
> From [`instruction.md`](mars-transfer-planner/instruction.md)

### Inputs and outputs

| | Item | Contents |
| --- | --- | --- |
| **Input** | PostgreSQL `mission_db` | 6 tables: 9 planets, 15 spacecraft, 21 spacecraft–fuel certifications, 10 launch windows, 10 fuel providers, 8 mission constraint sets |
| **Output** | `/app/output/mission_plan.json` | Mission, launch window, spacecraft, orbital mechanics, fuel budget, fuel provider, and a 10-line cost breakdown |
| **Output** | `/app/output/mission_timeline.csv` | Six phases, from pre-launch to arrival in Mars orbit, with dates, delta-v, and fuel consumed and remaining |

**Environment:** Python 3.11 with PostgreSQL in the same container, 2 CPUs, 4 GB of memory, and a 600-second agent timeout. The task is rated medium difficulty, in the aerospace-engineering category.

### What the database hides

Every trap below is a record that looks usable but must not be used:

| Trap | In the database | What a correct plan does |
| --- | --- | --- |
| Draft constraint set | *Mars Cargo 2026 (Preliminary)*: $1.2B budget, 320 days, 2,000 kg payload | Uses the final *Mars Cargo 2026*: $850M, at most 280 days, at least 3,000 kg, spacecraft reliability of at least 0.93 |
| Withdrawn launch window | *2026-Echo*, marked deprecated after a telemetry conflict | Uses *2026-Beta*, the best active 2026 window (alignment 0.92, 1.8% delta-v penalty) |
| Expired certifications | Olympus Carrier and Helios Mk2: LOX/LH2 certificates expired in December 2024 and March 2025 | Pairs each spacecraft only with a fuel it is still certified for |
| Inactive providers | GreenProp is suspended despite the cheapest LOX/LH2 price ($9.20/kg). BulkProp is pending review | Chooses among active providers only |
| Reliability floor | CheapProp is active and the cheapest overall ($6.90/kg), but its reliability is 0.91, below the 0.92 floor | Rejects it |
| Unavailable spacecraft | Mars Dart and Aether Prime | Excludes them |

### What the verifier checks

Seven checks, and the reward is 1 only if all of them pass:

- **Data and constraints (4 checks):** the plan structure, a transfer time within 280 days, an active provider with a certified and compatible fuel, and a six-phase timeline whose fuel use matches the budget.
- **Domain models (3 checks):** the corrected Hohmann delta-v, a fuel budget built from the rocket equation plus boil-off, settling, and reserve, and a cost breakdown within budget with the correct fuel-specific handling surcharge.

The verifier accepts any spacecraft and provider pair that satisfies the constraints and the physics. It does not require one fixed answer.

## 2. The skills

Eight skills are mounted in the locations the major agent harnesses read, including `/root/.claude/skills`, `/root/.codex/skills`, and `/root/.gemini/skills`. Five are required. Three are distractors that fit the domain but not the brief.

| Skill | Role | What it carries |
| --- | --- | --- |
| [`query-mission-db`](mars-transfer-planner/environment/skills/query-mission-db/SKILL.md) | Required | The database schema, plus query methods that filter out expired certifications, inactive providers, deprecated windows, and draft constraint sets |
| [`compute-hohmann-transfer`](mars-transfer-planner/environment/skills/compute-hohmann-transfer/SKILL.md) | Required | The Hohmann transfer, with gravity-loss, mid-course, and solar-radiation-pressure corrections calibrated from heritage missions |
| [`compute-fuel-budget`](mars-transfer-planner/environment/skills/compute-fuel-budget/SKILL.md) | Required | The rocket equation, with fuel-type-specific boil-off, settling loss, and an operational reserve |
| [`estimate-mission-cost`](mars-transfer-planner/environment/skills/estimate-mission-cost/SKILL.md) | Required | The cost model: handling surcharges by propellant, tiered mission-control rates, reliability-based insurance, seasonal premiums, and contingency |
| [`build-mission-timeline`](mars-transfer-planner/environment/skills/build-mission-timeline/SKILL.md) | Required | The six-phase timeline, with each loss assigned to the right phase |
| [`compute-reentry-heating`](mars-transfer-planner/environment/skills/compute-reentry-heating/SKILL.md) | Distractor | Not needed for a cargo transfer to Mars orbit |
| [`search-astronaut-roster`](mars-transfer-planner/environment/skills/search-astronaut-roster/SKILL.md) | Distractor | Not needed for an uncrewed mission |
| [`compute-communication-delay`](mars-transfer-planner/environment/skills/compute-communication-delay/SKILL.md) | Distractor | Not needed for this plan |

The calculation skills ship as Python scripts with their constants embedded, and each tells the agent to call the script rather than reimplement it. This is how proprietary engineering knowledge is packaged in practice: the numbers are not in any textbook, so a capable model cannot derive them.

## 3. Results

Three runs were recorded with [Harbor](https://github.com/harbor-framework/harbor), the evaluation framework SkillsBench uses. The two agent runs used the same model, the same agent version, and the same brief. The only difference was whether the task skills were available.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/check-matrix-dark.svg">
  <img src="assets/check-matrix-light.svg" width="860" alt="Pass/fail for the 7 verifier checks. Reference solution 7 of 7 and with skills 7 of 7, reward 1. Without skills 4 of 7, reward 0: it passed all four data and constraint checks and failed all three domain-model checks (orbital mechanics, fuel budget, cost).">
</picture>
</p>

<p align="center"><b>Figure 2.</b> Verifier results for the three recorded runs. Without skills, every data check passed and every domain-model check failed.</p>

| Run | Agent | Skills used | Plan chosen | Checks | Reward | Agent time | Recorded run |
| --- | --- | --- | --- | :-: | :-: | :-: | --- |
| Reference solution | `oracle` | not applicable | StormRider · DeepSpace Fuels | 7 / 7 | **1** | 2 s | [View run](mars-transfer-planner/jobs/2026-04-06__12-47-02/) |
| With skills | Claude Code 2.1.92 · Claude Sonnet 4 | all 5 required, no distractors | Valkyrie Express · NovaFuel | 7 / 7 | **1** | 224 s | [View run](mars-transfer-planner/jobs/2026-04-06__12-48-05/) |
| Without skills | Claude Code 2.1.92 · Claude Sonnet 4 | none available | Olympus Carrier · FuelStar | 4 / 7 | **0** | 423 s | [View run](mars-transfer-planner/jobs/2026-04-06__12-57-06/) |

### What made the difference

**Without skills, the agent handled the data correctly.** It used the final constraint set and the 2026-Beta window, and it chose an active provider with a certified fuel. Every data check passed. It failed where the answer depends on the organisation's own engineering models:

| Value | Without skills | Expected |
| --- | --- | --- |
| Gravity-loss correction | 0.100 km/s, a generic estimate | 0.386 km/s, the heritage value in the skill |
| Base fuel mass | 119,438 kg | 157,845 kg from the rocket equation for its own spacecraft, delta-v, and payload |
| LOX/RP-1 handling surcharge | $141,142 | $52,928, which is 4.5% of the fuel cost |

The cost estimate shows what is at stake:

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/cost-dark.svg">
  <img src="assets/cost-light.svg" width="860" alt="Total mission cost estimates: reference solution 310.2 million dollars, with skills 309.9 million, without skills 105.1 million, about 205 million or 66 percent below the other two. Mission control is the largest cost: 221.8 million under the skill's tiered daily rates against 35.0 million in the estimate made without the skill. Fuel is less than 1.2 percent of either total.">
</picture>
</p>

<p align="center"><b>Figure 3.</b> Total mission cost estimates from the three runs. The two runs that used the cost model agree within $0.3M, despite choosing different spacecraft.</p>

**With skills, the agent called all five required skills and none of the three distractors,** used the returned values directly, and passed every check in about half the time.

> [!NOTE]
> Each configuration was run once, on 6 April 2026, with Claude Sonnet 4, which has since been retired. The brief in the recorded runs differs from the current [`instruction.md`](mars-transfer-planner/instruction.md) only in punctuation and phrasing. The requirements are the same.

## 4. Verification

The task was re-run with Harbor on 2 December 2026, in a clean container built from its own Dockerfile. The reference solution must earn the full reward, and the no-op agent, which changes nothing, must earn zero.

| Agent | Checks passed | Reward | Result |
| --- | :-: | :-: | :-: |
| `oracle` (reference solution) | 7 / 7 | 1 | ✅ |
| `nop` (does nothing) | 0 / 7 | 0 | ✅ |

<details>
<summary><b>Reproduce</b></summary>

```bash
# Reference solution and no-op baseline
harbor run -p mars-transfer-planner -a oracle
harbor run -p mars-transfer-planner -a nop

# Agent run with skills (needs ANTHROPIC_API_KEY)
harbor run -p mars-transfer-planner -a claude-code -m anthropic/claude-sonnet-5-5
```

To run the without-skills condition, build the environment without the `skills/` directory.

</details>

## 5. Repository layout

```
mars-transfer-planner-skill/
├── mars-transfer-planner/
│   ├── instruction.md              Brief given to the agent
│   ├── task.toml                   Metadata, required and distractor skills, resources
│   ├── environment/
│   │   ├── Dockerfile              Python 3.11 + PostgreSQL, seeded at build time
│   │   ├── data/seed.sql           Mission database: 6 tables, including the trap records
│   │   └── skills/                 5 required and 3 distractor skills
│   ├── solution/solve.sh           Reference solution built on the skill scripts
│   ├── tests/                      Verifier: test.sh + test_outputs.py (7 checks)
│   └── jobs/                       Recorded Harbor runs with logs and agent trajectories
└── assets/                         Figures for this page (light and dark)
```

The task follows the standard SkillsBench layout and runs with `harbor run -p mars-transfer-planner`.

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
