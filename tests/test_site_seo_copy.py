"""The home page carries the SEO copy the owner approved on 2026-10-26, verbatim."""

from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TITLE = "Black-Bar: Local Redaction for PDFs, Office Files & Images"
DESCRIPTION = (
    "Black-Bar removes sensitive text from PDF, Word, PowerPoint, Excel, HTML, "
    "Markdown and image files on your own machine, then checks that it's really gone."
)
INTRO = (
    "Black-Bar is a redaction app you run on your own computer. It finds names, "
    "addresses, amounts, account numbers and other sensitive details in PDF, Word, "
    "PowerPoint, Excel, HTML, Markdown and image files, and you accept or reject each "
    "one. It then deletes the text from the file itself and destroys the image pixels "
    "under every box, rather than drawing a black rectangle over it. Before any export, "
    "independent extractors re-read the result, and if anything you redacted can still "
    "be recovered, the export is refused."
)


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.meta = {}
        self.paragraphs = []
        self._in_title = False
        self._p = None
        self._main_seen = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content")
        elif tag == "p":
            self._p = []

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "p" and self._p is not None:
            self.paragraphs.append(" ".join("".join(self._p).split()))
            self._p = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._p is not None:
            self._p.append(data)


def _page():
    p = _Page()
    p.feed((ROOT / "site/index.html").read_text(encoding="utf-8"))
    return p


def test_titles():
    p = _page()
    assert p.title == TITLE
    assert p.meta["og:title"] == TITLE
    assert p.meta["twitter:title"] == TITLE


def test_descriptions():
    p = _page()
    for key in ("description", "og:description", "twitter:description"):
        assert p.meta[key] == DESCRIPTION


def test_opening_paragraph_is_first_paragraph():
    assert _page().paragraphs[0] == INTRO
