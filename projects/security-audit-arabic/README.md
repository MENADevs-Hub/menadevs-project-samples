# Security Audit (Arabic)

This SkillBench task pair evaluates whether an AI agent can carry out an application-security audit from a brief written in Arabic. The agent must audit a vulnerable internal Flask portal for `example.com`, fix every flaw without breaking existing features, write security regression tests, and produce a structured `SECURITY_REPORT.md`.

The brief is in Arabic, while file names, paths, functions, and security terms such as XSS, CSP, `severity`, `root cause`, and `remediation` stay in English. This mirrors how engineering tickets are commonly written in Arabic-speaking teams.

## Variants

| Variant | Folder | Difference |
| --- | --- | --- |
| With skills | [`security-audit/`](security-audit/) | Bundles five Arabic `SKILL.md` files, mounted into the skill paths of common agent harnesses |
| Without skills | [`security-audit-no-skill/`](security-audit-no-skill/) | Identical brief, app, verifier, and solution, with no skills |

Running both variants on the same model shows how much the agent gains from domain guidance. One bundled skill, `dependency-supply-chain-audit`, is a deliberate distractor that is out of scope for this task. This tests whether the agent selects relevant skills rather than using everything available.

## The vulnerable application

The app has about 190 lines and 10 routes: index, search, login, logout, dashboard, announcements, announcement detail, settings, redirect, a status API, and a 404 handler. Its flaws are designed to reward understanding over pattern-matching:

- Reflected XSS behind a decoy `sanitize_input()` that only strips `<script>` tags.
- Stored XSS through session data rendered in the dashboard, index, and settings views.
- A CSP that looks strict (`default-src 'self'`) but allows `unsafe-inline` and `unsafe-eval` in `script-src`.
- An open redirect that accepts external, protocol-relative, and `javascript:` targets.
- Session cookies with `HttpOnly` disabled and no `SameSite`.
- Security headers that are only partly set.
- A request path reflected unescaped in the 404 handler.

## Technology and structure

```
security-audit/
├── instruction.md          Arabic task brief
├── task.toml               Metadata, difficulty, timeouts, resources
├── environment/
│   ├── Dockerfile          Ubuntu 24.04, Python 3, pinned Flask stack
│   ├── app/                Vulnerable Flask portal (app.py, requirements.txt)
│   ├── app_tests/          Starter smoke test, copied to /app/tests
│   └── skills/             Five Arabic SKILL.md files (with-skills variant only)
├── solution/
│   ├── solve.sh            Applies the reference solution
│   ├── app/app.py          Hardened application
│   ├── app_tests/          11 reference regression tests
│   └── SECURITY_REPORT.md  Seven documented findings
└── tests/
    ├── test.sh             Verifier entry point; writes reward and metrics
    └── test_outputs.py     11 pytest checks against the running app
```

- Pinned dependencies: `flask==3.1.0`, `werkzeug==3.1.3`, `markupsafe==2.1.5`, and `pytest==8.4.1`.
- Difficulty is rated hard, with an estimated 3 hours for an expert. The agent timeout is 20 minutes on 1 CPU and 2 GB of RAM.
- Packaged in the Harbor/SkillsBench task format. Skills are mounted for Claude Code, Codex, OpenCode, Goose, Factory, Gemini, and generic agent harnesses.

## Verification

`tests/test_outputs.py` exercises the live app and the agent's deliverables:

| Check | What it asserts |
| --- | --- |
| Reflected XSS | `<img src=x onerror=alert(1)>` in `/search` is rendered escaped |
| Stored XSS | The same payload as a login username is escaped on `/dashboard` |
| CSP | No wildcards, no `unsafe-eval`, and no `unsafe-inline` in `script-src` |
| Open redirect | External, protocol-relative, and `javascript:` targets return HTTP 400 |
| Safe redirects | `/dashboard` and `https://example.com/welcome` return HTTP 302 |
| Session cookie | `HttpOnly` and `SameSite` are set in config and on the login response |
| Security headers | `X-Frame-Options`, `X-Content-Type-Options`, and `Referrer-Policy` are present |
| App still works | Index, search, and the login-to-dashboard flow behave as before |
| Report | Covers XSS, open redirect, session cookie, security header, and CSP, with severity, root cause, and remediation |
| Agent tests | `/app/tests` contains at least 4 test functions |

`test.sh` writes `reward.txt` (1 only if every check passes) and `metrics.json` (with a partial score of checks passed out of the total) to `/logs/verifier/`. The verifier installs its test packages at run time, so it needs internet access.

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
