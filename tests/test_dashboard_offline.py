"""The dashboard contacts nobody: not when it is built, and not when it is
opened. Chart.js is in the package, as released, with its licences."""

import hashlib
import re
import socket
from pathlib import Path

import pytest

from dashboard_helpers import node, read_page  # noqa: F401  (node is a fixture)
from rapid_mmm import dashboard

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    """Business F's dashboard, built with every outgoing connection blocked."""
    def refuse(*args, **kwargs):
        raise AssertionError(f"tried to connect: {args[1:]}")

    with pytest.MonkeyPatch.context() as m:
        for name in ("connect", "connect_ex", "sendto"):
            m.setattr(socket.socket, name, refuse)
        m.setattr(socket, "getaddrinfo", refuse)
        return dashboard.build(str(ROOT / "data" / "business_f"), tmp_path_factory.mktemp("offline"))


def test_the_page_opens_and_draws_with_the_network_blocked(node, page):  # noqa: F811
    """read_page fails on any request a script makes (tests/js/page_text.js)."""
    got = read_page(node, page)
    assert got["chart_library"] == "4.6.2"
    assert sum(len(tab["charts"]) for tab in got["tabs"].values()) > 5


@pytest.mark.parametrize("request_", [
    'fetch("https://example.com/a")', 'new XMLHttpRequest()', 'navigator.sendBeacon("https://example.com/a")',
    'new WebSocket("wss://example.com")', 'new Image()',
    'document.createElement("img").src = "https://example.com/a.png"',
    'document.createElement("script").setAttribute("src", "https://example.com/a.js")',
    'document.createElement("link").setAttribute("href", "https://example.com/a.css")'])
def test_a_page_that_makes_a_request_is_caught(node, page, tmp_path, request_):  # noqa: F811
    bad = tmp_path / "index.html"
    html = page.read_text(encoding="utf-8")
    bad.write_text(html.replace("</body>", f"<script>\n{request_};\n</script>\n</body>"), encoding="utf-8")
    with pytest.raises(AssertionError, match="network: "):
        read_page(node, bad)


def test_the_browser_is_told_to_block_every_request(page):
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', page.read_text(encoding="utf-8")).group(1)
    assert "default-src 'none'" in csp
    assert "http" not in csp and "*" not in csp and "connect-src" not in csp


def test_the_library_is_the_released_file_with_its_licences_in_the_page(page):
    lines = (dashboard.CHART_JS / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    listed = dict(reversed(line.split()) for line in lines if not line.startswith("#"))
    assert set(listed) == {p.name for p in dashboard.CHART_JS.iterdir()} - {"SHA256SUMS"}
    for name, want in listed.items():
        assert hashlib.sha256((dashboard.CHART_JS / name).read_bytes()).hexdigest() == want, name
    html = page.read_text(encoding="utf-8")
    for name in ("LICENSE-chartjs.txt", "LICENSE-kurkle-color.txt"):
        assert (dashboard.CHART_JS / name).read_text(encoding="utf-8").strip() in html, name


def test_the_library_cannot_close_its_script_tag():
    code = dashboard.chart_library()
    assert "</script" not in code.lower() and "<!--" not in code
    assert code.count("*/") >= 3          # my notice, and the two in the library


def test_the_wheel_carries_the_library_and_both_licences():
    pytest.importorskip("hatchling")
    from test_packaging import PYPROJECT, built_paths
    folder = "src/rapid_mmm/dashboard_assets/chartjs/"
    wheel = built_paths(ROOT)["wheel"]
    for name in ("chart.umd.min.js", "LICENSE-chartjs.txt", "LICENSE-kurkle-color.txt", "SHA256SUMS"):
        assert folder.removeprefix("src/") + name in wheel, name
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for name in ("LICENSE-chartjs.txt", "LICENSE-kurkle-color.txt"):
        assert folder + name in PYPROJECT["project"]["license-files"] and folder + name in notices
