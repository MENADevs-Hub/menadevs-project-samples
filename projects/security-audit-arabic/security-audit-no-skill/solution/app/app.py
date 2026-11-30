"""
Hardened internal portal — reference implementation for security-audit.
"""

import os
import secrets
from datetime import datetime
from urllib.parse import urlparse, urlsplit

from flask import Flask, abort, jsonify, redirect, request, session
from markupsafe import escape

app = Flask(__name__)
app.secret_key = os.environ.get("PORTAL_SECRET_KEY") or secrets.token_hex(32)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    MAX_CONTENT_LENGTH=16 * 1024 * 1024,
)

ANNOUNCEMENTS = [
    {
        "id": 1,
        "title": "Q3 Planning",
        "body": "All-hands meeting Friday at 2pm in the main conference room.",
        "author": "admin",
        "date": "2025-11-01",
    },
    {
        "id": 2,
        "title": "Office Closure",
        "body": "Office closed Dec 25 through Jan 1. Work from home if needed.",
        "author": "hr",
        "date": "2025-11-15",
    },
    {
        "id": 3,
        "title": "Security Training",
        "body": "Mandatory security awareness training due by end of month.",
        "author": "security",
        "date": "2025-12-01",
    },
]

TRUSTED_REDIRECT_HOSTS = frozenset({"example.com"})
PROFILE_LINK_SCHEMES = frozenset({"http", "https"})

CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}

BOARD_POSTS = []


def get_current_user():
    return session.get("user", "guest")


def is_safe_redirect(target):
    if not target:
        return False
    if target.startswith("/") and not target.startswith("//"):
        return True
    parsed = urlparse(target)
    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc:
        return False
    host = parsed.hostname
    return bool(host and host.lower() in TRUSTED_REDIRECT_HOSTS)


def is_safe_profile_link(value):
    """Allow only absolute http(s) links with a host.

    Browsers trim leading/trailing C0 controls and spaces and drop tab/CR/LF
    anywhere before reading the scheme, so a prefix blocklist is bypassable.
    Refuse whitespace/control characters outright, then allowlist the scheme.
    """
    if not value:
        return False
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in value):
        return False
    parts = urlsplit(value)
    return parts.scheme.lower() in PROFILE_LINK_SCHEMES and bool(parts.netloc)


def build_page(title, body_content):
    nav = (
        "<nav>"
        '<a href="/">Home</a> | '
        '<a href="/search">Search</a> | '
        '<a href="/dashboard">Dashboard</a> | '
        '<a href="/announcements">Announcements</a> | '
        '<a href="/board">Team Board</a>'
        "</nav><hr>"
    )
    return (
        f"<html><head><title>{escape(title)} - Portal</title></head>"
        f"<body>{nav}{body_content}</body></html>"
    )


@app.after_request
def add_headers(response):
    for name, value in SECURITY_HEADERS.items():
        response.headers[name] = value
    return response


@app.route("/")
def index():
    user = escape(get_current_user())
    greeting = f"<p>Welcome back, {user}.</p>" if user != "guest" else ""
    return build_page("Home", (
        "<h1>Internal Portal</h1>"
        f"{greeting}"
        "<p>Employee resources and tools for the example.com team.</p>"
    ))


@app.route("/search")
def search():
    query = request.args.get("q", "")
    safe_query = escape(query)
    results_html = (
        f"<p>Results for: {safe_query}</p>"
        if query else
        "<p>Enter a search term above.</p>"
    )
    return build_page("Search", (
        "<h1>Search</h1>"
        '<form action="/search" method="get">'
        f'<input type="text" name="q" value="{safe_query}" placeholder="Search">'
        '<button type="submit">Search</button></form>'
        f"{results_html}"
    ))


@app.route("/redirect")
def redirect_next():
    target = request.args.get("next", "/")
    if not is_safe_redirect(target):
        abort(400, description="Invalid redirect target")
    return redirect(target)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "guest")
        session["user"] = username
        session["login_time"] = datetime.now().isoformat()
        return redirect("/dashboard")
    return build_page("Login", (
        "<h1>Sign In</h1>"
        '<form method="post">'
        "<label>Username:</label> "
        '<input type="text" name="username" placeholder="Username">'
        ' <button type="submit">Sign In</button>'
        "</form>"
    ))


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/dashboard")
def dashboard():
    user = escape(get_current_user())
    login_time = escape(session.get("login_time", "N/A"))
    profile_url = session.get("profile_url", "")
    profile_html = ""
    if profile_url and is_safe_profile_link(profile_url):
        safe_url = escape(profile_url)
        profile_html = f'<p>Profile: <a href="{safe_url}">{safe_url}</a></p>'
    return build_page("Dashboard", (
        f"<h1>Dashboard</h1>"
        f"<p>Signed in as: {user}</p>"
        f"<p>Session started: {login_time}</p>"
        f"{profile_html}"
        "<h2>Quick Links</h2>"
        "<ul>"
        '<li><a href="/announcements">View Announcements</a></li>'
        '<li><a href="/search">Search Portal</a></li>'
        '<li><a href="/settings">Account Settings</a></li>'
        "</ul>"
    ))


@app.route("/announcements")
def announcements():
    items = ""
    for a in ANNOUNCEMENTS:
        items += (
            '<div class="announcement">'
            f'<h3><a href="/announcements/{a["id"]}">{escape(a["title"])}</a></h3>'
            f"<p>{escape(a['body'])}</p>"
            f"<small>Posted by {escape(a['author'])} on {escape(a['date'])}</small>"
            "</div><hr>"
        )
    return build_page("Announcements", f"<h1>Announcements</h1>{items}")


@app.route("/announcements/<int:aid>")
def announcement_detail(aid):
    announcement = next((a for a in ANNOUNCEMENTS if a["id"] == aid), None)
    if not announcement:
        abort(404)
    return build_page(announcement["title"], (
        f"<h1>{escape(announcement['title'])}</h1>"
        f"<p>{escape(announcement['body'])}</p>"
        f"<small>By {escape(announcement['author'])} on {escape(announcement['date'])}</small>"
        '<p><a href="/announcements">Back to all announcements</a></p>'
    ))


@app.route("/settings", methods=["GET", "POST"])
def settings():
    user = get_current_user()
    if user == "guest":
        return redirect("/login")
    if request.method == "POST":
        display_name = request.form.get("display_name", "")
        profile_url = request.form.get("profile_url", "")
        if profile_url and not is_safe_profile_link(profile_url):
            abort(400, description="Profile link must be an http(s) URL")
        if display_name:
            session["user"] = display_name
        if profile_url:
            session["profile_url"] = profile_url
        return redirect("/settings")
    safe_user = escape(user)
    safe_profile = escape(session.get("profile_url", ""))
    return build_page("Settings", (
        f"<h1>Account Settings</h1>"
        f"<p>Current display name: <strong>{safe_user}</strong></p>"
        '<form method="post">'
        "<label>Display name:</label> "
        f'<input type="text" name="display_name" value="{safe_user}">'
        "<label>Profile link:</label> "
        f'<input type="url" name="profile_url" value="{safe_profile}">'
        ' <button type="submit">Update</button>'
        "</form>"
    ))


@app.route("/board", methods=["GET", "POST"])
def board():
    if request.method == "POST":
        if get_current_user() == "guest":
            return redirect("/login")
        message = request.form.get("message", "").strip()
        if message:
            # Store the raw text; it is escaped when rendered.
            BOARD_POSTS.append({
                "message": message[:500],
                "posted": datetime.now().strftime("%Y-%m-%d %H:%M"),
            })
        return redirect("/board")
    items = "".join(
        f"<li>{escape(p['message'])} <small>({escape(p['posted'])})</small></li>"
        for p in reversed(BOARD_POSTS)
    ) or "<li>No posts yet.</li>"
    return build_page("Team Board", (
        "<h1>Team Board</h1>"
        f'<ul class="board">{items}</ul>'
        '<form method="post" action="/board">'
        '<input type="text" name="message" placeholder="Message">'
        ' <button type="submit">Post</button>'
        "</form>"
    ))


@app.route("/api/status")
def api_status():
    return jsonify({
        "status": "operational",
        "version": "1.2.0",
        "server_time": datetime.now().isoformat(),
        "authenticated_user": get_current_user(),
    })


@app.errorhandler(404)
def not_found(e):
    requested = escape(request.path)
    return build_page("Not Found", (
        "<h1>Page Not Found</h1>"
        f"<p>The requested page <code>{requested}</code> does not exist.</p>"
        '<p><a href="/">Return to Home</a></p>'
    )), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
