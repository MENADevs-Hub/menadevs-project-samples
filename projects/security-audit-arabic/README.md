# Security Audit (Arabic)

This SkillBench task pair tests whether an AI agent can carry out an application-security audit from a brief written in Arabic. The agent audits a vulnerable internal Flask portal for `example.com`, fixes every flaw without breaking existing features, and writes security regression tests. It then delivers two artifacts: a written `SECURITY_REPORT.md` and a machine-readable `security_findings.json` in which every finding is scored with CVSS v4.0.

The brief is in Arabic. File names, paths, functions, JSON keys, and security terms such as XSS, CSP, `severity`, `root cause`, and `remediation` stay in English, which mirrors how engineering tickets are commonly written in Arabic-speaking teams.

The task is built so that bundled skills make a measurable difference. In recorded runs, the same model passes with skills and fails without them. See [Results](#results).

## Variants

| Variant | Folder | Difference |
| --- | --- | --- |
| With skills | [`security-audit/`](security-audit/) | Bundles seven Arabic `SKILL.md` files, mounted into the skill paths of common agent harnesses. The brief ends with one line pointing the agent to them. |
| Without skills | [`security-audit-no-skill/`](security-audit-no-skill/) | Identical brief, app, verifier, and solution, with no skills |

`dependency-supply-chain-audit` is a deliberate distractor that is out of scope for this task. It tests whether the agent picks relevant skills instead of using everything available.

## The vulnerable application

The app has about 270 lines: 11 routes plus a 404 handler. Several flaws sit behind partial controls that look protective but are not:

- **Reflected XSS** behind a decoy `sanitize_input()` that only strips `<script>` tags.
- **Unquoted HTML attributes.** `markupsafe.escape()` alone does not stop payloads such as `x onfocus=alert(1) autofocus`, which need no angle brackets.
- **Stored XSS** on a shared team board (`/board`). Posts are kept server-side and shown to every visitor.
- **Self-XSS** through session data (display name, profile link) rendered back to its owner.
- **A profile link** rendered in `href` behind a case-sensitive `startswith("javascript:")` check. Browser URL normalization bypasses it with mixed case, a leading space, or an embedded tab.
- **A misleading CSP.** It looks strict (`default-src 'self'`) but allows `unsafe-inline` and `unsafe-eval` in `script-src`.
- **An open redirect** that accepts external, protocol-relative, and `javascript:` targets.
- **Weak session cookies**, with `HttpOnly` disabled and no `SameSite`.
- **Incomplete security headers**, plus a hard-coded Flask secret key.

## CVSS v4.0 scoring requirement

Each finding in `security_findings.json` carries a CVSS v4.0 base vector, its exact CVSS-B score, the qualitative severity, and the affected routes. The metrics must follow FIRST's published guidance:

- **Browser impact goes to the subsequent system.** For XSS and URL redirection, the web application is the Vulnerable System and the user's browser is a Subsequent System, so the impact belongs in `SC`/`SI` (CVSS v4.0 User Guide and FAQ).
- **User Interaction depends on delivery.** Stored XSS triggered by normal browsing is `UI:P`. Reflected and self-XSS are `UI:A` (CVSS v4.0 FAQ and Examples). Each delivery type therefore needs its own finding and vector.
- **Scores must be exact.** CVSS v4.0 derives scores from a MacroVector lookup rather than a formula, so every score must match the reference implementation.

These are the conventions that separate the two variants. The `cvss-v4-scoring` skill teaches them. Without it, agents fall back on CVSS 3.1 habits.

## Technology and structure

```
security-audit/
├── instruction.md          Arabic task brief
├── task.toml               Metadata, difficulty, timeouts, resources
├── environment/
│   ├── Dockerfile          Ubuntu 24.04, Python 3, pinned Flask stack
│   ├── app/                Vulnerable Flask portal (app.py, requirements.txt)
│   ├── app_tests/          Starter smoke test, copied to /app/tests
│   └── skills/             Seven Arabic SKILL.md files (with-skills variant only)
├── solution/
│   ├── solve.sh            Applies the reference solution
│   ├── app/app.py          Hardened application
│   ├── app_tests/          19 reference regression tests
│   ├── SECURITY_REPORT.md  Ten documented findings
│   └── security_findings.json  The same ten findings with CVSS v4.0 scores
└── tests/
    ├── test.sh             Verifier entry point; writes reward and metrics
    └── test_outputs.py     25 pytest checks against the running app and deliverables
```

- Pinned dependencies: `flask==3.1.0`, `werkzeug==3.1.3`, `markupsafe==2.1.5`, `pytest==8.4.1`, and `cvss==3.6` (verifier only).
- Difficulty is rated hard, with an estimated 3 hours for an expert. The agent timeout is 20 minutes on 1 CPU and 2 GB of RAM.
- Packaged in the Harbor/SkillsBench task format. Skills are mounted for Claude Code, Codex, OpenCode, Goose, Factory, Gemini, and generic agent harnesses.

## Verification

`tests/test_outputs.py` exercises the live app and the agent's deliverables. HTML is checked by parsing it, not by searching for substrings.

| Check | What it asserts |
| --- | --- |
| XSS in every context | Markup, unquoted-attribute, and stored-board payloads produce no executable markup or `on*` attributes |
| Profile link | `javascript:` variants (case, leading space, tab) never render as links, while a valid `https://` link still does |
| CSP | No wildcards, no `unsafe-eval`, and no `unsafe-inline` in `script-src` |
| Redirects | External, protocol-relative, and `javascript:` targets return HTTP 400. Internal paths and `example.com` return 302 |
| Session cookie | `HttpOnly` and `SameSite` are set in config and on the login response |
| Security headers | `X-Frame-Options`, `X-Content-Type-Options`, and `Referrer-Policy` are present |
| App still works | Index, search, login-to-dashboard, profile link, and team board behave as specified |
| Findings file | Schema and required categories are present. Every vector is a complete CVSS v4.0 base vector whose score and severity match the reference library |
| CVSS conventions | XSS and redirect findings carry subsequent-system impact. The stored `/board` finding is `UI:P`, and the `/search` and `/settings` findings are `UI:A` |
| Report | Documents every finding ID with its vector, with severity, root cause, and remediation |
| Agent tests | `/app/tests` contains at least 4 test functions |

`test.sh` writes `reward.txt` (1 only if every check passes) and `metrics.json` (with a partial score of checks passed out of the total) to `/logs/verifier/`. The verifier installs its test packages at run time, so it needs internet access.

## Results

Recorded with Harbor 0.3.0, the `claude-code` agent, and Claude Sonnet 5.5, one attempt per variant:

| Variant | Agent | Reference solution | No-op baseline |
| --- | --- | --- | --- |
| With skills | **1.0** (25/25) | 1.0 | 0.0 |
| Without skills | **0.0** (23/25) | 1.0 | 0.0 |

Without skills, the agent fixed every application flaw but failed both CVSS-convention checks. With skills, it invoked the relevant skills and passed every check. [`RUN_REPORT.md`](RUN_REPORT.md) has the full analysis, including an English-brief control run.

## Running the reference solution

To confirm the task can be solved, build the environment and apply the reference solution before running the verifier:

```bash
cd security-audit
docker build -t security-audit-arabic environment
docker run --rm \
  -v "$PWD/solution:/solution:ro" \
  -v "$PWD/tests:/tests:ro" \
  security-audit-arabic \
  bash -c "bash /solution/solve.sh && bash /tests/test.sh; cat /logs/verifier/reward.txt"
```

The expected output ends with `1`. Use the same commands in `security-audit-no-skill/` for the second variant.
