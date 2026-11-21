"""Keep browser entry tabs named for the app or the page's purpose."""

from pathlib import Path
import re

import pytest


ROOT = Path(__file__).resolve().parents[1]

# The owner requested a simple browser tab name on 2026-11-10.
HOME_TITLE = "Black-Bar"


@pytest.mark.parametrize("page,title", [
    ("site/how-documents-are-handled/index.html", "Black-Bar"),
    ("site/walkthrough/index.html", "Black-Bar"),
    ("site/demo/index.html", "Black-Bar"),
    ("frontend/index.html", "Black-Bar"),
])
def test_browser_title_matches_page(page, title):
    html = (ROOT / page).read_text(encoding="utf-8")
    assert re.findall(r"<title>(.*?)</title>", html, re.DOTALL) == [title]


def test_home_title_is_short_app_name():
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    assert re.findall(r"<title>(.*?)</title>", html, re.DOTALL) == [HOME_TITLE]
