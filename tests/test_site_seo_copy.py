"""Keep the approved home-page search and social metadata consistent."""

from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TITLE = "Black-Bar: Local Redaction for PDFs, Office Files & Images"
DESCRIPTION = (
    "Black-Bar removes sensitive text from PDF, Word, PowerPoint, Excel, HTML, "
    "Markdown and image files on your own machine, then checks that it's really gone."
)


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.meta = {}
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def _page():
    p = _Page()
    p.feed((ROOT / "site/index.html").read_text(encoding="utf-8"))
    return p


def test_titles():
    p = _page()
    assert p.title == "Black-Bar"
    assert p.meta["og:title"] == TITLE
    assert p.meta["twitter:title"] == TITLE


def test_descriptions():
    p = _page()
    for key in ("description", "og:description", "twitter:description"):
        assert p.meta[key] == DESCRIPTION
