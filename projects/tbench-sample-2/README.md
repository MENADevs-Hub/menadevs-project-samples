<div align="center">

# Email Suppression Planner

### A Terminal-Bench debugging task: repair the Node.js pipeline that decides who may receive email

**Event streams. A precise contract. Nine subtle defects.**

**MENADevs** · Terminal-Bench Tasks · December 2026

[Overview](#overview) · [The task](#1-the-task) · [The contract](#2-the-contract) · [The defects](#3-the-defects) · [Verification](#4-verification) · [Layout](#5-repository-layout)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>9</h1><b>planted defects</b><br><sub>across 5 of 17 modules</sub></td>
    <td align="center" width="220"><h1>14</h1><b>verifier tests</b><br><sub>each runs the real CLI</sub></td>
    <td align="center" width="220"><h1>4 / 14</h1><b>pass on the shipped code</b><br><sub>14 / 14 after the fix</sub></td>
    <td align="center" width="220"><h1>90 min</h1><b>expert estimate</b><br><sub>180 min for a junior engineer</sub></td>
  </tr>
</table>

## Overview

Before an email platform sends a campaign, it has to know who must not receive it: addresses that bounced, people who complained, and people who unsubscribed from a list. This task's planner reads those lifecycle events from a JSONL stream and writes a suppression report that downstream send jobs rely on.

The shipped planner makes wrong send/no-send decisions when events arrive out of order or are later corrected by a resubscribe. An AI agent, working in a terminal with no internet access, has to find and fix the defects using a written behavioural contract as the source of truth, and must keep the command-line interface and the report format unchanged.

The defects are realistic and subtle: an off-by-one at an expiry boundary, a `0` that is treated as "missing", events processed in file order instead of time order, and a resubscribe that clears a complaint. In production, each one either sends email to someone who should be suppressed or blocks someone who should not be.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/bug-map-dark.svg">
  <img src="assets/bug-map-light.svg" width="860" alt="The planner's pipeline from events.jsonl to report.json in five stages, with the nine defects. 1 Read, files.js: invalid-JSON detail trimmed and cut to 120 characters. 2 Validate, normalize.js and time.js: emails not trimmed before lower-casing, list IDs not trimmed, non-string timestamps accepted. 3 Order, evaluate.js: future events dropped without a warning, applied in file order not by timestamp. 4 Apply, state.js: expiry_days 0 ignored, resubscribe clears complaints and hard bounces. 5 Report, report.js and time.js: reason still active at exactly expires_at.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> Where the nine defects sit in the planner's pipeline. The agent is not told where they are.</p>

---

## 1. The task

> *The suppression planner in /app is giving bad send/no-send decisions when historical email events arrive out of order or are later corrected by resubscribe activity. Please fix the Node.js implementation so the CLI produces a deterministic suppression report from JSONL event input.*
>
> From [`instruction.md`](instruction.md)

### What the agent works with

| Path in the container | Contents |
| --- | --- |
| `/app/bin/suppression-cli.js` | The command-line entry point: `--events`, `--as-of`, `--out` |
| `/app/src/` | The planner: 17 small modules, 380 lines, with no dependencies |
| `/app/docs/suppression-contract.md` | The behavioural contract and the source of truth |
| `/app/config/`, `/app/data/`, `/app/fixtures/` | Default windows, list names, and sample inputs, which the docs say are not authoritative |
| `/app/scripts/smoke-check.js` | A minimal check that the module loads |

**Constraints:** follow the contract, keep the CLI shape and the JSON output fields intact, and work without internet access.

**Environment:** Node.js 22 on Debian, with tmux and asciinema for terminal sessions and Python with pytest for the verifier. 2 CPUs, 4 GB of memory, and a 20-minute agent timeout. The task is in the debugging category, as a pipeline bug fix.

## 2. The contract

[`suppression-contract.md`](environment/docs/suppression-contract.md) specifies the planner's behaviour exactly. Four suppression reasons:

| Reason | Scope | Expires | Cleared by a later resubscribe |
| --- | --- | --- | --- |
| `complaint` | Global | Never | Never |
| `hard_bounce` | Global | After 180 days, unless `expiry_days` is set | Never before it expires |
| `soft_bounce` | Global | After 14 days, unless `expiry_days` is set | By any resubscribe |
| `unsubscribe` | `list:<list_id>` | Never, unless `expiry_days` is set | By a resubscribe to the same list, or a global resubscribe |

The processing rules:

- **Validation in file order.** Rows are validated in the order they appear in the file. Invalid rows produce one of 11 warning codes and never create a recipient.
- **Duplicates.** The first valid row with a given `event_id` wins. A future row still reserves its ID, because duplicate filtering runs before the future-event filter.
- **Ordering.** Events are applied by timestamp, with the line number as the tie-breaker. Events after `--as-of` are ignored with a warning.
- **Expiry.** The expiry window is half-open: a reason is active only while `as_of < expires_at`.
- **Identity.** An email address is identified by `email.trim().toLowerCase()`. Plus tags and dots are kept.
- **Deterministic output.** The report has fixed key order, sorted recipients, reasons, and warnings, and summary counts.

## 3. The defects

Nine defects are planted in five files. Each one breaks a rule in the contract:

| # | File | Defect | Effect on the report |
| :-: | --- | --- | --- |
| 1 | `files.js` | Invalid-JSON warning detail is trimmed and cut to 120 characters | The warning no longer shows the raw line that the contract requires |
| 2 | `normalize.js` | Email addresses are lower-cased but not trimmed | `" User@example.com"` and `"user@example.com"` become two recipients |
| 3 | `normalize.js` | List IDs are not trimmed | A padded list ID becomes a separate scope, so a resubscribe may not clear the matching unsubscribe |
| 4 | `time.js` | Non-string timestamps, such as numbers, parse as valid dates | A row with a numeric timestamp is accepted instead of rejected as invalid |
| 5 | `evaluate.js` | Future events are dropped without a warning | Events after `--as-of` disappear from the warnings list |
| 6 | `evaluate.js` | Events are applied in file order | An older event that appears later in the file overrides a newer one |
| 7 | `state.js` | `expiry_days: 0` falls back to the default window (`\|\|` on a falsy value) | A zero-day override keeps the bounce active for 14 or 180 days |
| 8 | `state.js` | A resubscribe clears complaints and hard bounces | Email resumes to people who complained, against the contract's permanent rule |
| 9 | `time.js` | A reason is still active at exactly `expires_at` | Suppression lasts one instant past the half-open window |

The reference fix in [`solution/fixed/src/`](solution/fixed/src/) changes these five files and nothing else.

## 4. Verification

The verifier runs the real CLI on event streams built for each rule and compares the report field by field. There are 14 tests, covering expiry boundaries, resubscribe scope, out-of-order events, duplicates (including a future duplicate that reserves its ID), warning shapes and details, email normalisation, report ordering and summary counts, and same-scope replacement. The reward is 1 only if all 14 pass.

We ran the task with Harbor on 2 December 2026, in a clean container built from its own Dockerfile:

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/test-matrix-dark.svg">
  <img src="assets/test-matrix-light.svg" width="860" alt="The 14 verifier tests. Shipped code: 4 of 14 pass (list-scoped unsubscribe, duplicate event IDs, report schema and sorting, validation warning codes), reward 0. Reference fix: 14 of 14 pass, reward 1.">
</picture>
</p>

<p align="center"><b>Figure 2.</b> The 14 verifier tests on the shipped code (the no-op agent) and with the reference fix (the oracle).</p>

| Agent | What it runs | Tests passed | Reward | Result |
| --- | --- | :-: | :-: | :-: |
| `oracle` | The reference fix | 14 / 14 | 1 | ✅ |
| `nop` | The shipped code, unchanged | 4 / 14 | 0 | ✅ |

The shipped code still passes four tests: list-scoped unsubscribes, duplicate event IDs, the report schema and ordering, and validation warning codes. The other ten fail until their defects are fixed.

### Difficulty calibration

As recorded in [`task.toml`](task.toml): an expert estimate of 90 minutes and a junior estimate of 180 minutes, with measured accuracies of 1.0 for GPT-5.5 and 0.6 for Claude Opus 4.8. We did not re-measure these.

<details>
<summary><b>Reproduce</b></summary>

```bash
harbor run -p tbench-sample-2 -a oracle    # reference fix: all 14 tests pass
harbor run -p tbench-sample-2 -a nop       # shipped code: reward 0
```

Or run the planner directly inside the container:

```bash
node /app/bin/suppression-cli.js --events /app/fixtures/basic.jsonl \
  --as-of 2026-06-01T00:00:00Z --out /tmp/report.json
```

</details>

## 5. Repository layout

```
tbench-sample-2/
├── instruction.md                 Brief given to the agent
├── task.toml                      Metadata, difficulty calibration, resources (no internet)
├── environment/                   Copied to /app in the container
│   ├── Dockerfile                 Node.js 22, Python + pytest, tmux, asciinema
│   ├── bin/suppression-cli.js     CLI entry point
│   ├── src/                       The planner: 17 modules, 9 planted defects
│   ├── docs/                      The suppression contract and notes
│   ├── config/  data/  fixtures/  Defaults, lists, sample events
│   └── scripts/smoke-check.js     Load check
├── solution/
│   ├── solve.sh                   Copies the fixed files into /app
│   └── fixed/src/                 Reference versions of the 5 repaired modules
├── tests/                         Verifier: test.sh + test_outputs.py (14 tests)
└── assets/                        Figures for this page (light and dark)
```

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
