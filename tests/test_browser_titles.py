"""Keep browser entry tabs named after the app, except the approved home title."""

from pathlib import Path
import re

import pytest


ROOT = Path(__file__).resolve().parents[1]

# The owner approved this home-page title on 2026-10-26 ("publish as drafted").
HOME_TITLE = "Black-Bar: Local Redaction for PDFs, Office Files &amp; Images"


@pytest.mark.parametrize("page", [
    "site/walkthrough/index.html",
    "site/demo/index.html",
    "frontend/index.html",
])
def test_browser_title_is_app_name(page):
    html = (ROOT / page).read_text(encoding="utf-8")
    assert re.findall(r"<title>(.*?)</title>", html, re.DOTALL) == ["Black-Bar"]


def test_home_title_is_approved_seo_title():
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    assert re.findall(r"<title>(.*?)</title>", html, re.DOTALL) == [HOME_TITLE]
