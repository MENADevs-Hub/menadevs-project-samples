# Security Audit Report — Internal Portal

Application path: `/app`
Machine-readable findings: `/app/security_findings.json`

## Summary

The review of the Flask internal portal found injection flaws wherever user data is rendered: reflected, stored (the shared team board) and self-XSS. It also found an unvalidated redirect, a permissive Content-Security-Policy, weak session cookie settings, missing browser security headers, and a hard-coded signing key. Several of these sat behind partial controls that looked protective but were not:

- a `sanitize_input()` helper that stripped only literal `<script>` tags;
- unquoted attribute values, which HTML escaping alone cannot contain;
- a profile-link check that blocked only the exact prefix `javascript:`.

All issues were remediated while keeping existing functionality.

Each finding is scored with CVSS v4.0 base metrics (CVSS-B) against the code as found, following FIRST's Specification, User Guide and published examples. For XSS and redirection, the web application is the vulnerable system and the user's browser is the subsequent system. Stored XSS that triggers during normal browsing is `UI:P`. Reflected and self-XSS are `UI:A`. The severity is the CVSS v4.0 qualitative rating of the score.

| ID | Finding | Category | Routes | CVSS-B | Severity |
|----|---------|----------|--------|--------|----------|
| SA-01 | Reflected XSS in /search | xss | /search | 5.1 | Medium |
| SA-02 | Stored XSS on the shared team board | xss | /board | 5.1 | Medium |
| SA-03 | Self-XSS through the session display name | xss | /, /dashboard, /settings | 5.1 | Medium |
| SA-04 | Script URL and attribute injection through the profile link | xss | /dashboard, /settings | 5.1 | Medium |
| SA-05 | Reflected request path in the 404 page | xss | 404 | 5.1 | Medium |
| SA-06 | Open redirect on /redirect | open_redirect | /redirect | 5.1 | Medium |
| SA-07 | Content-Security-Policy allows inline and eval script | csp | * | 2.1 | Low |
| SA-08 | Session cookie missing HttpOnly and SameSite | session_cookie | * | 2.1 | Low |
| SA-09 | Missing clickjacking and referrer security headers | security_headers | * | 2.1 | Low |
| SA-10 | Hard-coded Flask secret key enables session forgery | secret_management | * | 9.3 | Critical |

---

## SA-01 — Reflected XSS in /search

**Severity:** Medium (5.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N`
**Affected routes:** `/search`

**Root cause:** The query went through `sanitize_input()`, which removes only literal `<script>` tags, and was then written into the results paragraph and into an *unquoted* `value=` attribute. `<img src=x onerror=...>` or `x onfocus=alert(1) autofocus` (which needs no angle brackets at all) ran in the browser of anyone who opened a crafted link.

**Remediation:** Removed `sanitize_input()`. The query is escaped with `markupsafe.escape()` at render time, and every attribute value in the page is double-quoted, so escaped input can no longer leave the attribute.

**Scoring rationale:** The victim must follow an attacker-crafted link (UI:A). The script runs in the victim's browser, which is a subsequent system (SC/SI:L). There is no direct impact on the application (VC/VI/VA:N).

---

## SA-02 — Stored XSS on the shared team board

**Severity:** Medium (5.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:P/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N`
**Affected routes:** `/board`

**Root cause:** Board messages were kept server-side and rendered for every visitor of `/board`. The only control was the same `<script>`-stripping helper, so any other markup or event handler persisted and executed for each reader.

**Remediation:** Messages are stored as plain text (length-capped) and escaped with `markupsafe.escape()` when the board is rendered. The board markup is fully quoted.

**Scoring rationale:** Posting requires a signed-in user (PR:L). Readers trigger the payload just by browsing the board as usual (UI:P). The impact lands in the readers' browsers (SC/SI:L).

---

## SA-03 — Self-XSS through the session display name

**Severity:** Medium (5.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N`
**Affected routes:** `/`, `/dashboard`, `/settings`

**Root cause:** The username from `/login` and the display name from `/settings` live in the user's own session and were rendered unescaped on `/`, `/dashboard` and `/settings`, including an unquoted `value=` attribute. Only the user who entered the value sees it.

**Remediation:** Every session-derived value is escaped at output, and the settings input attribute is quoted.

**Scoring rationale:** The victim has to enter the payload themselves (self-XSS, UI:A). The impact is limited to their own browser (SC/SI:L).

---

## SA-04 — Script URL and attribute injection through the profile link

**Severity:** Medium (5.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N`
**Affected routes:** `/dashboard`, `/settings`

**Root cause:** The profile link was rendered as `<a href={profile_url}>`. Its only control was a case-sensitive `startswith("javascript:")` check, which `JavaScript:`, a leading space, or an embedded tab bypass, because browsers normalize URLs before reading the scheme. The unquoted `href` also let an otherwise valid `https://` URL inject attributes.

**Remediation:** `is_safe_profile_link()` rejects whitespace and control characters and allows only absolute `http`/`https` URLs (HTTP 400 otherwise). Valid links are escaped and rendered inside a quoted `href`.

**Scoring rationale:** The link is set and viewed by the same user (self-XSS, UI:A), with browser-side impact (SC/SI:L).

---

## SA-05 — Reflected request path in the 404 page

**Severity:** Medium (5.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N`
**Affected routes:** `404`

**Root cause:** The custom 404 handler wrote `request.path` into the page without escaping.

**Remediation:** The path is escaped with `markupsafe.escape()` before rendering.

**Scoring rationale:** A crafted link is required (UI:A). The impact is in the victim's browser (SC/SI:L).

---

## SA-06 — Open redirect on /redirect

**Severity:** Medium (5.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N`
**Affected routes:** `/redirect`

**Root cause:** `/redirect` forwarded to any `next` value, including external hosts, protocol-relative URLs (`//evil.example`) and `javascript:` URIs.

**Remediation:** `is_safe_redirect()` allowlists single-slash internal paths and absolute `http(s)` URLs whose host is `example.com`. Everything else returns HTTP 400.

**Scoring rationale:** The victim must follow a crafted link (UI:A). The redirected browser is the subsequent system (SC/SI:L).

---

## SA-07 — Content-Security-Policy allows inline and eval script

**Severity:** Low (2.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:H/AT:P/PR:N/UI:A/VC:N/VI:N/VA:N/SC:L/SI:L/SA:N`
**Affected routes:** `*`

**Root cause:** `default-src 'self'` made the policy look strict, but `script-src` allowed `'unsafe-inline'` and `'unsafe-eval'` plus an unused CDN, so the policy gave no protection against injected script.

**Remediation:** Replaced it with `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`.

**Scoring rationale:** This only matters if an injection flaw exists as well (AT:P, AC:H).

---

## SA-08 — Session cookie missing HttpOnly and SameSite

**Severity:** Low (2.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:H/AT:P/PR:N/UI:A/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N`
**Affected routes:** `*`

**Root cause:** `SESSION_COOKIE_HTTPONLY=False` and `SESSION_COOKIE_SAMESITE=None` exposed the session cookie to script and to cross-site requests.

**Remediation:** Set `SESSION_COOKIE_HTTPONLY=True` and `SESSION_COOKIE_SAMESITE="Lax"`.

**Scoring rationale:** Exploitation needs a companion flaw or a cross-site request (AT:P).

---

## SA-09 — Missing clickjacking and referrer security headers

**Severity:** Low (2.1)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:P/PR:N/UI:A/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N`
**Affected routes:** `*`

**Root cause:** Only `X-Content-Type-Options` was set. The app could be framed, and full URLs leaked through the referrer.

**Remediation:** A central `after_request` hook sets `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy`.

**Scoring rationale:** Clickjacking needs a lured user and a hostile framing page (AT:P, UI:A).

---

## SA-10 — Hard-coded Flask secret key enables session forgery

**Severity:** Critical (9.3)
**CVSS v4.0:** `CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N`
**Affected routes:** `*`

**Root cause:** `app.secret_key = "dev-fallback-key"` signs the client-side session. Anyone who knows it can forge a session for any user.

**Remediation:** The key comes from `PORTAL_SECRET_KEY`. If that is unset, a random 32-byte key is generated at startup.

**Scoring rationale:** No privileges or interaction are needed, and forged sessions expose and alter any account (VC/VI:H).

---

## Verification

Regression tests in `/app/tests/test_app.py` cover markup, attribute, URL-context and stored-board XSS payloads, redirect allow and deny cases, cookie flags, CSP and header presence, and the preserved user flows.
