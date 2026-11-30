"""Bugs found running real filings as text PDFs and scans (made-up values)."""

import subprocess
from functools import lru_cache
from types import SimpleNamespace

import pytest

from redactor.detection.engine import build_engine
from redactor.detection.watchlist import find_term_occurrences
from redactor.models import Category


@lru_cache(maxsize=1)
def _engine():
    return build_engine("deterministic")


def _found(text):
    return [(s.text, s.category) for s in _engine().detect(text)]


def test_table_cells_one_per_line_are_not_a_phone():
    text = "Office\n02-392-3923\n2. Shares\n6.77\n0\n0\n0\n0\n113,715"
    phones = [t for t, c in _found(text) if c is Category.PHONE]
    assert phones == ["02-392-3923"]


def test_phone_still_wraps_after_a_separator():
    assert ("(212) 555-\n0187", Category.PHONE) in _found("Call (212) 555-\n0187 today")


def test_context_found_name_is_redacted_at_every_copy():
    text = "September 3, 2018\nYoung Joon Kim\n[address omitted]\n...\n/s/ Young Joon Kim\nYoung Joon Kim"
    hits = [t for t, c in _found(text) if c is Category.PERSON and t == "Young Joon Kim"]
    assert len(hits) == 3


def test_ocr_punctuation_noise_still_matches_a_repeat():
    text = "Loan Agreement Anapass;, Inc. (Lender) and Lender: Anapass, Inc."
    assert [text[a:b] for a, b in find_term_occurrences(text, "Anapass, Inc.")] == [
        "Anapass;, Inc.", "Anapass, Inc."]


@pytest.mark.parametrize("bare", ["주식회사", "(주)", "Inc."])
def test_bare_legal_form_is_not_a_company(bare):
    assert not any(t.strip() == bare and c is Category.ORG for t, c in _found(f"채무자\n{bare}\n퀀텀포트"))


def test_vault_with_no_safe_fake_falls_back_to_a_black_box(tmp_path, monkeypatch):
    from redactor import service
    from redactor.models import Proposal, ProposalStatus, Source, TextSpan

    class Stuck:
        def protect(self, _):
            pass

        def get_or_create(self, *a, **k):
            raise RuntimeError("could not generate unique pseudonym")

    span = TextSpan(start=0, end=4, text="주식회사", category=Category.ORG, sources=[Source.REGEX])
    state = SimpleNamespace(proposals=[Proposal(id="p", span=span, boxes=[], status=ProposalStatus.ACCEPTED)])
    assert service.build_replacement_map(state, Stuck()) == {"p": None}


def test_auto_ocr_retries_korean_when_osd_guessed_japanese(tmp_path, monkeypatch):
    from redactor.ocr import engine

    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"

    def tsv(conf):
        rows = [f"5\t1\t1\t1\t1\t{i}\t{10 * i}\t10\t8\t8\t{conf}\t단어{i}" for i in range(1, 8)]
        return "\n".join([header, *rows])

    def fake_run(cmd, **_):
        lang = cmd[cmd.index("-l") + 1]
        return subprocess.CompletedProcess(cmd, 0, stdout=tsv(92 if lang == "kor" else 6), stderr="")

    monkeypatch.setattr(engine.subprocess, "run", fake_run)
    monkeypatch.setattr(engine, "_tesseract_languages", lambda: {"kor", "jpn", "eng"})
    settings = engine.get_settings()
    monkeypatch.setattr(settings, "ocr_lang", "auto")
    image = tmp_path / "p.pgm"
    image.write_bytes(b"")
    words = engine._run_tesseract(image, 1.0, "jpn")
    assert len(words) == 7 and min(w.confidence for w in words) > 0.9

    # An explicitly configured language is never second-guessed.
    monkeypatch.setattr(settings, "ocr_lang", "jpn")
    with pytest.raises(engine.OcrError, match="quality is too low"):
        engine._run_tesseract(image, 1.0, "jpn")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Word joins table cells with single line breaks.
        ("Telephone number\n010-1234-5678\nName\nHanbit Bank Co., Ltd. CEO: Minho Park\nPrivate licensed agent",
         [("Hanbit Bank Co., Ltd.", Category.ORG), ("Minho Park", Category.PERSON)]),
        ("Sellers\nPark, Jiwoo\nKim, Minsoo\nPurchaser\nK Holdings Inc.\nMarch 31, 2023",
         [("Kim, Minsoo", Category.PERSON), ("K Holdings Inc.", Category.ORG)]),
        # A wrapped company name stays whole.
        ("Lender: Acme\nHoldings LLC agrees", [("Acme\nHoldings LLC", Category.ORG)]),
    ],
)
def test_spans_stop_at_word_table_cells(text, expected):
    found = _found(text)
    for item in expected:
        assert item in found, (item, found)
    assert not any(t.startswith(("Name", "Minsoo\n")) or t.endswith("Private") for t, _ in found)


def test_indented_html_cell_name_is_found():
    text = " 3. 조합의 최다출자자 \n \n          \n 이채민 \n \n - 조합에 대한 출자지분율(%)"
    assert ("이채민", Category.PERSON) in _found(text)


def test_correction_table_headers_are_not_people():
    found = _found("4. 정정사항\n정정항목\n정정전\n정정후\n-양수도 대금")
    assert not any(c is Category.PERSON for _, c in found)


def test_overlapping_ocr_syllable_boxes_are_joined():
    from redactor.pdf.document import _join_adjacent_ocr_hangul

    # Tesseract boxes "하" ending at 133.2 and "합" starting at 133.0.
    assert _join_adjacent_ocr_hangul("하", "합", -0.2, 0.91, 0.92, 12.0)
    # Image pages measured in pixels: wider gaps scale with the glyph height.
    assert _join_adjacent_ocr_hangul("블", "랙", 12.0, 0.9, 0.9, 33.0)
    # A real word space on text-sized pages is still a space.
    assert not _join_adjacent_ocr_hangul("이", "계", 9.0, 0.9, 0.9, 12.0)


@pytest.mark.parametrize(
    ("text", "company"),
    [
        ("1. 채무자 평택엘지로서희제일차 (주) - 회사와의 관계", "평택엘지로서희제일차 (주)"),
        ("명칭\n히트 2025 홀딩스유한 회사\n- 공시일", "히트 2025 홀딩스유한 회사"),
        ("양수인 블 랙타 이거 투자조합 회사 와의 관계", "블 랙타 이거 투자조합"),
    ],
)
def test_ocr_spaced_korean_companies_are_found(text, company):
    assert (company, Category.ORG) in _found(text)


@pytest.mark.parametrize("text", ["당사 및 삼성전자 주식회사는", "당사 및 블랙타이거 투자조합은"])
def test_function_words_are_not_pulled_into_companies(text):
    assert not any(t.startswith("및") for t, c in _found(text) if c is Category.ORG)


def test_auto_ocr_retries_cjk_when_osd_fell_back_to_english(tmp_path, monkeypatch):
    from redactor.ocr import engine

    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"

    def fake_run(cmd, **_):
        lang = cmd[cmd.index("-l") + 1]
        conf = 90 if lang.startswith("kor") else 40
        rows = [f"5\t1\t1\t1\t1\t{i}\t{10 * i}\t10\t8\t8\t{conf}\t단어{i}" for i in range(1, 8)]
        return subprocess.CompletedProcess(cmd, 0, stdout="\n".join([header, *rows]), stderr="")

    monkeypatch.setattr(engine.subprocess, "run", fake_run)
    monkeypatch.setattr(engine, "_tesseract_languages", lambda: {"kor", "eng"})
    monkeypatch.setattr(engine.get_settings(), "ocr_lang", "auto")
    image = tmp_path / "p.pgm"
    image.write_bytes(b"")
    assert min(w.confidence for w in engine._run_tesseract(image, 1.0, "eng")) > 0.85


@pytest.mark.parametrize(
    ("text", "target", "category"),
    [
        # OCR flattens table rows onto one line and splits words.
        ("394,898,000\n100 대표 이사 홍길동 0 0 (단위 : 백만원)", "홍길동", Category.PERSON),
        ("채무자와의 관계 이사 김케빈민수 최대주주 한빛 6 호", "김케빈민수", Category.PERSON),
        ("3. 조합의최다 출자자 이지은 - 조합에 대한 출자지분율 (%) 99", "이지은", Category.PERSON),
        ("주소\n서울 특별시 종로구 청운동\n110111-0012345", "서울 특별시 종로구 청운동", Category.ADDRESS),
        ("생년월일 ( 사업자등록 번호 등)\n한빛 유한 회사\n110111-0012345\n직업", "110111-0012345", Category.GOV_ID),
        ("Name of CEO Signature or seal\x0cMinho Park Telephone number 02-123-4567", "Minho Park", Category.PERSON),
        ("Name of CEO Signature or seal Jiwoo Han Name of office", "Jiwoo Han", Category.PERSON),
    ],
)
def test_ocr_flattened_table_rows(text, target, category):
    assert (target, category) in _found(text)


@pytest.mark.parametrize("text", ["이사 선임은 주주총회에서 결의한다", "감사 결과 보고서"])
def test_role_words_in_prose_are_not_names(text):
    assert not any(c is Category.PERSON for _, c in _found(text))


# --- batch 3: translated loan agreements, merger and audit filings ------------


@pytest.mark.parametrize(
    ("text", "target", "category"),
    [
        ("The lender [Park, MinJun] (hereinafter Party “A”) and borrower", "Park, MinJun", Category.PERSON),
        ("CEO: Yuri, Inbum\nParty B:", "Yuri, Inbum", Category.PERSON),
        ("Address: 101-202, 31, Dolma-ro, 476 Beon-gil, Bundang-gu, Seongnam-si, Gyeonggi-do, Republic of Korea",
         "101-202, 31, Dolma-ro, 476 Beon-gil, Bundang-gu, Seongnam-si, Gyeonggi-do, Republic of Korea",
         Category.ADDRESS),
        ("and Debtor Studio V Plus (hereinafter called as the “B”) shall enter", "Studio V Plus", Category.ORG),
        ("The lender Kim Minsoo (hereinafter Party “A”) and", "Kim Minsoo", Category.PERSON),
        ("(4) 대표이사 홍길동(소멸회사 주식 41,000주)", "홍길동", Category.PERSON),
    ],
)
def test_batch3_shapes_are_found(text, target, category):
    assert (target, category) in _found(text)


@pytest.mark.parametrize(
    "text",
    [
        "121,069,486,025\n금융부채:\n상각후원가로 인식된 금융부채",  # statement heading, not a speaker
        "(i) 거래조건 확정 전 특별위원회 설치 (ii) 위원회의 독립 자문사",  # list numeral
        "계약부채 내역\n- 설비투자(Capex), 인력계획 및",  # glossed term
        "범위를 WACC ±0.5%p × 영구성장률",  # acronym
        "By: Park, Seoul",
        "a Section (the “B”) clause",
    ],
)
def test_batch3_terms_are_not_people(text):
    assert not any(c is Category.PERSON for _, c in _found(text)), _found(text)


def test_short_romanization_of_a_full_korean_name_still_pairs():
    found = _found("김민준 (Li)")
    assert ("김민준", Category.PERSON) in found and ("Li", Category.PERSON) in found


def test_replacement_character_is_disclosed_in_native_proofs():
    from redactor.office.convert import native_proof_projection

    projected, missing = native_proof_projection("계약손실�당부채")
    assert "[U+FFFD]" in projected and missing == 1


def test_stored_fake_containing_another_original_is_blacked_out(tmp_path):
    from redactor import service
    from redactor.models import Proposal, ProposalStatus, Source, TextSpan

    class Vault:
        def protect(self, _):
            pass

        def get_or_create(self, surface, *a, **k):
            return {"2026년 11월 05일": "2026년 10월 07일"}.get(surface, "가상")

    def prop(pid, text):
        span = TextSpan(start=0, end=len(text), text=text, category=Category.DATE, sources=[Source.REGEX])
        return Proposal(id=pid, span=span, boxes=[], status=ProposalStatus.ACCEPTED)

    state = SimpleNamespace(proposals=[prop("a", "2026년 11월 05일"), prop("b", "2026년 10월")])
    out = service.build_replacement_map(state, Vault())
    assert out["a"] is None and out["b"] == "가상"


@pytest.mark.parametrize(
    ("text", "target", "category"),
    [
        ("대 표 이 사  최 경 수\n2026년 3월 17일", "최 경 수", Category.PERSON),
        ("본점 소재지 :\n(도로명주소)\n서울시 송파구 백제고분로 480,4층 (방이동, 풍문빌딩)\n(전   화)",
         "서울시 송파구 백제고분로 480,4층", Category.ADDRESS),
        ("비 고 -( 주 ) 한빛킴\n-54,200,000,000", "( 주 ) 한빛킴", Category.ORG),
        ("- 한빛건설 ( 주 ) -100% 자회사", "한빛건설 ( 주 )", Category.ORG),
        ("대 표 이사 : 홍길동 본점 소재지: 인 천광 역시 연수구 아카데미로 79 번길 38 (전 화 )032-833-8899",
         "인 천광 역시 연수구 아카데미로 79 번길 38", Category.ADDRESS),
        ("당사 대표 이사\x0c홍길동 ( 소멸 회사 주식 41,000", "홍길동", Category.PERSON),
        ("홍길동 위원장(감사) 회계·재무", "홍길동", Category.PERSON),
        ("갑 주식회사 한빛과 을 김민수 사이에 체결한", "김민수", Category.PERSON),
    ],
)
def test_batch3_ocr_and_cover_page_shapes(text, target, category):
    assert (target, category) in _found(text)


@pytest.mark.parametrize(
    "text",
    [
        "보고받고, 필요한 경우 위원장이 회의를 소집합니다",
        "지배주주와 일반주주 사이에 차별적 취급이 없다",
        "단서). 양 당사회사의 대표이사가 동일하므로",
        "그 결과를 김민수 사이에 전달",
        "서울시는 이번 정책을 발표했다",
    ],
)
def test_batch3_prose_is_not_people_or_places(text):
    assert not any(c in (Category.PERSON, Category.ADDRESS) for _, c in _found(text)), _found(text)


def test_acronym_gets_an_acronym_stand_in():
    from redactor.pseudonyms import _generate

    for seed in range(5):
        fake = _generate("RFI", "org", seed)
        assert len(fake) == 3 and fake.isupper() and fake != "RFI"


def test_number_originals_are_checked_as_plain_text():
    from redactor.pseudonyms import _embeds

    assert _embeds("2026.10.03", "2026.1")
    assert not _embeds("Joanna Smith", "ann")


@pytest.mark.parametrize(
    "text",
    [
        "회 사 명 \xa0:\n대 \xa0표 이 \xa0사 \xa0:\n홍 길 동\n본 점 \xa0소 재 지 :",
        "대 \xa0표 \xa0 이 \xa0사 \xa0:\n\n  \n홍 길 동\n\n\n\n  \n본 점 \xa0소 재 지 ",
    ],
)
def test_cover_page_spaced_name_on_a_later_line(text):
    assert ("홍 길 동", Category.PERSON) in _found(text)


@pytest.mark.parametrize("word", ["에서", "개요", "당기"])
def test_common_words_are_never_people_or_companies(word):
    assert not any(t == word for t, c in _found(f"목차\n{word}\n주식회사 한빛") if c in (Category.PERSON, Category.ORG))
