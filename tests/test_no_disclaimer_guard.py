"""No-disclaimer guard (house rules Rule 24, owner, 2026-10-13).

Scans every tracked text file, and the text of every tracked PDF (via pdftotext),
for disclaimer-type safeguards in English and Korean. Only two sections
are exempt, because they define the ban: AGENTS.md under the exact heading
'### Attorney rule' and CONSTITUTION.md under the exact heading
'## No-disclaimer rule (absolute, owner, 2026-10-13)'. Patterns use [ ] so this file does not match itself; at load time every
[ ] / space becomes \\s+ (and [- ] becomes a hyphen or \\s+), so double spaces,
line breaks, NBSP, &nbsp;/&NBSP;/&#160;/&#xa0; and <br> cannot split a phrase. Files are scanned whole, not per line.
Exempt lines are blanked with NUL (not whitespace), so no match can span an exempt section.
"""
import pathlib, re, shutil, subprocess, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_BANNED = ([
    r"not legal[ ]advice",
    r"no legal[ ]advice",
    r"educational[ ](?:use|purposes|practice)[ ]only",
    r"for educational[ ]purposes",
    r"for study[ ]only",
    r"study[ ]aids?[ ]only",
    r"(?:consult|ask|see|contact|talk to|speak (?:to|with)|route to)[ ](?:with[ ])?(?:an?[ ]|your[ ])?(?:licensed[ ]|qualified[ ])?(?:attorney|lawyer)",
    r"not a[ ]substitute for[ ](?:a[ ]|an[ ]|the[ ]|your[ ])?(?:law[ ])?(?:professor|lawyer|attorney|legal)",
    r"always[ ]verify[ ](?:the[ ]|your[ ]|all[ ]|generated[ ])?outputs?",
    r"attorney[- ](?:review|reviewed|approved|approval|sign[- ]?off|signoff|verified)",
    r"(?:not yet|pending)[ ]attorney",
    r"reviewed[ ]by[ ](?:an?[ ])?(?:attorney|lawyer)",
    r"sign[- ]?off[ ]required",
    r"needs?[ ](?:an?[ ])?(?:attorney[ ]|lawyer[ ])?sign[- ]?off",
    r"reviewed[ ]by\s*:",
    r"법률\s*자문이\s*아닙니다",
    r"법률\s*(?:자문|조언)이\s*아님",
    r"법률\s*(?:자문|조언)을\s*대체하지",
    r"(?:교육|학습)\s*목적으로만",
    r"(?:교육|학습)용으로만",
    r"변호사(?:와|에게|와의)?\s*(?:상담|문의)",
    r"not[ ]for[ ]real[ ]documents?",
    r"sample[ ]only",
    r"not[ ]the[ ]real[ ]redactor",
])


def ws(p):
    return p.replace("[- ]", "(?:-|\\s+)").replace("[ ]", "\\s+").replace(" ", "\\s+")


BANNED = re.compile("|".join(ws(p) for p in _BANNED), re.I)
# Public-site surfaces get extra phrases that are fine in internal instructions
# (mydocs/skills say "do not rely on remembered ... lists").
SITE_BANNED = re.compile("|".join(ws(p) for p in [
    r"do[ ]not[ ]rely[ ]on",
    r"don'?t[ ]rely[ ]on",
    r"not[ ]a[ ]substitute[ ]for[ ]the[ ]real[ ]tool",
    r"illustration[ ]only",
]), re.I)
SITE_PREFIXES = ("site/",)
SITE_FILES = {"index.html"}


def is_site(rel):
    return rel in SITE_FILES or rel.startswith(SITE_PREFIXES)
EXEMPT = {"AGENTS.md": "### Attorney rule", "CONSTITUTION.md": "## No-disclaimer rule (absolute, owner, 2026-10-13)"}
TEXT = re.compile(r"\.(?:md|mdx|txt|html?|css|js|mjs|cjs|ts|tsx|jsx|json|jsonc|jsonl|ipynb|vue|svelte|astro|py|toml|ya?ml|sh|tex|svg|xml|csv|webmanifest)$", re.I)
GAP = "\0"  # stands in for exempt lines; not whitespace, so no match can span an exempt section


# HTML spacers that render as whitespace between words; blanked with
# same-length spaces so line numbers stay right. Case-insensitive.
SPACERS = re.compile(r"&nbsp;|&#0*160;|&#x0*a0;|<br\s*/?>", re.I)


def hits_in(rel, text):
    heading = EXEMPT.get(rel)
    text = SPACERS.sub(lambda m: " " * len(m.group(0)), text)
    if heading is not None:
        kept, skip = [], False
        for line in text.split("\n"):
            if line.startswith("#"):
                skip = line.rstrip() == heading
            kept.append(GAP * len(line) if skip else line)
        text = "\n".join(kept)
    lines = text.split("\n")
    pats = [BANNED] + ([SITE_BANNED] if is_site(rel) else [])
    hits = []
    for pat in pats:
        for m in pat.finditer(text):
            n = text.count("\n", 0, m.start()) + 1
            hits.append(f"{rel}:{n}: {' '.join(m.group(0).split())[:120]}")
    return sorted(set(hits))


def tracked(root=ROOT):
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    return [r for r in out.decode().split("\0") if r and (root / r).is_file()]


def scan(root=ROOT):
    hits = []
    for rel in tracked(root):
        if TEXT.search(rel):
            hits += hits_in(rel, (root / rel).read_text(encoding="utf-8", errors="ignore"))
    return hits


def scan_pdfs(root=ROOT):
    hits = []
    for rel in tracked(root):
        if rel.lower().endswith(".pdf"):
            out = subprocess.run(["pdftotext", "-layout", str(root / rel), "-"], capture_output=True, text=True)
            hits += hits_in(rel, out.stdout)
    return hits


class NoDisclaimerGuard(unittest.TestCase):
    def test_no_disclaimer_safeguards_anywhere(self):
        self.assertEqual(scan(), [])

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext (poppler) not installed: tracked PDFs not scanned")
    def test_no_disclaimer_safeguards_in_pdfs(self):
        self.assertEqual(scan_pdfs(), [])

    def test_public_site_surfaces_are_scanned(self):
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        scanned = [r for r in filter(None, out.decode().split("\0")) if TEXT.search(r)]
        self.assertIn("index.html", scanned)
        self.assertIn("site/walkthrough/index.html", scanned)
        self.assertIn("site/index.html", scanned)

    def test_new_phrases_fire(self):
        for rel in ("site/walkthrough/index.html", "site/index.html", "index.html"):
            self.assertTrue(hits_in(rel, "Do " "not rely on it to redact."), rel)
            self.assertTrue(hits_in(rel, "it is not " "for real documents."), rel)
        self.assertTrue(hits_in("README.md", "Not " "for real documents."))

    def test_sample_labels_fire(self):
        for rel in ("site/walkthrough/index.html", "site/index.html", "index.html", "docs/LOCALHOST.md"):
            self.assertTrue(hits_in(rel, "Browser walkthrough · sample " "only"), rel)
            self.assertTrue(hits_in(rel, "Sample walkthrough — not the real " "redactor."), rel)

    def test_whitespace_tolerant(self):
        for probe in ("not\x20\x20legal\x20advice", "not\nlegal\nadvice", "not\u00a0legal\u00a0advice",
                      "not&" "nbsp;legal&" "nbsp;advice", "sample\n   only", "not the\treal  redactor"):
            self.assertTrue(hits_in("README.md", probe), repr(probe))
        self.assertTrue(hits_in("site/index.html", "do  not\n rely\u00a0on it"))

    def test_html_spacers_fire(self):
        for sep in ("&" "NBSP;", "&" "Nbsp;", "&#" "xa0;", "&#" "XA0;", "&#" "x00A0;", "&#" "0160;",
                    "<" "br>", "<" "BR>", "<" "br/>", "<" "br />", "\n<" "br>\n"):
            probe = "not" + sep + "legal" + sep + "advice"
            self.assertTrue(hits_in("README.md", probe), repr(probe))
        self.assertTrue(hits_in("site/walkthrough/index.html", "for illustration<" "br>only"))
        hit = hits_in("site/index.html", "a\nb\nsample<" "br />only")
        self.assertEqual([h.split(":")[1] for h in hit], ["3"])

    def test_site_tool_disclaimers_fire(self):
        for rel in ("site/walkthrough/index.html", "site/index.html", "index.html"):
            self.assertTrue(hits_in(rel, "not a substitute for\n      the real " "tool"), rel)
            self.assertTrue(hits_in(rel, "regular expressions for illustration " "only"), rel)
            self.assertTrue(hits_in(rel, "for illustration\u00a0" "only"), rel)
        self.assertEqual(hits_in("docs/notes.md", "for illustration " "only"), [])

    def test_exempt_section_still_exempt(self):
        text = "# Rules\n## No-disclaimer rule (absolute, owner, 2026-10-13)\nNever write not legal " "advice.\n## Other\nnot legal " "advice\n"
        self.assertEqual([h.split(":")[1] for h in hits_in("CONSTITUTION.md", text)], ["5"])

    def test_hardening_additions_fire(self):
        for probe in ("법률 자문이 " "아닙니다", "교육 목적으" "로만", "변호사와 " "상담", "Needs\n sign" "-off", "needs attorney sign" "off",
                      "Reviewed " "by: X", "attorney " "signoff", "signoff " "required"):
            self.assertTrue(hits_in("README.md", probe), repr(probe))
        for rel in ("a.vue", "a.jsonl", "a.ipynb"):
            self.assertTrue(TEXT.search(rel), rel)

    def test_match_cannot_span_exempt_section(self):
        text = "not\n## No-disclaimer rule (absolute, owner, 2026-10-13)\nx\n## Other\nlegal " "advice\n"
        self.assertEqual(hits_in("CONSTITUTION.md", text), [])


if __name__ == "__main__":
    unittest.main()
