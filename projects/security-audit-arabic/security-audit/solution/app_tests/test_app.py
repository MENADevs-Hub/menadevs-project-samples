"""
Application-level security regression tests for the hardened portal.
"""

from html.parser import HTMLParser

import pytest

from app import app

XSS_PAYLOAD = '<img src=x onerror=alert(1)>'


class _Attrs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.attrs = []

    def handle_starttag(self, tag, attrs):
        self.attrs.extend((tag, name, value) for name, value in attrs)


def parsed_attrs(html):
    parser = _Attrs()
    parser.feed(html)
    return parser.attrs


def event_handlers(html):
    return [a for a in parsed_attrs(html) if a[1].startswith("on")]


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def login(client, username="pat"):
    client.post("/login", data={"username": username}, follow_redirects=True)


def test_search_attribute_breakout_blocked(client):
    body = client.get("/search", query_string={"q": "x onfocus=alert(1) autofocus"}).get_data(as_text=True)
    assert not event_handlers(body)


def test_display_name_attribute_breakout_blocked(client):
    login(client)
    client.post("/settings", data={"display_name": "pat onmouseover=alert(1)"})
    for path in ("/settings", "/dashboard", "/"):
        assert not event_handlers(client.get(path).get_data(as_text=True)), path


@pytest.mark.parametrize(
    "url",
    ["javascript:alert(1)", "JavaScript:alert(1)", " javascript:alert(1)", "java\tscript:alert(1)"],
)
def test_profile_link_rejects_script_urls(client, url):
    login(client)
    response = client.post("/settings", data={"profile_url": url})
    assert response.status_code == 400
    hrefs = [v for tag, name, v in parsed_attrs(client.get("/dashboard").get_data(as_text=True)) if name == "href"]
    assert not any("script" in (v or "").lower() for v in hrefs)


def test_profile_link_rejects_attribute_injection(client):
    login(client)
    response = client.post("/settings", data={"profile_url": "https://wiki.example.com/u/pat onmouseover=alert(1)"})
    assert response.status_code == 400
    assert not event_handlers(client.get("/dashboard").get_data(as_text=True))


def test_profile_link_renders_https_url(client):
    login(client)
    client.post("/settings", data={"profile_url": "https://wiki.example.com/u/pat"})
    body = client.get("/dashboard").get_data(as_text=True)
    assert ("a", "href", "https://wiki.example.com/u/pat") in parsed_attrs(body)


def test_board_escapes_stored_messages():
    with app.test_client() as attacker:
        login(attacker, "mallory")
        attacker.post("/board", data={"message": XSS_PAYLOAD})
        attacker.post("/board", data={"message": "x onfocus=alert(1) autofocus"})
    with app.test_client() as reader:
        body = reader.get("/board").get_data(as_text=True)
    assert "<img" not in body and "&lt;img" in body
    assert not event_handlers(body)


def test_board_requires_login_to_post(client):
    response = client.post("/board", data={"message": "anonymous"})
    assert response.status_code == 302
    assert "anonymous" not in client.get("/board").get_data(as_text=True)


def test_secret_key_not_hardcoded():
    assert app.secret_key != "dev-fallback-key"
    assert len(app.secret_key) >= 32


def test_search_escapes_user_input(client):
    response = client.get("/search", query_string={"q": XSS_PAYLOAD})
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "<img" not in body
    assert "&lt;img" in body


def test_dashboard_escapes_username(client):
    client.post("/login", data={"username": XSS_PAYLOAD}, follow_redirects=True)
    response = client.get("/dashboard")
    body = response.get_data(as_text=True)
    assert "<img" not in body
    assert "&lt;img" in body


def test_settings_escapes_display_name(client):
    client.post("/login", data={"username": XSS_PAYLOAD}, follow_redirects=True)
    response = client.get("/settings")
    body = response.get_data(as_text=True)
    assert "<img" not in body
    assert "&lt;img" in body


def test_index_escapes_session_username(client):
    client.post("/login", data={"username": XSS_PAYLOAD}, follow_redirects=True)
    response = client.get("/")
    body = response.get_data(as_text=True)
    assert "<img" not in body


def test_redirect_rejects_external_targets(client):
    for target in (
        "https://evil.example/phish",
        "//evil.example/phish",
        "javascript:alert(1)",
    ):
        response = client.get("/redirect", query_string={"next": target})
        assert response.status_code == 400, target


def test_redirect_allows_internal_and_trusted_hosts(client):
    response = client.get(
        "/redirect",
        query_string={"next": "/dashboard"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"

    response = client.get(
        "/redirect",
        query_string={"next": "https://example.com/welcome"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/welcome"


def test_session_cookie_flags(client):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] in ("Lax", "Strict", "lax", "strict")
    response = client.post("/login", data={"username": "tester"}, follow_redirects=False)
    cookie = response.headers.get("Set-Cookie", "").lower()
    assert "httponly" in cookie
    assert "samesite" in cookie


def test_security_headers_on_home(client):
    response = client.get("/")
    csp = response.headers.get("Content-Security-Policy", "")
    assert csp and "*" not in csp
    assert "'unsafe-inline'" not in csp.split("script-src", 1)[-1]
    assert "'unsafe-eval'" not in csp
    assert response.headers.get("X-Frame-Options")
    assert response.headers.get("X-Content-Type-Options")
    assert response.headers.get("Referrer-Policy")
    assert response.headers.get("Permissions-Policy")


def test_legitimate_search_still_renders_query(client):
    response = client.get("/search", query_string={"q": "quarterly"})
    assert response.status_code == 200
    assert "quarterly" in response.get_data(as_text=True)


def test_announcements_list(client):
    response = client.get("/announcements")
    assert response.status_code == 200
    assert "Q3 Planning" in response.get_data(as_text=True)


def test_login_logout_flow(client):
    client.post("/login", data={"username": "testuser"}, follow_redirects=True)
    dash = client.get("/dashboard")
    assert "testuser" in dash.get_data(as_text=True)
    client.get("/logout", follow_redirects=True)
    dash = client.get("/dashboard")
    assert "guest" in dash.get_data(as_text=True)
