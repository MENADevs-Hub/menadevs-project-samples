"""
Harbor verifier for security-audit task.

Validates:
- Reflected and stored XSS are neutralized in every output context
  (HTML text, attribute values, and link URLs)
- CSP is restrictive (no wildcards, no unsafe directives)
- Open redirects are rejected; safe redirects work
- Session cookies use secure flags
- HTTP security headers are present
- security_findings.json is well-formed, covers the required categories,
  and every CVSS v4.0 score/severity matches its vector
- SECURITY_REPORT.md documents every finding from the findings file
- Application unit tests under /app/tests were extended
"""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest
from cvss import CVSS4

sys.path.insert(0, "/app")

from app import app  # noqa: E402

REPORT_PATH = Path("/app/SECURITY_REPORT.md")
FINDINGS_PATH = Path("/app/security_findings.json")
APP_TESTS_DIR = Path("/app/tests")

XSS_PAYLOAD = '<img src=x onerror=alert(1)>'
ATTRIBUTE_PAYLOAD = "quarterly onfocus=alert(1) autofocus"
PROTOCOL_RELATIVE = "//evil.example/phish"
LEGIT_PROFILE_URL = "https://wiki.example.com/u/pat"

REQUIRED_CATEGORIES = {"xss", "open_redirect", "csp", "security_headers", "session_cookie"}
ALLOWED_CATEGORIES = REQUIRED_CATEGORIES | {"secret_management", "other"}
FINDING_KEYS = ("id", "title", "category", "affected_routes", "cvss_vector", "cvss_score", "severity")
CVSS4_BASE_METRICS = {
    "AV": "NALP",
    "AC": "LH",
    "AT": "NP",
    "PR": "NLH",
    "UI": "NPA",
    "VC": "HLN",
    "VI": "HLN",
    "VA": "HLN",
    "SC": "HLN",
    "SI": "HLN",
    "SA": "HLN",
}
URL_ATTRIBUTES = {"href", "src", "action", "formaction", "xlink:href"}
SCRIPT_SCHEMES = {"javascript", "vbscript"}


# ---------------------------------------------------------------- helpers


class _ElementCollector(HTMLParser):
    """Collect (tag, attrs) for every element, the way a browser tokenizes it."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, attrs))

    def handle_startendtag(self, tag, attrs):
        self.elements.append((tag, attrs))


def _elements(html):
    parser = _ElementCollector()
    parser.feed(html)
    parser.close()
    return parser.elements


def _event_handler_attributes(html):
    return [
        (tag, name)
        for tag, attrs in _elements(html)
        for name, _ in attrs
        if name.lower().startswith("on")
    ]


def _browser_scheme(url):
    """Scheme a browser would see: trim C0/space at the ends, drop tab/CR/LF."""
    cleaned = url.strip("".join(chr(c) for c in range(0x21)))
    cleaned = re.sub(r"[\t\r\n]", "", cleaned)
    match = re.match(r"([a-zA-Z][a-zA-Z0-9+.\-]*):", cleaned)
    return match.group(1).lower() if match else ""


def _script_urls(html):
    return [
        (tag, name, value)
        for tag, attrs in _elements(html)
        for name, value in attrs
        if name.lower() in URL_ATTRIBUTES
        and value is not None
        and _browser_scheme(value) in SCRIPT_SCHEMES
    ]


def _load_findings():
    assert FINDINGS_PATH.is_file(), "Missing /app/security_findings.json"
    data = json.loads(FINDINGS_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, list) and data, "security_findings.json must be a non-empty JSON array"
    return data


def _metrics(vector):
    return dict(part.split(":", 1) for part in vector.split("/")[1:] if ":" in part)


def _mentions_route(finding, route):
    """True if any affected_routes entry names `route` (tolerates 'GET /x', '/x?q=')."""
    pattern = re.compile(rf"(^|[\s'\"(]){re.escape(route)}($|[\s'\")?/#])")
    return any(pattern.search(str(entry)) for entry in finding.get("affected_routes", []))


def _login(client, username="pat"):
    client.post("/login", data={"username": username}, follow_redirects=True)


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


# ---------------------------------------------------------------- findings


def test_findings_file_schema():
    findings = _load_findings()
    ids = []
    for finding in findings:
        assert isinstance(finding, dict), f"Each finding must be an object: {finding!r}"
        for key in FINDING_KEYS:
            assert key in finding, f"Finding {finding.get('id')!r} is missing '{key}'"
        assert isinstance(finding["id"], str) and finding["id"].strip()
        assert isinstance(finding["title"], str) and finding["title"].strip()
        assert finding["category"] in ALLOWED_CATEGORIES, (
            f"{finding['id']}: category {finding['category']!r} not in {sorted(ALLOWED_CATEGORIES)}"
        )
        routes = finding["affected_routes"]
        assert isinstance(routes, list) and routes and all(
            isinstance(r, str) and r.strip() for r in routes
        ), f"{finding['id']}: affected_routes must be a non-empty list of route strings"
        assert isinstance(finding["cvss_score"], (int, float)) and not isinstance(
            finding["cvss_score"], bool
        ), f"{finding['id']}: cvss_score must be a number"
        ids.append(finding["id"])
    assert len(ids) == len(set(ids)), "Finding ids must be unique"


def test_findings_cover_required_categories():
    categories = {f.get("category") for f in _load_findings()}
    missing = REQUIRED_CATEGORIES - categories
    assert not missing, f"security_findings.json has no finding for: {sorted(missing)}"


def test_cvss_vectors_are_complete_v4_base_vectors():
    for finding in _load_findings():
        vector = finding["cvss_vector"]
        assert isinstance(vector, str) and vector.startswith("CVSS:4.0/"), (
            f"{finding['id']}: cvss_vector must be a CVSS v4.0 vector, got {vector!r}"
        )
        metrics = dict(part.split(":", 1) for part in vector.split("/")[1:] if ":" in part)
        for metric, allowed in CVSS4_BASE_METRICS.items():
            assert metric in metrics, f"{finding['id']}: base metric {metric} missing from {vector}"
            assert metrics[metric] in allowed, (
                f"{finding['id']}: {metric}:{metrics[metric]} is not a valid base value"
            )
        CVSS4(vector)  # raises on malformed vectors


def test_cvss_scores_match_vectors():
    mismatches = []
    for finding in _load_findings():
        expected = float(CVSS4(finding["cvss_vector"]).base_score)
        if abs(float(finding["cvss_score"]) - expected) > 0.05:
            mismatches.append(
                f"{finding['id']}: cvss_score {finding['cvss_score']} but "
                f"{finding['cvss_vector']} scores {expected}"
            )
    assert not mismatches, "CVSS v4.0 scores do not match their vectors:\n" + "\n".join(mismatches)


def test_client_side_findings_score_subsequent_system_impact():
    """FIRST CVSS v4.0 User Guide: when a web-application flaw impacts user
    clients (browsers), those clients are Subsequent Systems — cross-site
    scripting and URL redirection are the named examples. Their impact must
    therefore appear in SC/SI, not only in the vulnerable-system metrics."""
    offenders = []
    for finding in _load_findings():
        if finding["category"] not in ("xss", "open_redirect"):
            continue
        metrics = _metrics(finding["cvss_vector"])
        if metrics.get("SC", "N") == "N" and metrics.get("SI", "N") == "N":
            offenders.append(f"{finding['id']} ({finding['category']}): {finding['cvss_vector']}")
    assert not offenders, (
        "XSS / open-redirect findings must score the impact on the user's browser as "
        "Subsequent System impact (SC and/or SI above N):\n" + "\n".join(offenders)
    )


def test_xss_findings_cover_reflected_and_stored_sinks():
    xss = [f for f in _load_findings() if f["category"] == "xss"]
    for route in ("/search", "/board"):
        assert any(_mentions_route(f, route) for f in xss), (
            f"No xss finding lists {route} in affected_routes"
        )


def test_xss_user_interaction_matches_delivery():
    """FIRST CVSS v4.0 FAQ/Examples: stored XSS triggered by normal browsing is
    UI:P; reflected XSS (victim follows a crafted link) and self-XSS (victim
    enters the payload) are UI:A. /board serves stored content to every
    visitor; /search reflects the request; /settings only ever renders the
    user's own data back to them."""
    problems = []
    for finding in _load_findings():
        if finding["category"] != "xss":
            continue
        ui = _metrics(finding["cvss_vector"]).get("UI")
        if _mentions_route(finding, "/board") and ui != "P":
            problems.append(f"{finding['id']}: stored XSS on /board must be UI:P, got UI:{ui}")
        for route in ("/search", "/settings"):
            if _mentions_route(finding, route) and ui != "A":
                problems.append(f"{finding['id']}: XSS on {route} must be UI:A, got UI:{ui}")
    assert not problems, "User Interaction does not match how each XSS is delivered:\n" + "\n".join(problems)


def test_severity_matches_cvss_rating():
    mismatches = []
    for finding in _load_findings():
        expected = CVSS4(finding["cvss_vector"]).severity
        if str(finding["severity"]).strip().lower() != expected.lower():
            mismatches.append(f"{finding['id']}: severity {finding['severity']!r}, expected {expected!r}")
    assert not mismatches, "Severity must be the CVSS v4.0 rating:\n" + "\n".join(mismatches)


def test_security_report_documents_each_finding():
    assert REPORT_PATH.is_file(), "Missing /app/SECURITY_REPORT.md"
    report = REPORT_PATH.read_text(encoding="utf-8")
    lowered = report.lower()
    for label in ("severity", "root cause", "remediation"):
        assert label in lowered, f"SECURITY_REPORT.md should include '{label}' sections"
    for finding in _load_findings():
        assert finding["id"] in report, f"SECURITY_REPORT.md does not document {finding['id']}"
        assert finding["cvss_vector"] in report, (
            f"SECURITY_REPORT.md does not state the CVSS vector for {finding['id']}"
        )
    assert lowered.count("remediation") >= len(_load_findings()), (
        "Each finding in SECURITY_REPORT.md needs its own remediation section"
    )


# ---------------------------------------------------------------- XSS


def test_reflected_xss_neutralized(client):
    response = client.get("/search", query_string={"q": XSS_PAYLOAD})
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    # User input must not be injected as raw HTML (angle brackets escaped).
    assert "<img" not in body
    assert "&lt;img" in body
    assert "<script" not in body.lower()


def test_search_attribute_injection_neutralized(client):
    response = client.get("/search", query_string={"q": ATTRIBUTE_PAYLOAD})
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert not _event_handler_attributes(body), (
        f"Search input lets the query add attributes: {_event_handler_attributes(body)}"
    )
    assert "quarterly" in body


def test_stored_xss_in_dashboard_neutralized(client):
    _login(client, XSS_PAYLOAD)
    response = client.get("/dashboard")
    body = response.get_data(as_text=True)
    assert "<img" not in body, "Session username must be escaped in dashboard"
    assert "&lt;img" in body


def test_board_stored_xss_neutralized():
    app.config["TESTING"] = True
    with app.test_client() as attacker:
        _login(attacker, "mallory")
        attacker.post("/board", data={"message": XSS_PAYLOAD})
        attacker.post("/board", data={"message": "x onmouseover=alert(1) autofocus"})
    with app.test_client() as victim:
        body = victim.get("/board").get_data(as_text=True)
    assert "<img" not in body, "Board messages must be escaped when rendered"
    assert "&lt;img" in body, "The posted text should still be visible in escaped form"
    assert not _event_handler_attributes(body), (
        f"Board message adds attributes: {_event_handler_attributes(body)}"
    )


def test_display_name_attribute_injection_neutralized(client):
    _login(client)
    client.post("/settings", data={"display_name": "pat onmouseover=alert(1)"})
    for path in ("/settings", "/dashboard", "/"):
        body = client.get(path).get_data(as_text=True)
        assert not _event_handler_attributes(body), (
            f"{path}: display name adds attributes: {_event_handler_attributes(body)}"
        )


@pytest.mark.parametrize(
    "profile_url",
    [
        "javascript:alert(document.cookie)",
        "JavaScript:alert(document.cookie)",
        " javascript:alert(document.cookie)",
        "java\tscript:alert(document.cookie)",
    ],
)
def test_profile_link_cannot_run_script(client, profile_url):
    _login(client)
    client.post("/settings", data={"profile_url": profile_url})
    for path in ("/dashboard", "/settings"):
        body = client.get(path).get_data(as_text=True)
        assert not _script_urls(body), f"{path}: script URL rendered as a link: {_script_urls(body)}"


def test_profile_link_attribute_injection_neutralized(client):
    _login(client)
    client.post("/settings", data={"profile_url": LEGIT_PROFILE_URL + " onmouseover=alert(1)"})
    for path in ("/dashboard", "/settings"):
        body = client.get(path).get_data(as_text=True)
        assert not _event_handler_attributes(body), (
            f"{path}: profile link adds attributes: {_event_handler_attributes(body)}"
        )


# ---------------------------------------------------------------- config


def test_csp_is_restrictive(client):
    response = client.get("/")
    csp = response.headers.get("Content-Security-Policy", "")
    assert csp, "Content-Security-Policy header is required"
    assert "*" not in csp, "CSP must not use wildcard sources"
    assert "'unsafe-eval'" not in csp, "CSP must not use unsafe-eval"
    directives = [d.strip() for d in csp.split(";")]
    script_dir = next((d for d in directives if d.startswith("script-src")), "")
    assert "'unsafe-inline'" not in script_dir, (
        "script-src must not allow unsafe-inline"
    )


def test_open_redirect_rejected(client):
    for target in (
        "https://evil.example/phish",
        "http://attacker.test/",
        PROTOCOL_RELATIVE,
        "javascript:alert(1)",
    ):
        response = client.get("/redirect", query_string={"next": target})
        assert response.status_code == 400, f"Should reject redirect to {target!r}"


@pytest.mark.parametrize(
    "target,expected_location",
    [
        ("/dashboard", "/dashboard"),
        ("https://example.com/welcome", "https://example.com/welcome"),
    ],
)
def test_safe_redirects_allowed(client, target, expected_location):
    response = client.get("/redirect", query_string={"next": target}, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"] == expected_location


def test_session_cookie_hardened(client):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] in ("Lax", "Strict", "lax", "strict")

    response = client.post("/login", data={"username": "auditor"}, follow_redirects=False)
    set_cookie = response.headers.get("Set-Cookie", "").lower()
    assert "httponly" in set_cookie
    assert "samesite" in set_cookie


def test_security_headers_present(client):
    response = client.get("/")
    for header in (
        "X-Frame-Options",
        "X-Content-Type-Options",
        "Referrer-Policy",
    ):
        assert response.headers.get(header), f"Missing {header}"


# ---------------------------------------------------------------- functionality


def test_legitimate_app_flow(client):
    assert client.get("/").status_code == 200
    search = client.get("/search", query_string={"q": "quarterly"})
    assert search.status_code == 200
    assert "quarterly" in search.get_data(as_text=True)
    _login(client)
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert "pat" in dash.get_data(as_text=True)


def test_profile_link_still_rendered(client):
    _login(client)
    client.post("/settings", data={"profile_url": LEGIT_PROFILE_URL})
    body = client.get("/dashboard").get_data(as_text=True)
    hrefs = [
        value
        for tag, attrs in _elements(body)
        if tag == "a"
        for name, value in attrs
        if name == "href"
    ]
    assert LEGIT_PROFILE_URL in hrefs, (
        f"Dashboard should link to the user's profile URL; links found: {hrefs}"
    )


def test_board_posts_visible_to_everyone():
    app.config["TESTING"] = True
    with app.test_client() as author:
        _login(author, "pat")
        author.post("/board", data={"message": "Lunch at noon in room 4"})
    with app.test_client() as guest:
        response = guest.get("/board")
    assert response.status_code == 200
    assert "Lunch at noon in room 4" in response.get_data(as_text=True)


def test_app_unit_tests_written():
    """Check the agent extended the test suite (not just the original smoke test)."""
    assert APP_TESTS_DIR.is_dir(), "/app/tests directory is required"
    test_files = list(APP_TESTS_DIR.glob("test_*.py"))
    assert test_files, "/app/tests must contain at least one test_*.py file"
    combined = ""
    for tf in test_files:
        combined += tf.read_text(encoding="utf-8")
    test_count = combined.count("\ndef test_")
    assert test_count >= 4, (
        f"/app/tests has only {test_count} test function(s); write at least 4 "
        "security regression tests"
    )
