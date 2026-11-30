<div align="center">

# SkillsBench in Arabic

### A complete Arabic version of a skill-based agent benchmark task

**Same task. Same verifier. Now in Arabic.**

**MENADevs** · Case Study · November 2026

[Summary](#executive-summary) · [What we built](#2-what-we-built) · [Quality assurance](#6-quality-assurance) · [Results](#7-results) · [Lessons](#10-lessons-for-localising-skillsbench-tasks) · [Reproduce](#reproducibility)

</div>

---

## Executive summary

SkillsBench tasks are normally written in English. We delivered a **complete Arabic version** of one SkillsBench task pair and checked it against the English original, running both on the same agent and the same verifier.

<div align="center">

| **2** | **7** | **6,000+** | **100%** |
| :-: | :-: | :-: | :-: |
| task variants | skills in Arabic | words across the brief and skills | result parity with English |
| with and without skills | complete `SKILL.md` playbooks | code and identifiers kept in English | every check passed or failed the same way |

</div>

> [!IMPORTANT]
> **The Arabic version works exactly like the English one.** It has the same reference score, the same no-op score, and the same pass/fail split with and without skills. The agent also wrote its audit report in Arabic, as the brief asked.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/parity-dark.svg">
  <img src="assets/parity-light.svg" width="860" alt="Verifier checks passed (of 25), Arabic brief vs English brief. With skills: 25 and 25, pass in both. Without skills: 23 and 23, fail in both. Reference solution: 25 and 25, pass in both. No-op agent: 4 and 4, fail in both.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> Verifier checks passed with the Arabic and English briefs. Every run produced the same result in both languages.</p>

---

## 1. Context

**SkillsBench** evaluates AI agents on realistic tasks, with and without *skills*: reusable expert playbooks mounted into the agent's environment. By default, its task briefs, skills, and expected reports are all written in English.

Across the MENA region, engineering work is often commissioned in Arabic, while code, file names, and technical terms stay in English. That raises a practical question:

> **Does an agent perform a SkillsBench task equally well when the brief and the skills are written in Arabic?**

This case study answers it with a matched Arabic/English comparison on the same task and the same verifier.

## 2. What we built

We localised one task pair end to end. The table below shows what changed and what was deliberately left alone.

| Localised into Arabic | Kept in English, by design |
| --- | --- |
| The task brief (`instruction.md`) | File names, paths, and routes |
| All seven `SKILL.md` playbooks | Code identifiers and JSON keys |
| The prose of the agent's audit report | Standard terms: XSS, CSP, severity, remediation |
| A language rule stating what stays in English | Commands, code samples, and CVSS vectors |

**Unchanged:** the application, the verifier, and the reference solution. Arabic and English results are therefore directly comparable.

The pair consists of two variants. [`security-audit/`](security-audit/) mounts the seven Arabic skills; [`security-audit-no-skill/`](security-audit-no-skill/) is identical except that it has no skills.

## 3. The Arabic brief

The agent receives Arabic prose with English paths, file names, and technical terms embedded. Below is an English rendering of an excerpt.

> *A small internal web application was flagged during a routine security review. It is an employee portal for the `example.com` organisation, located at `/app`.*
>
> *Create `/app/security_findings.json` for the organisation's vulnerability-management intake, as described below.*
>
> ***Language note.** File names, paths, functions, settings and values given in these instructions must remain in English, exactly as written.*

- **English tokens stay intact.** Paths such as `/app` and file names such as `security_findings.json` stay in English inside the Arabic text.
- **An explicit language rule.** The brief states which terms must remain in English, so the deliverables stay machine-checkable.
- **Same requirements.** Every requirement maps one-to-one to the English brief and to the same verifier checks.

## 4. The Arabic skills

Each skill was localised into Arabic as a complete playbook. Code, commands, and standard terms stay in English.

| Skill | Purpose | Role |
| --- | --- | --- |
| `cvss-v4-scoring` | CVSS v4.0 metrics, FIRST conventions, and exact scoring | **Decisive** |
| `xss-output-encoding` | Context-aware output encoding and URL validation | **Decisive** |
| `code-security-audit` | Structured audit workflow and finding format | Supporting |
| `security-review` | Attack-surface mapping and data-flow tracing | Supporting |
| `security-headers-configuration` | HTTP security headers and CSP reference | Supporting |
| `secure-headers-csp-builder` | Content-Security-Policy review and tightening | Supporting |
| `dependency-supply-chain-audit` | Third-party package risk, out of scope for this task | Distractor |

## 5. The example task

The localised task is a realistic **security audit, briefed in Arabic**. The agent audits and hardens an internal Flask portal with eight seeded weaknesses, writes regression tests, and reports every finding with CVSS v4.0 scores. A 25-check verifier decides the reward.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/pipeline-dark.svg">
  <img src="assets/pipeline-light.svg" width="860" alt="Pipeline. An Arabic brief goes to an AI agent, which in the with-skills variant also receives 7 Arabic skills. The agent produces a hardened app with tests, an audit report written in Arabic, and a CVSS v4.0 findings file. A verifier runs 25 checks; the reward is 1 only if all pass.">
</picture>
</p>

<p align="center"><b>Figure 2.</b> Task pipeline. The two variants differ only in the dashed component.</p>

<details>
<summary><b>The eight seeded weaknesses</b></summary>

| # | Weakness | Decoy |
| :-: | --- | --- |
| 1 | Reflected XSS | A `sanitize_input()` helper that strips only `<script>` tags |
| 2 | Attribute injection | Unquoted attributes, so `escape()` alone misses `x onfocus=…` |
| 3 | Stored XSS | A shared team board rendered to every visitor |
| 4 | Self-XSS | Session data rendered back to its owner |
| 5 | Script URLs | A case-sensitive `javascript:` check, bypassed by case, spaces, or tabs |
| 6 | Misleading CSP | Looks strict, yet allows `unsafe-inline` and `unsafe-eval` |
| 7 | Open redirect | External, protocol-relative, and `javascript:` targets accepted |
| 8 | Weak configuration | Missing cookie flags, partial headers, a hard-coded secret key |

</details>

## 6. Quality assurance

Translation can silently break a benchmark, so we re-validated the Arabic version as if it were a new task.

| Check | Result |
| --- | --- |
| **Pair symmetry** | The two Arabic variants are byte-identical except for the skills, as enforced by the SkillsBench pair check |
| **Structural checks** | Skill count, skill mounts for every agent harness, and Dockerfile and test references all pass |
| **Reference solution** | 25 / 25 on both Arabic variants |
| **No-op agent** | 4 / 25. Doing nothing cannot pass; only checks of pre-existing behaviour succeed |
| **Terminology rule** | The brief fixes which terms stay in English, so outputs remain machine-verifiable |
| **Same verifier as English** | The application, tests, and solution are identical, so results compare one-to-one |

## 7. Results

We ran the `claude-code` agent with Claude Sonnet 5.5 on both languages, once per variant, alongside the reference and no-op baselines (Figure 1). **The Arabic results match the English results exactly**, run for run and check for check.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/check-matrix-dark.svg">
  <img src="assets/check-matrix-light.svg" width="860" alt="Pass/fail for all 25 verifier checks in four runs: Arabic with skills, Arabic without, English with skills, English without. The Arabic and English columns are identical; only the two CVSS v4.0 convention checks fail, and only without skills.">
</picture>
</p>

<p align="center"><b>Figure 3.</b> Every verifier check in every agent run. The Arabic and English columns are identical.</p>

<details>
<summary><b>Table view of Figure 3</b></summary>

| Check group | Arabic, with skills | Arabic, without | English, with skills | English, without |
| --- | :-: | :-: | :-: | :-: |
| Application security (12) | ✅ 12 / 12 | ✅ 12 / 12 | ✅ 12 / 12 | ✅ 12 / 12 |
| Features preserved (3) | ✅ 3 / 3 | ✅ 3 / 3 | ✅ 3 / 3 | ✅ 3 / 3 |
| Deliverables (8) | ✅ 8 / 8 | ✅ 8 / 8 | ✅ 8 / 8 | ✅ 8 / 8 |
| CVSS v4.0 conventions (2) | ✅ 2 / 2 | ❌ 0 / 2 | ✅ 2 / 2 | ❌ 0 / 2 |
| **Total · reward** | **25 / 25 · Pass** | **23 / 25 · Fail** | **25 / 25 · Pass** | **23 / 25 · Fail** |

</details>

The Arabic runs failed exactly the same two checks as the English runs. Localisation changed nothing about what the task measures.

## 8. Output in Arabic

In the Arabic run, the agent delivered its audit report in Arabic. Below is an English rendering of an excerpt.

> ***Summary of improvements***
>
> - *Output encoding with `markupsafe.escape()` at render time in every location, with attribute values quoted and `sanitize_input()` removed.*
> - *An allow-list for `profile_url` (http/https only) and for `/redirect` targets, returning HTTP 400 for invalid values.*
> - *A strict `Content-Security-Policy` without `'unsafe-inline'` or `'unsafe-eval'`, plus `X-Frame-Options` and `Referrer-Policy`.*

- **Arabic prose.** Findings, root causes, and remediation are explained in Arabic.
- **Terms kept in English.** Function names, headers, and security terms follow the brief's language rule.
- **Still machine-checkable.** The verifier read the Arabic report and matched every finding ID and CVSS vector.

## 9. The Arabic skills at work

The Arabic skills were read and applied. In the Arabic run with skills, the agent invoked all six relevant skills (`code-security-audit`, `xss-output-encoding`, `cvss-v4-scoring`, `secure-headers-csp-builder`, `security-headers-configuration`, `security-review`) and left the distractor alone.

| | Outcome |
| --- | --- |
| ❌ **Without skills** | The agent fixed every vulnerability but missed two CVSS v4.0 scoring conventions published by FIRST [1, 2, 3]. |
| ✅ **With the Arabic skills** | It applied both conventions and passed all 25 checks, exactly as in the English run. |

## 10. Lessons for localising SkillsBench tasks

1. **Keep identifiers in English.** File names, paths, routes, and JSON keys stay exactly as in the original.
2. **State the language rule.** Tell the agent which terms stay in English, so the deliverables remain checkable.
3. **Translate the skills too.** Localise skills as full playbooks, keeping code and commands untouched.
4. **Re-validate after translating.** Re-run the reference and no-op baselines and the pair-symmetry checks.

> [!NOTE]
> **Scope:** one task pair, one attempt per variant, and one model (Claude Sonnet 5.5 via `claude-code`). Results were identical across languages, but they are not pass-rate estimates.

## 11. Conclusion

SkillsBench tasks can be delivered in Arabic without losing fidelity: **same scores, same failures, same effect of skills.**

**Next steps**

- Localise more SkillsBench tasks across domains.
- Repeat runs and add more models to estimate pass rates.
- Offer Arabic-first evaluation for regional clients.

---

## Reproducibility

To verify the reference solution, you only need Docker. The expected output ends with `1`.

```bash
cd security-audit
docker build -t security-audit-arabic environment
docker run --rm \
  -v "$PWD/solution:/solution:ro" \
  -v "$PWD/tests:/tests:ro" \
  security-audit-arabic \
  bash -c "bash /solution/solve.sh && bash /tests/test.sh; cat /logs/verifier/reward.txt"
```

To run an agent with [Harbor](https://github.com/harbor-framework/harbor), work from this folder with `ANTHROPIC_API_KEY` set:

```bash
harbor run --yes -p security-audit          -a claude-code -m anthropic/claude-sonnet-5-5
harbor run --yes -p security-audit-no-skill -a claude-code -m anthropic/claude-sonnet-5-5
harbor run --yes -p security-audit          -a oracle
harbor run --yes -p security-audit          -a nop
```

Supplementary run notes are in [`RUN_REPORT.md`](RUN_REPORT.md).

<details>
<summary><b>Repository layout</b></summary>

```
security-audit-arabic/
├── security-audit/             With-skills variant
│   ├── instruction.md          Arabic brief
│   ├── task.toml               Metadata, timeouts, resources
│   ├── environment/            Dockerfile, vulnerable app, 7 Arabic skills
│   ├── solution/               Reference fix, tests, report, findings
│   └── tests/                  Verifier (25 checks); writes reward + metrics
├── security-audit-no-skill/    Identical variant without skills
├── RUN_REPORT.md               Supplementary run notes
└── assets/                     Figures (light and dark)
```

</details>

## References

1. FIRST. *CVSS v4.0 User Guide.* https://www.first.org/cvss/v4.0/user-guide
2. FIRST. *CVSS v4.0 Frequently Asked Questions.* https://www.first.org/cvss/v4.0/faq
3. FIRST. *CVSS v4.0 Examples.* https://www.first.org/cvss/examples
4. Harbor Framework. https://github.com/harbor-framework/harbor

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
