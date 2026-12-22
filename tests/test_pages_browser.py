"""The built pages in headless Chromium at 1280 and 375 px. Run with ``pytest -m browser``; skipped without Playwright.

Needs ``playwright`` (and ``playwright install chromium``) and ``axe-playwright-python``, which ships axe-core, so
nothing is fetched at test time. Known defects are strict xfails in ``KNOWN`` so each one is tracked, and a fix
turns its xfail into a failure until the entry is removed.

``docs/`` holds the queue and health pages as last committed; the deploy rebuilds them. To check what is
published, point the gate at the site: ``BCI_PAGES_URL=https://bci.kanopia.org pytest -m browser``.
"""

from __future__ import annotations

import functools
import os
import pathlib
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import pytest

pytestmark = pytest.mark.browser
sync_api = pytest.importorskip("playwright.sync_api")
axe_api = pytest.importorskip("axe_playwright_python.sync_playwright")

DOCS = pathlib.Path(__file__).resolve().parents[1] / "docs"
PAGES = ["index", "about", "label_queue_dashboard", "model_health_dashboard", "tree-map", "tree-map-workflow", "input-data"]
WIDTHS = [1280, 375]
# the thumbnail folder exists only on Pages
IGNORED_PATHS = ("/thumbs/",)
# the tree map's sign-in and map tiles are third-party and not under test
IGNORED_CONSOLE = ("Failed to load resource",)
BLOCKING = {"serious", "critical"}
# (page, width, check) -> reason, for defects this gate found and the branch did not fix
KNOWN: dict[tuple[str, int, str], str] = {}
LIVE = os.environ.get("BCI_PAGES_URL", "").rstrip("/")
# rebuilt at deploy, so the copy in docs/ predates the current stylesheet
REBUILT_AT_DEPLOY = {"label_queue_dashboard", "model_health_dashboard"}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def base():
    if LIVE:
        yield LIVE
        return
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DOCS)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except sync_api.Error:
            pytest.skip("Chromium is not installed: playwright install chromium")
        yield b
        b.close()


@pytest.fixture(scope="module")
def visits(base, browser):
    """Each (page, width) is loaded once; the checks read what it recorded."""
    cache: dict = {}

    def visit(name, width):
        if (name, width) not in cache:
            page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme="light")
            seen = {"errors": [], "failed": [], "page": page}
            page.on("pageerror", lambda e: seen["errors"].append(str(e)))
            page.on("console", lambda m: seen["errors"].append(m.text) if m.type == "error" else None)
            page.on("requestfailed", lambda r: seen["failed"].append(f"{r.url} {r.failure}"))
            page.on("response", lambda r: seen["failed"].append(f"{r.url} {r.status}") if r.status >= 400 else None)
            page.goto(f"{base}/{name}.html", wait_until="networkidle")
            seen["base"] = base
            cache[(name, width)] = seen
        return cache[(name, width)]

    yield visit
    for seen in cache.values():
        seen["page"].close()


def _same_origin_failures(seen):
    keep = []
    for line in seen["failed"]:
        parts = urlsplit(line.split(" ")[0])
        if f"{parts.scheme}://{parts.netloc}" == seen["base"] and not parts.path.startswith(IGNORED_PATHS):
            keep.append(line)
    return keep


def _known(request, name, width, check):
    reason = KNOWN.get((name, width, check))
    if reason:
        request.applymarker(pytest.mark.xfail(strict=True, reason=reason))


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", PAGES)
def test_the_page_loads_without_console_errors_or_failed_requests(request, visits, name, width):
    _known(request, name, width, "load")
    seen = visits(name, width)
    errors = [e for e in seen["errors"] if not e.startswith(IGNORED_CONSOLE)]
    assert errors == []
    assert _same_origin_failures(seen) == []


@pytest.mark.parametrize("name", PAGES)
def test_the_page_does_not_scroll_sideways_at_375(request, visits, name):
    _known(request, name, 375, "scroll")
    wide = visits(name, 375)["page"].evaluate(
        "() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    assert wide[0] <= wide[1], f"scrollWidth {wide[0]} > viewport {wide[1]}"


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", PAGES)
def test_axe_finds_no_serious_or_critical_violation(request, visits, name, width):
    _known(request, name, width, "axe")
    results = axe_api.Axe().run(visits(name, width)["page"])
    found = [
        f"{v['id']} ({v['impact']}): {n['target']}"
        for v in results.response["violations"]
        if v["impact"] in BLOCKING
        for n in v["nodes"]
    ]
    assert found == []


@pytest.mark.parametrize("name", PAGES)
def test_every_panel_open_fits_a_320px_screen_and_passes_axe(request, visits, name):
    """Closed panels hide their tables and filters from the checks above; 320px is the WCAG reflow width."""
    if name in REBUILT_AT_DEPLOY and not LIVE:
        pytest.skip("docs/ copy predates the stylesheet: set BCI_PAGES_URL to check the published page")
    _known(request, name, 320, "open")
    page = visits(name, 320)["page"]
    page.evaluate("() => document.querySelectorAll('details').forEach(d => { d.open = true })")
    wide = page.evaluate("() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    assert wide[0] <= wide[1], f"scrollWidth {wide[0]} > viewport {wide[1]}"
    found = [
        f"{v['id']} ({v['impact']}): {n['target']}"
        for v in axe_api.Axe().run(page).response["violations"]
        if v["impact"] in BLOCKING
        for n in v["nodes"]
    ]
    assert found == []
