"""Generate the committed common-word set used by the precision filter.

A token OUTSIDE this set is "distinctive" (a rare surname / coined org name)
and may be a real entity; a token INSIDE it is common English (a defined term
or section-heading word). Materialized from spaCy en_core_web_md's known
vocabulary (equivalent to `lexeme.is_oov` inverted) so the filter works in
every detection mode without loading spaCy — and ships gzipped.

Run:  .venv/bin/python scripts/devtools/corpus/gen_common_words.py
"""
from __future__ import annotations
import gzip, os
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "src/redactor/detection/data/common_words.txt.gz"


def main() -> None:
    import spacy
    nlp = spacy.load("en_core_web_md", exclude=["lemmatizer", "tagger", "parser", "attribute_ruler"])
    words = sorted({
        s for key in nlp.vocab.vectors
        if (s := nlp.vocab.strings[key]).isalpha() and s.islower() and 3 <= len(s) <= 20
    })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt", encoding="utf-8") as f:
        f.write("\n".join(words) + "\n")
    print(f"wrote {len(words)} words -> {OUT} ({os.path.getsize(OUT)} bytes gz)")


if __name__ == "__main__":
    main()
