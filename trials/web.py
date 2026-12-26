import html
import io
import os
import re
import secrets
import zipfile
import threading
import urllib.parse
from datetime import datetime, timedelta, timezone
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import state as state_mod
from .jobs import parse, trial_key

CSS = """
:root{--bg:#0c0f1a;--fg:#eef0f8;--muted:#9aa1b8;--card:#151a2a;--card2:#1c2236;--line:#272e46;--up:#34d399;--down:#fb7185;
--a1:#00a4dc;--a2:#aa5cc3;--grad:linear-gradient(135deg,var(--a1),var(--a2));--accent:#7cc8f0}
*{box-sizing:border-box}
body{margin:0;color:var(--fg);font:16px/1.5 "Inter",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh;
background:radial-gradient(1100px 480px at 0% -10%,rgba(0,164,220,.18),transparent 60%),radial-gradient(900px 420px at 110% 0%,rgba(170,92,195,.16),transparent 60%),var(--bg);background-attachment:fixed}
main{max-width:980px;margin:0 auto;padding:22px 16px 60px}
.brand{display:flex;align-items:center;gap:12px;margin:0 0 18px}
.brand .logo{width:46px;height:46px;border-radius:14px;background:var(--grad);display:grid;place-items:center;font-size:24px;box-shadow:0 8px 24px rgba(0,164,220,.3)}
.brand b{font-size:1.25rem;letter-spacing:-.01em}.brand small{display:block;color:var(--muted);font-size:.85rem}
h1{font-size:1.6rem;margin:0 0 6px;letter-spacing:-.02em}h2{font-size:1.1rem}
p.lead{color:var(--muted);margin:0 0 20px}
nav{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 20px;background:var(--card);border:1px solid var(--line);padding:5px;border-radius:14px}
nav a{flex:1;text-align:center;text-decoration:none;color:var(--muted);padding:9px 12px;border-radius:10px;white-space:nowrap}
nav a b{font-weight:600}nav a:has(b){background:var(--grad);color:#fff}
.card{display:flex;gap:16px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px;margin:0 0 14px;box-shadow:0 8px 24px rgba(0,0,0,.2)}
.card img{width:96px;height:144px;object-fit:cover;border-radius:10px;background:var(--line);flex:none;box-shadow:0 6px 16px rgba(0,0,0,.35)}
.meta{flex:1;min-width:0}.meta h2{margin:2px 0 4px}.meta h2 a{color:var(--fg);text-decoration:none}.meta h2 a:hover{color:var(--accent)}
.meta small{color:var(--muted)}
form.inline{display:inline}
button{font:inherit;font-size:.95rem;border:1px solid var(--line);background:var(--card2);color:var(--fg);border-radius:999px;padding:8px 16px;cursor:pointer;margin:10px 6px 0 0}
button:hover{border-color:#3b4466}
button.up.on{background:rgba(52,211,153,.16);border-color:var(--up);color:var(--up);font-weight:600}
button.down.on{background:rgba(251,113,133,.14);border-color:var(--down);color:var(--down);font-weight:600}
button[type=submit]{background:var(--grad);border:0;color:#fff;font-weight:650;padding:12px 26px;box-shadow:0 6px 20px rgba(0,164,220,.25)}
button.admin{border-style:dashed;color:var(--muted)}
a{color:var(--accent)}
label{display:block;color:var(--muted);font-size:.92rem}
input{font:inherit;padding:11px 13px;border:1px solid var(--line);border-radius:11px;width:100%;margin:6px 0 14px;background:#0f1322;color:var(--fg);outline:none}
input:focus{border-color:var(--a1);box-shadow:0 0 0 3px rgba(0,164,220,.2)}
.login{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.note{color:var(--muted);font-size:.9rem}.login .note{color:var(--down)}
.card:target{border-color:var(--a1);box-shadow:0 0 0 2px var(--a1)}
.tag{font-size:.75rem;font-weight:600;color:var(--muted);background:var(--card2);border:1px solid var(--line);border-radius:6px;padding:1px 7px;margin-left:8px;vertical-align:2px}
.head{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}.count{color:var(--muted);font-size:.9rem;background:var(--card2);border:1px solid var(--line);border-radius:99px;padding:2px 10px}
p.lead{margin:0 0 10px}
nav{position:sticky;top:8px;z-index:5;backdrop-filter:blur(8px);align-items:center}
nav form.out{margin-left:auto}nav form.out button{margin:0;padding:8px 14px;font-size:.88rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:12px;margin-top:14px}
.grid .card{margin:0;padding:12px;gap:14px}
.card img,.ph{width:72px;height:108px;border-radius:9px}.ph{flex:none;display:grid;place-items:center;font-size:1.6rem;background:var(--card2)}
.meta h2{font-size:1.02rem;margin:0 0 4px;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.meta .tag{margin:0 6px 4px 0;display:inline-block}
.meta small{display:block;font-size:.84rem}.meta .dry{color:var(--accent)}.meta .over{color:var(--accent);margin-top:6px}
.votes{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.votes form{display:contents}
.votes button{margin:0;padding:6px 12px;font-size:.88rem}
button.link{background:none;border:0;color:var(--muted);padding:6px 4px;font-size:.82rem}button.link:hover{color:var(--fg)}
.adm{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.adm button{white-space:nowrap}.adm form{display:contents}.adm button{margin:0;padding:3px 9px;font-size:.76rem}
details.how{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin:6px 0 0}
details.how summary{cursor:pointer;color:var(--accent);font-weight:600;font-size:.92rem}details.how p{color:var(--muted);margin:8px 0 2px;font-size:.92rem}
form.rej{display:flex;align-items:center;gap:10px;margin:8px 0}form.rej button{margin:0;padding:4px 12px;font-size:.85rem}
@media (max-width:520px){h1{font-size:1.3rem}nav a{padding:8px 6px;font-size:.88rem;flex:0 1 auto}nav a:has(b){flex:1}.long{display:none}nav{flex-wrap:nowrap}.brand small{display:none}}
"""


def page(body):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>Trials</title><style>{CSS}</style></head>'
            f'<body><main><div class="brand"><div class="logo">🎬</div><div><b>Trial Shows</b><small>Keep it or drop it - you decide</small></div></div>'
            f'{body}</main></body></html>')


DEEP_LINK = re.compile(r"(movie:)?\d+")   # a trial's state key, as the artwork QR codes link to it


def deep_link(t):
    return t if t and DEEP_LINK.fullmatch(t) else None


def render_login(msg="", t=None):
    err = f'<p class="note">{html.escape(msg)}</p>' if msg else ""
    keep = f'<input type="hidden" name="t" value="{t}">' if deep_link(t) else ""
    return page('<div class="login"><h1>Sign in</h1><p class="lead">Use your Jellyfin username and password to vote.</p>'
                f'{err}<form method="post" action="/login"><label>Username<input name="username" autocomplete="username"></label>'
                '<label>Password<input type="password" name="password" autocomplete="current-password"></label>'
                f'{keep}<button type="submit">Sign in</button></form></div>')


def trials_view(cfg, c):
    st = state_mod.load(cfg.state_path)
    active = [rec for rec in st["shows"].values() if rec.get("status") == "active"]
    index = c.jellyfin.series_index()
    movies = c.jellyfin.movie_index() if any(r.get("media") == "movie" for r in active) else {}
    rows = [(rec, (movies if rec.get("media") == "movie" else index).get(rec["path"].rstrip("/"))) for rec in active]
    return st, rows


def nav(cfg, user, here):
    links = [("/", "🗳️ On trial"), ("/rate", '👍 Rate<span class="long"> what you watched</span>')]
    if cfg.is_admin(user):
        links.append(("/admin/backup.zip", '⬇️<span class="long"> Download user backup</span>'))
    tabs = "".join(f'<a href="{h}">{"<b>" + l + "</b>" if h == here else l}</a>' for h, l in links)
    return (f'<nav>{tabs}<form method="post" action="/logout" class="out">'
            f'<button title="Signed in as {html.escape(user["name"])}">Sign out</button></form></nav>')


def vote_form(action, iid, value, label, on, cls=""):
    return (f'<form class="inline" method="post" action="{action}"><input type="hidden" name="item" value="{iid}">'
            f'<input type="hidden" name="value" value="{value}"><button class="{"on " if on else ""}{value} {cls}">{label}</button></form>')


def votes(action, iid, mine, up, down):
    out = vote_form(action, iid, "up", up, mine is True) + vote_form(action, iid, "down", down, mine is False)
    if mine is not None:
        out += vote_form(action, iid, "clear", "✕ Clear", False, "link")
    return f'<div class="votes">{out}</div>'


def recent_titles(c, user):
    """the user's recently watched movies and shows (episodes rolled up to their show)"""
    out = {}
    for it in c.jellyfin.recently_played(user["id"]):
        if it.get("Type") == "Episode" and it.get("SeriesId"):
            out.setdefault(it["SeriesId"], (it.get("SeriesName") or "?", "📺"))
        elif it.get("Type") == "Movie":
            out.setdefault(it["Id"], (f"{it.get('Name')} ({it.get('ProductionYear') or '?'})", "🎬"))
    return out


def render_rate(cfg, c, user):
    pub = cfg.jellyfin_public_url.rstrip("/")
    cards = []
    for iid, (title, icon) in recent_titles(c, user).items():
        mine = c.jellyfin.likes(iid, user["id"])
        e = html.escape(iid)
        cards.append(f'<div class="card"><img src="{pub}/Items/{e}/Images/Primary?maxHeight=216" alt="" loading="lazy">'
                     f'<div class="meta"><h2><a href="{pub}/web/#/details?id={e}">{html.escape(title)}</a></h2>'
                     f'<small>{icon} {"Movie" if icon == "🎬" else "Show"}</small>'
                     f'{votes("/rate", e, mine, "👍 Liked it", "👎 Not for me")}</div></div>')
    body = (nav(cfg, user, "/rate") + '<div class="head"><h1>Rate what you watched</h1>'
            f'<span class="count">{len(cards)} recent</span></div><p class="lead">A quick 👍/👎 on what you watched '
            'lately helps decide what stays on the server.</p>')
    return page(body + (f'<div class="grid">{"".join(cards)}</div>' if cards else '<p class="note">Nothing watched recently.</p>'))


def latest_backup(cfg):
    try:
        days = sorted(d for d in os.listdir(cfg.backups_dir) if d[:4].isdigit() and os.path.isdir(os.path.join(cfg.backups_dir, d)))
    except FileNotFoundError:
        return None
    return os.path.join(cfg.backups_dir, days[-1]) if days else None


def zip_dir(path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(path):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.join(os.path.basename(path), os.path.relpath(full, path)))
    return buf.getvalue()


def _deadline(cfg, rec):
    if not rec.get("window_start"):
        return "downloading - voting opens when it's here"
    end = parse(rec["window_start"]) + timedelta(days=cfg.window_days)
    days = max(0, (end - datetime.now(timezone.utc)).days)
    return f"vote by {end.strftime('%a %d %b')} ({days} day{'s' if days != 1 else ''} left)"


def render_page(cfg, c, user):
    st, rows = trials_view(cfg, c)
    admin = cfg.is_admin(user)
    pub = cfg.jellyfin_public_url.rstrip("/")
    cards = []
    for rec, jf in rows:
        tags = ('<span class="tag">🎬 movie</span>' if rec.get("media") == "movie" else "") \
            + ('<span class="tag">requested</span>' if rec.get("kind") == "request" else "")
        over, key = "", html.escape(trial_key(rec))
        if admin:
            if rec.get("override"):
                over = f'<small class="over">Overruled by the admins: {rec["override"]["verdict"]} (applying)</small>'
            else:
                over = '<div class="adm">' + "".join(
                    f'<form class="inline" method="post" action="/override"><input type="hidden" name="key" value="{key}">'
                    f'<input type="hidden" name="verdict" value="{v}"><button class="admin">{l}</button></form>'
                    for v, l in (("keep", "✅ Admin: keep"), ("drop", "🗑️ Admin: drop"))) + '</div>'
        due = f'<small class="due">{html.escape(_deadline(cfg, rec))}</small>'
        if not jf:
            cards.append(f'<div class="card" id="t-{key}"><div class="ph">⏳</div><div class="meta">'
                         f'<h2>{html.escape(rec["title"])}</h2>{tags}{due}{over}</div></div>')
            continue
        iid = html.escape(jf["Id"])
        mine = c.jellyfin.likes(jf["Id"], user["id"])
        dry = f'<small class="dry">Current outcome: {html.escape(rec["dry_run"])}</small>' if rec.get("dry_run") else ""
        cards.append(f'<div class="card" id="t-{key}"><img src="{pub}/Items/{iid}/Images/Primary?maxHeight=216" alt="" loading="lazy">'
                     f'<div class="meta"><h2><a href="{pub}/web/#/details?id={iid}">{html.escape(rec["title"])}</a></h2>'
                     f'{tags}{due}{dry}{votes("/vote", iid, mine, "👍 Keep it", "👎 Drop it")}{over}</div></div>')
    body = nav(cfg, user, "/") + (
        f'<div class="head"><h1>On Trial</h1><span class="count">{len(cards)} on trial</span></div>'
        f'<p class="lead">Hi {html.escape(user["name"])} - vote 👍 keep or 👎 drop on each one before its time runs out.</p>'
        f'<details class="how"><summary>How voting works</summary><p>These are on a {cfg.window_days}-day trial: '
        f'brand-new shows (the first {cfg.trial_episodes} episodes, and more as people keep watching), new movies, and requests the admins sent here. Vote to keep each one '
        'permanently (future seasons included) or drop it - the majority of people who tried it decides. ♥ Favorite in '
        'Jellyfin counts as two 👍. If you watch but don\'t vote, finishing it counts as a keep. '
        'The admins can overrule a result.</p></details>')
    body += f'<div class="grid">{"".join(cards)}</div>' if cards else '<p class="note">No shows on trial right now.</p>'
    if admin:
        rejected = [r for r in st["shows"].values() if r.get("status") == "rejected" and r.get("tvdb")]
        if rejected:
            body += (f'<details class="how"><summary>Rejected shows ({len(rejected)}) - admins</summary>' + "".join(
                f'<form method="post" action="/unreject" class="rej"><input type="hidden" name="tvdb" value="{r["tvdb"]}">'
                f'<span>{html.escape(r["title"])}</span> <button>Allow again</button></form>' for r in rejected) + '</details>')
    return page(body)


def make_server(cfg, c, host="0.0.0.0", port=None, on_override=None):
    sessions, lock = {}, threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body="", ctype="text/html; charset=utf-8", headers=()):
            data = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _redirect(self, headers=(), to="/"):
            self._send(303, "", headers=[("Location", to), *headers])

        def _token(self):
            morsel = cookies.SimpleCookie(self.headers.get("Cookie", "")).get("trials_session")
            return morsel.value if morsel else None

        def _user(self):
            return sessions.get(self._token())

        def _form(self):
            n = int(self.headers.get("Content-Length") or 0)
            return {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode()).items()}

        def _handle_get(self):
            url = urllib.parse.urlsplit(self.path)
            path, t = url.path, deep_link(urllib.parse.parse_qs(url.query).get("t", [None])[0])
            if path == "/healthz":
                return self._send(200, "ok", "text/plain")
            user = self._user()
            if path not in ("/", "/rate", "/admin/backup.zip"):
                return self._send(404, "not found", "text/plain")
            if not user:
                return self._send(200, render_login(t=t))
            if t and path == "/":   # the browser scrolls to + highlights that card (CSS :target)
                return self._redirect(to=f"/#t-{t}")
            if path == "/rate":
                return self._send(200, render_rate(cfg, c, user))
            if path == "/admin/backup.zip":
                if not cfg.is_admin(user):
                    return self._send(403, "admins only", "text/plain")
                snap = latest_backup(cfg)
                if not snap:
                    return self._send(404, "no backup yet", "text/plain")
                name = f"userdata-{os.path.basename(snap)}.zip"
                return self._send(200, zip_dir(snap), "application/zip",
                                  [("Content-Disposition", f'attachment; filename="{name}"')])
            self._send(200, render_page(cfg, c, user))

        def _handle_post(self):
            form, path = self._form(), urllib.parse.urlsplit(self.path).path
            if path == "/login":
                user = c.jellyfin.authenticate(form.get("username", ""), form.get("password", ""))
                t = deep_link(form.get("t"))
                if not user:
                    return self._send(200, render_login("Wrong username or password.", t))
                token = secrets.token_urlsafe(24)
                with lock:
                    sessions[token] = user
                return self._redirect([("Set-Cookie", f"trials_session={token}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=2592000")],
                                      to=f"/#t-{t}" if t else "/")
            user = self._user()
            if not user:
                return self._redirect()
            if path == "/logout":
                with lock:
                    sessions.pop(self._token(), None)
                return self._redirect([("Set-Cookie", "trials_session=; Path=/; Max-Age=0")])
            if path == "/vote":
                value = {"up": True, "down": False, "clear": None}.get(form.get("value"), "bad")
                allowed = {jf["Id"] for _, jf in trials_view(cfg, c)[1] if jf}
                if value == "bad" or form.get("item") not in allowed:
                    return self._send(400, "not a trial show", "text/plain")
                c.jellyfin.set_like(form["item"], user["id"], value)
                return self._redirect()
            if path == "/rate":
                value = {"up": True, "down": False, "clear": None}.get(form.get("value"), "bad")
                if value == "bad" or form.get("item") not in recent_titles(c, user):
                    return self._send(400, "not something you watched recently", "text/plain")
                c.jellyfin.set_like(form["item"], user["id"], value)
                return self._redirect(to="/rate")
            if path == "/override":
                if not cfg.is_admin(user):
                    return self._send(403, "admins only", "text/plain")
                verdict = form.get("verdict")
                if verdict not in ("keep", "drop"):
                    return self._send(400, "bad verdict", "text/plain")
                with state_mod.locked(cfg.state_path) as st:
                    rec = st["shows"].get(form.get("key", ""))
                    if not rec or rec.get("status") != "active":
                        return self._send(400, "not an active trial", "text/plain")
                    rec["override"] = {"verdict": verdict, "by": user["name"], "at": datetime.now(timezone.utc).isoformat()}
                if on_override:
                    on_override()
                return self._redirect()
            if path == "/unreject":
                if not cfg.is_admin(user):
                    return self._send(403, "admins only", "text/plain")
                tvdb = int(form.get("tvdb") or 0)
                with state_mod.locked(cfg.state_path) as st:
                    if st["shows"].get(str(tvdb), {}).get("status") == "rejected":
                        if tvdb in st["rejected"]:
                            st["rejected"].remove(tvdb)
                        st["shows"].pop(str(tvdb), None)
                return self._redirect()
            self._send(404, "not found", "text/plain")

        def do_GET(self):
            try:
                self._handle_get()
            except Exception as e:
                print(f"trials web error on {self.command} {self.path}: {e}", flush=True)
                self._send(503, page('<h1>Trial Shows</h1><p class="lead">Jellyfin or Sonarr is unreachable right now - try again in a minute.</p>'))

        def do_POST(self):
            try:
                self._handle_post()
            except Exception as e:
                print(f"trials web error on {self.command} {self.path}: {e}", flush=True)
                self._send(503, page('<h1>Trial Shows</h1><p class="lead">Jellyfin or Sonarr is unreachable right now - try again in a minute.</p>'))

    return ThreadingHTTPServer((host, cfg.port if port is None else port), Handler)
