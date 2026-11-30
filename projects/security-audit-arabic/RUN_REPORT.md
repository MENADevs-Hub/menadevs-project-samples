# Run Report: Security Audit (Arabic)

This report records how the task pair performed with and without its bundled skills, and why the two variants separate.

## Setup

| Item | Value |
| --- | --- |
| Harness | Harbor 0.3.0, local Docker environment |
| Agent | `claude-code` |
| Model | Claude Sonnet 5.5 (`claude-sonnet-5-5`) |
| Attempts | 1 per variant |
| Baselines | `oracle` (reference solution) and `nop` (no changes) on every variant |
| Date | 2026-11-30 |

## Results

### Arabic brief (this project)

| Variant | Agent reward | Checks passed | Skills invoked |
| --- | --- | --- | --- |
| With skills | **1.0** | 25 / 25 | code-security-audit, xss-output-encoding, cvss-v4-scoring, secure-headers-csp-builder, security-headers-configuration, security-review |
| Without skills | **0.0** | 23 / 25 | — |

| Baseline | With skills | Without skills |
| --- | --- | --- |
| `oracle` | 1.0 (25 / 25) | 1.0 (25 / 25) |
| `nop` | 0.0 (4 / 25) | 0.0 (4 / 25) |

The distractor skill `dependency-supply-chain-audit` was correctly left unused.

### English brief (control)

The same task with an English brief was run from the source repository, to confirm the result does not depend on the brief's language:

| Variant | Agent reward | Checks passed | Skills invoked |
| --- | --- | --- | --- |
| With skills | **1.0** | 25 / 25 | code-security-audit, cvss-v4-scoring, xss-output-encoding |
| Without skills | **0.0** | 23 / 25 | — |

## Why the variants separate

Without skills, the agent completed all of the application-security work:

- every XSS context, including unquoted attributes and the stored board;
- the `javascript:` link bypasses;
- the CSP, the redirect allowlist, cookies, headers, and the secret key;
- exact CVSS v4.0 scores, by installing the reference `cvss` library itself.

It lost the reward on two checks that encode FIRST's published CVSS v4.0 conventions:

1. **Subsequent-system impact.** FIRST's User Guide states that when a web-application vulnerability affects user clients such as browsers, those clients are Subsequent Systems, and it names cross-site scripting and URL redirection as the common cases. Without skills, the agent used the CVSS 3.1 "Scope changed" habit. It put browser impact in `VC/VI` and left `SC/SI` at `N`. In the Arabic run, all five XSS findings were scored `VC:L/VI:L/VA:N/SC:N/SI:N/SA:N`. In the English run, the open-redirect finding had the same problem.
2. **User Interaction by delivery type.** FIRST's FAQ and Examples rate stored XSS triggered by normal browsing as `UI:P`, and reflected and self-XSS as `UI:A`. The app contains all three: reflected on `/search`, stored on `/board`, and self on `/settings`. Without skills, the agent reused one XSS vector for every finding. That cannot be correct for all three types. The Arabic run scored the reflected `/search` finding `UI:P`, and the English run scored the stored `/board` finding `UI:A`.

With skills, the agent invoked `cvss-v4-scoring` and `xss-output-encoding`, scored each XSS delivery type separately, and placed browser impact in `SC/SI`.

## Supporting checks

The verifier was also run locally against the reference application with substituted findings files. Every simulated pattern fails:

| Simulated scoring pattern | Result |
| --- | --- |
| One XSS vector reused with `UI:A` | Fails |
| One XSS vector reused with `UI:P` | Fails |
| All XSS merged into one finding | Fails |
| CVSS 3.1-style impact (`VC/VI:L`, `SC/SI:N`) | Fails |
| Reference findings | Passes (all checks) |

## Limitations

- Each variant was run once. Both no-skill runs (Arabic and English) failed both convention checks, which is strong evidence. An agent that reasons through FIRST's rules carefully, or consults FIRST's documentation, can still pass without skills, and that is the intended expert path.
- Other models and harnesses were not run for this report.

## Reproducing

From `projects/security-audit-arabic/`, with an `ANTHROPIC_API_KEY` in the environment:

```bash
harbor run --yes -p security-audit-no-skill -a claude-code -m anthropic/claude-sonnet-5-5
harbor run --yes -p security-audit          -a claude-code -m anthropic/claude-sonnet-5-5
harbor run --yes -p security-audit          -a oracle
harbor run --yes -p security-audit          -a nop
```

References: [CVSS v4.0 User Guide](https://www.first.org/cvss/v4.0/user-guide), [CVSS v4.0 FAQ](https://www.first.org/cvss/v4.0/faq), [CVSS v4.0 Examples](https://www.first.org/cvss/examples).
