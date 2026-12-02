<div align="center">

# Ultra-Long-Horizon Task: toydb SQL Engine

### Rebuild the SQL engine of a distributed database in Rust, starting from stubs

**Ten source files. Twelve test categories. Up to five hours of autonomous work.**

**MENADevs** · Long-Horizon Tasks · December 2026

[Overview](#overview) · [The task](#1-the-task) · [Environment design](#2-environment-design) · [Scoring](#3-scoring) · [Recorded runs](#4-recorded-runs) · [Verification](#5-verification) · [Layout](#6-repository-layout)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>10</h1><b>files to implement</b><br><sub>lexer to execution engine</sub></td>
    <td align="center" width="220"><h1>12</h1><b>test categories</b><br><sub>exact goldenscript parity</sub></td>
    <td align="center" width="220"><h1>5 h</h1><b>agent time budget</b><br><sub>4 CPUs, 16 GB of memory</sub></td>
    <td align="center" width="220"><h1>1 / 12</h1><b>best recorded score</b><br><sub>14 runs, open-weight models</sub></td>
  </tr>
</table>

## Overview

[toydb](https://github.com/erikgrinaker/toydb) is a distributed SQL database written in Rust, with Raft consensus, MVCC transactions, pluggable storage, and a full SQL engine. In this task the storage, transaction, and consensus layers are left intact, and every method body in the SQL engine is replaced with `todo!()`. The skeleton compiles, but every SQL test fails.

An AI agent must rebuild the SQL engine: the lexer, parser, planner, optimizer, executor, joins, aggregation, sessions, and the bridge to storage. It must match the project's goldenscript test outputs exactly. Two aggregates that do not exist in upstream toydb, `MEDIAN` and `STRING_AGG`, are added on top, so the agent cannot succeed by recalling the published code alone.

This is a long-horizon task. It needs thousands of lines of coherent Rust across ten interdependent files, guided by the type signatures and architecture documents, over a session of several hours.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture-dark.svg">
  <img src="assets/architecture-light.svg" width="860" alt="toydb architecture. The SQL engine is stubbed: Parse (lexer.rs, parser.rs), Plan (planner.rs, plan.rs, optimizer.rs), Execute (executor.rs, join.rs, aggregator.rs), Serve (session.rs, local.rs). Provided and working: MVCC transactions, the storage engine and Raft consensus.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> What the agent must rebuild (top) and what it builds on (bottom).</p>

---

## 1. The task

> *Implement the SQL query engine for toydb, a distributed SQL database built in Rust. Your implementation must pass all goldenscript tests with exact output parity.*
>
> From [`instruction.md`](sql-engine/instruction.md)

| File | Responsibility |
| --- | --- |
| `src/sql/parser/lexer.rs` | SQL tokenizer |
| `src/sql/parser/parser.rs` | SQL parser, producing the abstract syntax tree |
| `src/sql/planner/planner.rs` | Query planner |
| `src/sql/planner/plan.rs` | Plan nodes and execution dispatch |
| `src/sql/planner/optimizer.rs` | Query optimizations: filter pushdown, index lookups, hash joins |
| `src/sql/execution/executor.rs` | Query executor |
| `src/sql/execution/session.rs` | Session and transaction management |
| `src/sql/execution/aggregator.rs` | Aggregate functions, including the new `MEDIAN` and `STRING_AGG` |
| `src/sql/execution/join.rs` | Join implementations |
| `src/sql/engine/local.rs` | Local engine bridging SQL to storage |

**Rules:** only these ten files may change. Type names, trait definitions, and public signatures are fixed, and private helpers may be added. The agent can study the existing types, abstract syntax tree, engine traits, storage layer, and the project's architecture documents.

**Environment:** the Rust toolchain on Debian, 4 CPUs, 16 GB of memory, a 5-hour agent timeout, and a 10-minute verifier. The task is rated hard.

## 2. Environment design

The [Dockerfile](sql-engine/environment/Dockerfile) builds the environment in phases, so the agent starts from a verified skeleton and the container holds no readable copy of the answer:

1. **Clone and prove the reference.** It clones toydb at a pinned commit with the full implementation, builds it, and runs the whole test suite.
2. **Raise the difficulty.** [`patch_main.py`](sql-engine/environment/patch_main.py) adds `MEDIAN` and `STRING_AGG` to the reference implementation, with new tests, and the suite is run again.
3. **Seal the answer.** The reference SQL files and every test script are archived into an encrypted file, and the plaintext is deleted.
4. **Switch to the skeleton.** It checks out a pinned commit where the ten files are stubs, and [`patch_skeleton.py`](sql-engine/environment/patch_skeleton.py) adds the new aggregate variants without implementations.
5. **Remove escape routes.** The `.git` directory is deleted, so the agent cannot check out the reference, and build artefacts are cleared.

At verification time, [`test.sh`](sql-engine/tests/test.sh) restores the original test scripts from the sealed archive before building, so any edit the agent makes to the tests has no effect.

## 3. Scoring

The project is rebuilt from scratch, and [`test_sql.py`](sql-engine/tests/test_sql.py) runs twelve categories of tests. The score is the fraction of categories that pass. A build that fails scores 0.

| # | Category | Component under test |
| :-: | --- | --- |
| 1 | `compiles` | The whole engine compiles (`cargo check`) |
| 2 | `expressions` | Lexer and parser: literals, operators, precedence, functions |
| 3 | `schema` | `CREATE` and `DROP TABLE`, keys, constraints, indexes, defaults |
| 4 | `writes` | `INSERT`, `UPDATE`, and `DELETE` with constraint and index maintenance |
| 5 | `queries_core` | `SELECT`, `WHERE`, `ORDER BY`, `LIMIT`, and `OFFSET` |
| 6 | `joins` | Inner, outer, and cross joins |
| 7 | `aggregates` | `COUNT`, `SUM`, `AVG`, `MIN`, and `MAX` with `GROUP BY` and `HAVING` |
| 8 | `optimizers` | Filter pushdown, index lookup, and hash join, with output identical to the unoptimized plan |
| 9 | `transactions` | `BEGIN`, `COMMIT`, `ROLLBACK`, and isolation |
| 10 | `median` | The new `MEDIAN` aggregate |
| 11 | `string_agg` | The new `STRING_AGG` aggregate |
| 12 | `integration` | End-to-end integration tests |

## 4. Recorded runs

Fourteen runs were recorded with Harbor between 21 and 23 March 2026. All used the OpenHands agent with open-weight models.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/runs-dark.svg">
  <img src="assets/runs-light.svg" width="860" alt="Fourteen recorded runs. Eight runs with Qwen3.5 35B and 122B worked for 14 to 242 minutes and failed to build, score 0. Six runs with gpt-oss 120B, Nemotron 3 Super 120B, Nemotron 3 Nano 30B, Nemotron Cascade 2 30B (twice) and OpenHands LM stopped after 0.4 to 13 minutes with a compiling build and passed only the compilation category, score 1/12.">
</picture>
</p>

<p align="center"><b>Figure 2.</b> The fourteen recorded runs: agent time and outcome.</p>

- **No run passed a functional category.** The best score was 1 of 12, for compilation alone.
- **Eight runs, all with Qwen3.5 models, worked for 14 minutes to 4 hours and left code that did not compile.** Their partial implementations stopped on Rust type errors (mismatched types, unresolved modules, and missing methods), so they scored 0.
- **Six runs stopped after 0.4 to 13.1 minutes** with the build intact and no functional category passing, so they scored 1/12, the same as the untouched skeleton (see [Verification](#5-verification)).

The task sits well beyond what these models could complete. It needs sustained, coordinated changes across a large codebase in a strictly typed language, and the results separate agents that can keep a multi-file build compiling over a long session from those that cannot. The Harbor configuration file [`harbor-sql-engine-codexx.json`](harbor-sql-engine-codexx.json) describes a further setup, the Codex agent with gpt-oss 120B. No run with that configuration is included.

## 5. Verification

We re-ran the task with Harbor on 2 December 2026. The image was built from its own Dockerfile, cloning toydb at the two pinned commits, which are still available. The reference must score in full, and the no-op agent must score no more than the untouched skeleton.

| Agent | What it runs | Categories passed | Score | Result |
| --- | --- | :-: | :-: | :-: |
| `oracle` | The sealed reference implementation | 12 / 12 | 1.00 | ✅ |
| `nop` | The untouched skeleton | 1 / 12 (`compiles`) | 0.08 | ✅ |

The skeleton compiles by design, so doing nothing scores 1/12. The six recorded runs that scored 1/12 therefore did no better than leaving the skeleton untouched.

<details>
<summary><b>Reproduce</b></summary>

```bash
harbor run -p sql-engine -a oracle    # reference: 12 / 12
harbor run -p sql-engine -a nop       # skeleton: 1 / 12
```

Building the image needs network access to clone toydb. The first run took about 25 minutes on 8 CPUs, most of it compiling toydb.

</details>

## 6. Repository layout

```
ultra-long-horizon-sample-work/
├── sql-engine/                       The task
│   ├── instruction.md                Brief, interfaces, and testing guide
│   ├── task.toml                     Timeouts and resources
│   ├── STUBBING_INSTRUCTIONS.md      How the skeleton was produced from the reference
│   ├── environment/
│   │   ├── Dockerfile                Phased build: reference → patch → seal → skeleton
│   │   ├── patch_main.py             Adds MEDIAN and STRING_AGG to the reference
│   │   └── patch_skeleton.py         Adds their enum variants to the skeleton
│   ├── solution/solve.sh             Restores the sealed reference implementation
│   └── tests/                        test.sh, test_sql.py (12 categories), compute_reward.py
├── jobs/                             14 recorded Harbor runs: agent trajectories, build and test logs
├── harbor-sql-engine-codexx.json     A Harbor run configuration (Codex agent, gpt-oss 120B)
└── assets/                           Figures for this page (light and dark)
```

toydb is developed by Erik Grinaker and released under the Apache 2.0 licence.

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
