<div align="center">

# Election Results Reconciler

### A SkillsBench task: audit certified election results against hand-entered tally sheets

**Fuzzy matching. Discrepancy classification. An audit report that machines can read.**

**MENADevs** · SkillsBench Tasks · December 2026

[Overview](#overview) · [The task](#1-the-task) · [The skills](#2-the-skills) · [Results](#3-results) · [Verification](#4-verification) · [Bundled task](#5-bundled-task-college-application-shortlist) · [Layout](#6-repository-layout)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>6</h1><b>planted discrepancies</b><br><sub>across 8 precincts and 3 candidates</sub></td>
    <td align="center" width="220"><h1>8 / 8</h1><b>checks with skills</b><br><sub>recorded Claude Code run</sub></td>
    <td align="center" width="220"><h1>1 / 8</h1><b>checks without skills</b><br><sub>same model, same brief</sub></td>
    <td align="center" width="220"><h1>2</h1><b>tasks in the package</b><br><sub>plus a college shortlist task</sub></td>
  </tr>
</table>

## Overview

After an election, auditors compare the certified results with the tally sheets that were filled in by hand on election night. The two records should agree. In practice the hand-entered copy carries typing errors, formatting noise, and gaps, and every disagreement has to be found, classified, and ranked by severity.

This task puts an AI agent in the auditor's seat. The agent receives both records, reconciles them using only the Python standard library, and writes a JSON audit report. A verifier then checks the report against the six discrepancies planted in the data. Two skills are mounted with the task: one covers the audit method and report format, the other covers fuzzy record linkage.

In the recorded runs, the same model with the same brief passed all 8 checks with the skills and 1 of 8 without them. Without skills the agent found every discrepancy, but it wrote the report in its own format, and the verifier rejected it (see [Results](#3-results)).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/reconciliation-map-dark.svg">
  <img src="assets/reconciliation-map-light.svg" width="860" alt="Reconciliation map of 8 precincts by 3 candidates. Matching cells are gray. Flagged: North Ward, Maria Chen, low vote mismatch, 1,247 against 1,249. South Ward, James Walker, high, impossible value, 756 against 4,500 with 2,100 registered. West Ward, Sofia Rivera, medium vote mismatch, 201 against 187. Central, Maria Chen, high vote mismatch, 1,892 against 1,742. University District, Sofia Rivera, high, candidate missing. Harbor Area, high, entire precinct missing, reported once. East Ward is spelled East Wrd in the tally sheets and matches after fuzzy matching.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> What the agent has to find: the six planted discrepancies by precinct and candidate, coloured by severity. The East Ward sheet is misspelled "East Wrd" but matches once linked.</p>

---

## 1. The task

> *I'm running a post election audit and need help comparing two records of the same election. The official certified results and the hand entered tally sheets should match, but the tally data was typed in manually so there are probably some errors.*
>
> From [`instruction.md`](election-results-reconciler/instruction.md)

### Inputs and output

| | File | Contents |
| --- | --- | --- |
| **Input** | `/root/official_results.csv` | Certified results: 24 rows covering 8 precincts and 3 candidates, with each precinct's registered voters |
| **Input** | `/root/tally_sheets.json` | Hand-entered tally sheets for the same election: 7 precinct sheets |
| **Output** | `/root/audit_report.json` | One entry per discrepancy, plus a summary section with precinct counts and breakdowns by severity and type |

Each discrepancy records the `precinct`, `candidate`, `discrepancy_type`, `severity`, `official_votes`, `tally_votes`, and `difference`. Values that do not exist are `null`. The agent must use fuzzy matching to align precinct names, use only the standard library, and leave the inputs untouched.

### Classification rules

| Type | When it applies | Severity |
| --- | --- | --- |
| `vote_count_mismatch` | Both sources have the count, but the numbers differ | **Low** for a difference of 10 or under, **medium** for 11 to 100, **high** above 100 |
| `impossible_value` | The tally count exceeds the precinct's registered voters | **High** |
| `candidate_missing` | The precinct is present, but a candidate's row is absent | **High** |
| `precinct_missing` | The whole precinct is absent. This is one entry with `candidate: null`, not one per candidate | **High** |

### What the data tests

The tally sheets reproduce the errors a real audit meets. Each one has a single correct handling:

| Trap | In the data | Correct handling |
| --- | --- | --- |
| Formatted number | North Ward, Maria Chen: `"1,249"` stored as text | Parse it to 1,249. The difference is 2, so the entry is **low** |
| Misspelled precinct | `"East Wrd"` | Fuzzy-match it to East Ward. The counts agree, so there is **no discrepancy** |
| Impossible count | South Ward, James Walker: 4,500 votes against 2,100 registered | Report `impossible_value`, not an ordinary mismatch |
| Missing candidate row | University District: no row for Sofia Rivera | Report `candidate_missing` |
| Missing precinct | No sheet for Harbor Area | Report **one** `precinct_missing` entry, not three |
| Severity boundaries | West Ward differs by 14, Central by 150 | **Medium** for West Ward and **high** for Central |

**Environment:** Ubuntu 24.04 with Python 3 and no third-party packages, 1 CPU, 4 GB of memory, and a 900-second agent timeout. The task is rated medium difficulty, in the data-analysis category.

## 2. The skills

Skills are short instruction files that the agent can load on demand. Both skills are copied into the locations that the major agent harnesses read, including `/root/.claude/skills`, `/root/.codex/skills`, and `/root/.gemini/skills`.

| Skill | Length | What it gives the agent |
| --- | :-: | --- |
| [`multi-source-audit`](election-results-reconciler/environment/skills/multi-source-audit/SKILL.md) | 159 lines | The end-to-end audit workflow. The four discrepancy types and their granularity rule (one entry per missing precinct). The severity function. Checking impossible values before mismatches. Counting precincts with issues as a set. Severity-first sorting. **The report schema, with exact field and summary key names.** |
| [`fuzzy-record-linkage`](election-results-reconciler/environment/skills/fuzzy-record-linkage/SKILL.md) | 82 lines | Matching records whose identifiers differ slightly, using the standard library's `difflib`. Cut-off guidance (0.75 to 0.8 for typos), normalisation before matching, and building a reusable name map. |

Both skills are written as general patterns for any pair of datasets that should agree, such as financial statements or inventory counts. They are not answer keys.

## 3. Results

Three runs were recorded with [Harbor](https://github.com/harbor-framework/harbor), the evaluation framework SkillsBench uses. The two agent runs used the same model, the same agent version, and the same brief. The only difference was whether the task skills were available.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/check-matrix-dark.svg">
  <img src="assets/check-matrix-light.svg" width="860" alt="Pass/fail matrix for the 8 verifier checks. Reference solution: 8 of 8, reward 1. Without skills: only the report-structure check passes, 1 of 8, reward 0. With skills: 8 of 8, reward 1.">
</picture>
</p>

<p align="center"><b>Figure 2.</b> Verifier results for the three recorded runs. The reward is 1 only when all 8 checks pass.</p>

| Run | Agent | Skills available | Checks | Reward | Agent time | Recorded run |
| --- | --- | --- | :-: | :-: | :-: | --- |
| Reference solution | `oracle` | not applicable | 8 / 8 | **1** | 2 s | [View run](election-results-reconciler/jobs/2026-04-06__13-18-58/) |
| Without skills | Claude Code 2.1.92 · Claude Sonnet 4 | built-in only | 1 / 8 | **0** | 71 s | [View run](election-results-reconciler/jobs/2026-04-06__13-23-35/) |
| With skills | Claude Code 2.1.92 · Claude Sonnet 4 | `multi-source-audit`, `fuzzy-record-linkage` | 8 / 8 | **1** | 69 s | [View run](election-results-reconciler/jobs/2026-04-06__13-29-53/) |

### What made the difference

**Without skills, the analysis was right, but the report was not usable.** The agent matched "East Wrd", parsed `"1,249"`, and found all six discrepancies with the correct types, severities, vote counts, and differences. It then wrote the report in a schema it invented. The verifier reads the report by field name, so it could not find any of the discrepancies:

| Report field | Without skills | Required |
| --- | --- | --- |
| Discrepancy type | `type` | `discrepancy_type` |
| Breakdown by severity | `severity_breakdown` | `discrepancies_by_severity` |
| Breakdown by type | `type_breakdown` | `discrepancies_by_type` |

**With skills, the agent loaded `multi-source-audit` before writing any code,** followed its workflow and report contract, and passed every check.

In this task the skill does not supply the reasoning, which the model already has. It supplies the conventions that downstream systems rely on: exact field names, granularity rules, and severity tiers. A capable model cannot guess these conventions, and an automated audit pipeline cannot work without them.

> [!NOTE]
> Each configuration was run once, on 6 April 2026. Both agent runs used an earlier wording of the brief, and the wording was the same for both. The current [`instruction.md`](election-results-reconciler/instruction.md) names each discrepancy field explicitly. The summary key names are defined in the `multi-source-audit` skill. Agent runs against the current wording have not been recorded.

## 4. Verification

Both tasks in this package were re-run with Harbor on 1 December 2026, in clean containers built from each task's own Dockerfile. The reference solution must earn the full reward. The no-op agent, which changes nothing, must earn zero.

| Task | Agent | Checks passed | Reward | Result |
| --- | --- | :-: | :-: | :-: |
| Election results reconciler | `oracle` (reference solution) | 8 / 8 | 1 | ✅ |
| Election results reconciler | `nop` (does nothing) | 0 / 8 | 0 | ✅ |
| College application shortlist | `oracle` (reference solution) | 17 / 17 | 1 | ✅ |
| College application shortlist | `nop` (does nothing) | 0 / 17 | 0 | ✅ |

<details>
<summary><b>Reproduce</b></summary>

```bash
# Reference solution and no-op baseline
harbor run -p election-results-reconciler -a oracle
harbor run -p election-results-reconciler -a nop

# Agent run with skills (needs ANTHROPIC_API_KEY)
harbor run -p election-results-reconciler -a claude-code -m anthropic/claude-sonnet-5-5
```

To run the without-skills condition, build the environment without the `skills/` directory. The recorded runs used Claude Sonnet 4, which has since been retired. The command above uses its successor, Claude Sonnet 5.5.

</details>

## 5. Bundled task: college application shortlist

The original archive also contained a second, separately authored SkillsBench task. It is preserved here unchanged in [`college-application-shortlist/`](college-application-shortlist/).

A student asks for their top five universities for Computer Science, under hard constraints, and for a proper comparison: four-year net cost with tuition inflation, ROI against starting salaries, and a weighted ranking matrix. The agent must pull every number from the bundled datasets through the search skills, and must run the financial analysis through the compute and matrix skills instead of its own arithmetic.

| Step | Universities remaining |
| --- | :-: |
| In the bundled dataset | 40 |
| Not rural | 38 |
| Computer Science, out-of-state tuition ≤ $40,000 | 15 |
| Guaranteed on-campus housing for at least one year | 15 |
| Merit scholarship of $10,000 or more | 13 |
| **Shortlisted, ranked by weighted composite score** | **5** |

- **Data:** six CSV datasets: universities (40), programs (104), scholarships (83), housing (79), cost of living (38), and athletics (40).
- **Skills:** nine skills in total. Six are required: four search skills, `compute-affordability`, and `build-comparison-matrix`. Three are distractors that fit the domain but not the brief: weather, nightlife, and campus dining. Choosing the right tools is part of the test.
- **Outputs:** `shortlist.json`, with a per-school four-year cost breakdown, ROI, and payback period, and `comparison_matrix.csv`, with raw, normalised, and weighted scores per criterion. The weights are program ranking 0.30, net cost 0.25, ROI 0.20, salary 0.15, and housing 0.10.
- **Verifier:** 17 checks. They cover the output files and structure, each constraint, the plausibility of the four-year costs, tuition rising year over year, the matrix columns and ranks, and the tools the agent reports calling.

No agent runs were recorded for this task. Its reference solution and no-op baseline are verified in [section 4](#4-verification).

## 6. Repository layout

```
election-results-reconciler/
├── election-results-reconciler/        Primary task
│   ├── instruction.md                  Brief given to the agent
│   ├── task.toml                       Metadata, timeouts, resources
│   ├── environment/                    Dockerfile, both input files, skills/ (2)
│   ├── solution/solve.sh               Reference solution (standard-library Python)
│   ├── tests/                          Verifier: test.sh + test_outputs.py (8 checks)
│   └── jobs/                           Recorded Harbor runs with logs and agent trajectories
├── college-application-shortlist/      Bundled task, preserved unchanged
│   ├── instruction.md · task.toml
│   ├── environment/                    Dockerfile, data/ (6 CSVs), skills/ (9)
│   ├── solution/solve.sh               Reference solution built on the skill scripts
│   └── tests/                          Verifier (17 checks)
└── assets/                             Figures for this page (light and dark)
```

Each task follows the standard SkillsBench layout and runs on its own with `harbor run -p <task-folder>`.

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
