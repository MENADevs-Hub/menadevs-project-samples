<div align="center">

# Code Corpus Project

### Five standalone repositories in Python and Node.js, built to production conventions

**Documented. Tested. CI-ready.**

**MENADevs** · Code Samples · December 2026

[Overview](#overview) · [The samples](#1-the-samples) · [Engineering standards](#2-engineering-standards) · [Verification](#3-verification) · [Layout](#4-repository-layout)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>5</h1><b>repositories</b><br><sub>standalone and self-contained</sub></td>
    <td align="center" width="220"><h1>2</h1><b>languages</b><br><sub>Python and Node.js</sub></td>
    <td align="center" width="220"><h1>177</h1><b>tests passing</b><br><sub>across all five samples</sub></td>
    <td align="center" width="220"><h1>5 / 5</h1><b>lint-clean</b><br><sub>ruff and ESLint</sub></td>
  </tr>
</table>

## Overview

The corpus contains five independent repositories: a configuration-driven data pipeline and four command-line tools. Each one is a complete project in its own right, with packaging, a documented command-line interface, an automated test suite, linting, a GitHub Actions pipeline, and contributor documentation.

Together they show how we structure, test, and document software across two ecosystems. Every sample was re-verified for this page in a clean environment: all 177 tests pass and every linter reports zero issues (see [Verification](#3-verification)).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/verification-dark.svg">
  <img src="assets/verification-light.svg" width="860" alt="Tests passed and lint status per sample. customer-data-cleaning-pipeline 49 of 49, ruff clean. node-todo-cli 48 of 48, eslint clean. node-dir-tree 40 of 40, eslint clean. py-md-toc 22 of 22, ruff clean. inkwell-cli-notes 18 of 18, ruff clean. Total 177 passed, 5 of 5 clean.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> Test and lint results for each sample, run in clean containers on 1 December 2026.</p>

---

## 1. The samples

| Sample | Stack | What it does | Tests |
| --- | --- | --- | :-: |
| [**customer-data-cleaning-pipeline**](customer-data-cleaning-pipeline-main/) | Python 3.11+ · PyYAML | Cleans raw customer CSV exports through a configurable load → normalize → validate → deduplicate → report pipeline | 49 |
| [**inkwell-cli-notes**](inkwell-cli-notes-main/) | Python 3.12+ · Typer · Pydantic · Rich | Local-first Markdown notes manager with search, export, and a self-healing index | 18 |
| [**py-md-toc**](py-md-toc-main/) | Python 3.12+ · Typer | Generates and maintains a table of contents from Markdown headings | 22 |
| [**node-dir-tree**](node-dir-tree-main/) | Node.js 18+ · Commander | Prints directory trees and summaries with depth limits, ignore patterns, and JSON output | 40 |
| [**node-todo-cli**](node-todo-cli-main/) | Node.js 18+ · Commander | Task manager with projects, tags, priorities, due dates, and JSON/CSV export | 48 |

### Customer data cleaning pipeline

A configuration-driven pipeline that turns messy customer exports into a clean, validated dataset, together with an auditable report of everything it rejected and why.

- **Five-stage pipeline:** load → normalize → validate → deduplicate → report, with each stage in its own module.
- **Declarative configuration:** the schema, validation rules (required, email, phone, regex, range, enum), and deduplication settings live in YAML.
- **Fuzzy deduplication:** similarity-based matching with a configurable threshold and blocking key.
- **Auditable output:** `cleaned.csv`, `rejected.csv`, `duplicates.csv`, and a `report.json` data-quality summary.

<details>
<summary><b>Quick start</b></summary>

```bash
cd customer-data-cleaning-pipeline-main
pip install -e ".[dev]"
python -m pipeline.cli --input data/raw/customers_raw.csv --output data/output --config config
pytest
```

</details>

### Inkwell CLI notes

A local-first command-line notes manager. Notes are plain Markdown files on disk, so they stay scriptable, portable, and easy to recover.

- **Twelve commands:** `init`, `new`, `list`, `search`, `show`, `edit`, `archive`, `restore`, `delete`, `export`, `status`, and `doctor`.
- **Rebuildable local index:** `doctor` validates storage health and can rebuild the index from the note files.
- **Typed and validated:** Pydantic models, mypy type checking, and a buildable package.
- **No hidden services:** everything runs locally. Notes open in `$EDITOR` for editing.

<details>
<summary><b>Quick start</b></summary>

```bash
cd inkwell-cli-notes-main
uv sync --dev
uv run inkwell --help
uv run inkwell search "project launch"
uv run inkwell doctor --rebuild-index
uv run pytest
```

</details>

### py-md-toc

A command-line tool that generates a table of contents from Markdown headings and keeps it up to date inside the document.

- **Robust parsing:** skips fenced code blocks, generates GitHub-style anchors, and de-duplicates repeated headings.
- **Managed blocks:** `--in-place` rewrites only the content between `<!-- py-md-toc:start -->` and `<!-- py-md-toc:end -->`.
- **CI-friendly:** `--check` exits with a non-zero status when the table of contents is stale.
- **Flexible output:** print to stdout, or write to a separate file with `--output`.

<details>
<summary><b>Quick start</b></summary>

```bash
cd py-md-toc-main
python -m pip install -r requirements.txt
py-md-toc README.md                    # print the generated TOC
py-md-toc README.md --output toc.md    # write it to a file
python -m pytest
```

</details>

### node-dir-tree

A command-line tool that prints a visual directory tree, or a summary of file and directory counts.

- **Two commands:** `tree` and `summary`.
- **Fine-grained control:** depth limiting, repeatable glob ignore patterns, hidden-file toggle, and per-entry sizes.
- **Machine-readable output:** `--format json` for scripting.
- **Defined behaviour:** symlink detection, permission-error handling, and documented exit codes.

<details>
<summary><b>Quick start</b></summary>

```bash
cd node-dir-tree-main
npm install && npm link
dirtree tree . --depth 2 --ignore node_modules
dirtree summary . --format json --ignore node_modules
npm test
```

</details>

### node-todo-cli

A command-line task manager that stores tasks in a local JSON file.

- **Six commands:** `add`, `list`, `done`, `delete`, `export`, and `stats`.
- **Rich task model:** projects, repeatable tags, priority levels, and due dates.
- **Multi-axis filtering:** by status, project, priority, or tag, plus an overdue view.
- **Portable data:** JSON and CSV export.

<details>
<summary><b>Quick start</b></summary>

```bash
cd node-todo-cli-main
npm install && npm link
todo add "Prepare release notes" --project work --priority high --due 2026-12-15 --tag docs
todo list --project work --priority high
npm test
```

</details>

## 2. Engineering standards

The samples share one set of conventions, so a reviewer can move between them without relearning the setup.

| Standard | Data pipeline | Inkwell | py-md-toc | dir-tree | todo-cli |
| --- | :-: | :-: | :-: | :-: | :-: |
| Packaged console command | `pipeline` | `inkwell` | `py-md-toc` | `dirtree` | `todo` |
| Automated tests | pytest | pytest | pytest | Jest | Jest |
| Linter | ruff | ruff | ruff | ESLint | ESLint |
| Pre-commit hooks | ✅ | ✅ | ✅ | — | — |
| CI: secret scan, lint, test | ✅ | ✅ | ✅ | ✅ | ✅ |
| CI: release check | build | build | build | smoke test | smoke test |
| README, CONTRIBUTING, MIT license | ✅ | ✅ | ✅ | ✅ | ✅ |
| EditorConfig | ✅ | ✅ | ✅ | ✅ | ✅ |

Every repository runs the same GitHub Actions pipeline:

1. **Secret scanning** on pushes and pull requests.
2. **Linting** with ruff or ESLint.
3. **The full test suite.**
4. **A release check:** the Python samples build a distributable package, and the Node.js samples smoke-test the CLI entry point (`--help` and `--version`).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/code-vs-tests-dark.svg">
  <img src="assets/code-vs-tests-light.svg" width="860" alt="Source and test lines per sample. customer-data-cleaning-pipeline 789 source, 481 test. node-todo-cli 630 and 385. node-dir-tree 447 and 378. py-md-toc 453 and 352. inkwell-cli-notes 1,675 and 439. Total 3,994 source lines and 2,035 test lines.">
</picture>
</p>

<p align="center"><b>Figure 2.</b> Source and test lines per sample (physical lines in <code>src/</code> and <code>tests/</code>). Across the corpus there is about one line of test code for every two lines of source.</p>

## 3. Verification

Each sample was checked out unchanged and run in a clean container with the same commands its CI pipeline uses.

| Sample | Environment | Lint | Tests | Result |
| --- | --- | --- | --- | :-: |
| customer-data-cleaning-pipeline | `python:3.11-slim` | `ruff check .` · clean | `pytest` · 49 passed | ✅ |
| inkwell-cli-notes | `python:3.12-slim` | `ruff check .` · clean | `pytest` · 18 passed | ✅ |
| py-md-toc | `python:3.12-slim` | `ruff check .` · clean | `pytest` · 22 passed | ✅ |
| node-dir-tree | `node:20-slim` | `npm run lint` · clean | `jest` · 40 passed | ✅ |
| node-todo-cli | `node:20-slim` | `npm run lint` · clean | `jest` · 48 passed | ✅ |

Verified on 1 December 2026, and every **Quick start** above was run as written in the same environments. Each repository's own README documents its full command set.

## 4. Repository layout

```
code-corpus-project/
├── customer-data-cleaning-pipeline-main/   Python data pipeline
│   ├── config/                             Schema, validation rules, pipeline settings (YAML)
│   ├── data/                               Sample raw and small CSV inputs
│   ├── src/pipeline/                       Loader, normalizers, validators, deduplicator, reporter
│   └── tests/                              pytest suite
├── inkwell-cli-notes-main/                 Python notes CLI (src/inkwell_cli_notes, tests)
├── py-md-toc-main/                         Python TOC CLI (src/py_md_toc, tests)
├── node-dir-tree-main/                     Node.js directory-tree CLI (src, tests, examples)
├── node-todo-cli-main/                     Node.js todo CLI (src, tests, examples)
└── assets/                                 Figures for this page (light and dark)
```

Each sample keeps its own README, tests, dependency metadata, CI workflow, and supporting configuration, and can be cloned and used on its own.

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
