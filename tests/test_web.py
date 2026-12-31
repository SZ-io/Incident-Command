"""The game page and its static files (game and accounts specs).

The behavior of the screens is checked by hand.
"""

import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.api.pictures import PICTURES
from app.game import ITEMS, MEDALS, SECRETS
from app.main import app
from app.web import STATIC

CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; "
    "connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'; require-trusted-types-for 'script'"
)
CONTENT_TYPES = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
}
LINKS = {
    ".html": r'(?:href|src)="([^"]+)"',
    ".css": r'url\("?([^")]+)"?\)|@import\s+"([^"]+)"',
    ".js": r'(?:from|import)\s*\(?\s*"([^"]+)"',
}
OUTSIDE_URL = re.compile(r"\w+://|[\"'(=]\s*//\w")
# The one name that looks like an address. createElementNS needs it, and loads nothing.
SVG_NAMESPACE = '"http://www.w3.org/2000/svg"'
WRITES_HTML = re.compile(
    r"innerHTML|outerHTML|insertAdjacentHTML|document\s*\.\s*write|DOMParser"
    r"|createContextualFragment|setHTMLUnsafe|\beval\b|new\s+Function"
)
# The login token lives in api.js only, and the password is never cut or logged.
TOKEN = re.compile(r"Authorization|incident-command-login")
FORBIDDEN = re.compile(
    r"localStorage|minLength|maxLength|\bconsole\s*\.", re.IGNORECASE
)
# What the browser may keep for the next visit: only whether the sounds are off.
MUTE_KEY = 'const MUTED = "incident-command-muted";'
MUTE_SETTING = re.compile(r"localStorage\.(?:getItem\(MUTED\)|setItem\(MUTED, )")
ACTIVE_SVG = re.compile(r"<script|<foreignObject|href|\bon\w+\s*=", re.IGNORECASE)
SOURCES = sorted(p for p in STATIC.rglob("*") if p.suffix in LINKS)
SCRIPTS = [p for p in SOURCES if p.suffix == ".js"]


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


def links(path: Path) -> list[str]:
    """The files that a page, stylesheet or script loads, as server paths."""
    found = re.findall(LINKS[path.suffix], path.read_text(encoding="utf-8"))
    names = ["".join(match) for match in found]
    folder = f"/static/{path.relative_to(STATIC).parent.as_posix()}/"
    return [
        name if name.startswith("/") else folder.replace("/./", "/") + name
        for name in names
    ]


def test_page_and_its_headers(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["content-security-policy"] == CSP
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-cache"
    assert response.text == (STATIC / "index.html").read_text(encoding="utf-8")


def test_page_has_nothing_inline():
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<style|\sstyle=|\son\w+=", page)
    assert re.findall(r"<script[^>]*>[^<]*", page) == [
        '<script type="module" src="/static/app.js">'
    ]


def test_linked_files_load_with_the_right_type(client):
    urls = {url for path in SOURCES for url in links(path)}
    assert {url.rsplit("/", 1)[1] for url in urls} >= {
        "style.css",
        "app.js",
        "api.js",
        "screens.js",
    }
    assert sum(url.endswith(".woff2") for url in urls) == 5
    for url in urls:
        response = client.get(url)
        assert response.status_code == 200, url
        expected = CONTENT_TYPES[Path(url).suffix]
        assert response.headers["content-type"].split(";")[0] == expected, url
        assert response.headers["cache-control"] == "no-cache", url
        known = {"If-None-Match": response.headers["etag"]}
        again = client.get(url, headers=known)
        assert (again.status_code, again.content) == (304, b""), url
        assert again.headers["cache-control"] == "no-cache", url


def test_every_font_is_linked_and_is_woff2():
    fonts = {f"/static/fonts/{p.name}" for p in STATIC.glob("fonts/*.woff2")}
    assert fonts == set(links(STATIC / "style.css"))
    for path in STATIC.glob("fonts/*.woff2"):
        assert path.read_bytes()[:4] == b"wOF2"
    assert (STATIC / "fonts/LICENSE.txt").exists()


@pytest.mark.parametrize(
    "url",
    ["/static/routes.py", "/static/../routes.py", "/static/%2e%2e/routes.py"],
)
def test_python_files_are_not_served(client, url):
    assert client.get(url).status_code == 404
    assert not list(STATIC.rglob("*.py"))


def test_every_medal_and_picture_has_a_drawing(client):
    medals = {"hidden", *(medal.id for medal in MEDALS)}
    drawings = {f"medals/{id}.svg" for id in medals}
    drawings |= {f"pictures/{id}.svg" for id, _name in PICTURES}
    drawings |= {
        f"pictures/{thing.id}.svg"
        for thing in (*ITEMS, *SECRETS)
        if thing.kind == "picture"
    }
    files = {p.relative_to(STATIC).as_posix() for p in STATIC.glob("*/*.svg")}
    assert files == drawings
    for name in drawings:
        response = client.get(f"/static/{name}")
        assert response.status_code == 200, name
        assert response.headers["content-type"] == "image/svg+xml", name
        assert not ACTIVE_SVG.search(response.text), name


@pytest.mark.parametrize(
    "bad",
    ["<script>", '<a href="x">', '<use xlink:href="#x"/>', '<svg onload="x">'],
)
def test_active_drawings_are_caught(bad):
    assert ACTIVE_SVG.search(bad)


def test_every_frame_has_a_style():
    style = (STATIC / "style.css").read_text(encoding="utf-8")
    for thing in (*ITEMS, *SECRETS):
        if thing.kind == "frame":
            assert re.search(rf"^\.{thing.id}\{{box-shadow:", style, re.MULTILINE), (
                thing.id
            )


HIDDEN = [medal for medal in MEDALS if medal.secret] + list(SECRETS)
NAME_WORDS = ["fired", "boss", "legend"]
# Also the words of docs/mockup/story-map.html, which are not those of the app.
RULE_WORDS = ["original medals", "different ways", "with rank c", "get rank c"]


def named_secrets(text: str) -> list[str]:
    """What this text says about a secret. A line break or capitals hide nothing."""
    text = " ".join(text.replace("\u2019", "'").lower().split())
    rules = [secret.rule.lower() for secret in HIDDEN]
    return [words for words in [*NAME_WORDS, *RULE_WORDS, *rules] if words in text]


def test_the_browser_files_do_not_name_a_secret():
    assert all(named_secrets(secret.name) for secret in HIDDEN)
    assert all(named_secrets(secret.rule) for secret in HIDDEN)
    for path in STATIC.rglob("*"):
        if path.suffix in {".js", ".css", ".html", ".svg", ".txt"}:
            text = f"{path.name} {path.read_text(encoding='utf-8')}"
            assert not named_secrets(text), path.name


@pytest.mark.parametrize(
    "bad",
    [
        "// You're fired",
        '.stamp::after{content:"YOU\u2019RE FIRED"}',
        "const effects = { theBoss: flicker }",
        ".legend{color:gold}",
        "/* Finish a run\n   with rank C */",
        "Get rank C in three different ways",
        "Earn the nine original medals",
    ],
)
def test_a_named_secret_is_caught(bad):
    assert named_secrets(bad)


@pytest.mark.parametrize("name", ["story-map.html", "store.html"])
def test_the_design_files_are_not_served(client, name):
    urls = [f"/{name}", f"/static/{name}", f"/docs/mockup/{name}", f"/mockup/{name}"]
    urls += [f"/static/../../../docs/mockup/{name}"]
    urls += [f"/static/%2e%2e/%2e%2e/%2e%2e/docs/mockup/{name}"]
    for url in urls:
        assert client.get(url).status_code == 404, url


def has_outside_url(text: str) -> bool:
    return bool(OUTSIDE_URL.search(text.replace(SVG_NAMESPACE, '""')))


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_no_outside_url(path):
    assert not has_outside_url(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "bad",
    [
        'href="https://a.example/x"',
        'src="//a.example/x"',
        "url(//a.example/x)",
        'const XHTML = "http://www.w3.org/1999/xhtml"',
        'import "http://www.w3.org/2000/svg/x.js"',
        "url(http://www.w3.org/2000/svg)",
    ],
)
def test_outside_url_is_caught(bad):
    assert has_outside_url(bad)


def test_only_the_svg_namespace_is_allowed():
    assert not has_outside_url(f"const SVG = {SVG_NAMESPACE};")
    assert has_outside_url(f'const SVG = {SVG_NAMESPACE}; load("http://a.example")')


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_scripts_never_write_html(path):
    assert not WRITES_HTML.search(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "bad",
    [
        "win.innerHTML = text",
        "win.outerHTML = text",
        'win.insertAdjacentHTML("beforeend", text)',
        "document.write(text)",
        "new DOMParser()",
        "range.createContextualFragment(text)",
        "win.setHTMLUnsafe(text)",
        "eval(text)",
        "new Function(text)",
    ],
)
def test_html_writing_is_caught(bad):
    assert WRITES_HTML.search(bad)


def test_browser_rules_match_the_server():
    script = (STATIC / "app.js").read_text(encoding="utf-8")

    def constant(name: str) -> str:
        return re.search(rf"^const {name} = (.+);$", script, re.MULTILINE)[1]

    assert constant("USERNAME") == f"/{auth.USERNAME_PATTERN}/"
    assert int(constant("PASSWORD_MIN")) == auth.PASSWORD_MIN
    assert int(constant("PASSWORD_MAX")) == auth.PASSWORD_MAX


def test_only_api_js_knows_the_token():
    knows = {p.name for p in SCRIPTS if TOKEN.search(p.read_text(encoding="utf-8"))}
    assert knows == {"api.js"}


def test_the_browser_caches_no_api_answer():
    script = (STATIC / "api.js").read_text(encoding="utf-8")
    assert script.count("await fetch(") == 1  # every request goes through one function
    assert 'cache: "no-store"' in script


def without_the_mute_setting(name: str, text: str) -> str:
    """The script without its one allowed use of localStorage: one key, in one file."""
    if name != "effects.js" or text.count(MUTE_KEY) != 1:
        return text
    return MUTE_SETTING.sub("", text.replace(MUTE_KEY, ""))


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_scripts_use_nothing_forbidden(path):
    text = without_the_mute_setting(path.name, path.read_text(encoding="utf-8"))
    assert not FORBIDDEN.search(text)


SAVES = f"{MUTE_KEY}\nlocalStorage.setItem(MUTED, value);"


@pytest.mark.parametrize(
    ("name", "text", "allowed"),
    [
        ("effects.js", SAVES, True),
        ("effects.js", f"{SAVES}\nlocalStorage.getItem(MUTED)", True),
        ("app.js", SAVES, False),
        ("api.js", SAVES, False),
        ("effects.js", SAVES.replace("-muted", "-login"), False),
        ("effects.js", f"{SAVES}\nlocalStorage.setItem(OTHER, value)", False),
        ("effects.js", f'{SAVES}\nlocalStorage.setItem("token", value)', False),
        ("effects.js", f"{SAVES}\nlocalStorage.token = value", False),
        ("effects.js", f"{SAVES}\nlocalStorage.setItem(MUTED + name, value)", False),
        ("effects.js", f"{SAVES}\nconst store = localStorage", False),
        ("effects.js", f"{SAVES}\nconsole.log(value)", False),
    ],
)
def test_only_the_mute_setting_may_be_stored(name, text, allowed):
    found = FORBIDDEN.search(without_the_mute_setting(name, text))
    assert (found is None) == allowed


@pytest.mark.parametrize(
    ("pattern", "bad"),
    [
        (TOKEN, "headers.Authorization = token"),
        (TOKEN, 'sessionStorage.getItem("incident-command-login")'),
        (FORBIDDEN, "localStorage.setItem(key, token)"),
        (FORBIDDEN, "input.minLength = 8"),
        (FORBIDDEN, "input.maxLength = 64"),
        (FORBIDDEN, 'input.setAttribute("maxlength", 64)'),
        (FORBIDDEN, "console.log(password)"),
    ],
)
def test_token_leaks_and_forbidden_code_are_caught(pattern, bad):
    assert pattern.search(bad)


@pytest.mark.parametrize("url", ["/health", "/api/stories", "/docs"])
def test_other_routes_still_answer(client, url):
    response = client.get(url)
    assert response.status_code == 200
    assert "content-security-policy" not in response.headers
