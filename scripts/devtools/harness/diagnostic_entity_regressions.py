"""Development trace regressions: field headings, bilingual wrappers and lists."""
from types import SimpleNamespace
import pytest
from redactor.detection.korean import KoreanDetector
from redactor.detection.patterns import _shrink_person
from redactor.detection.gliner import GlinerDetector
from redactor.models import Category


def test_location_field_is_not_a_chat_speaker_but_explicit_name_field_remains_content():
    text = '소재지: 서울특별시 강남구 학동로 421\n성명: 소재지'
    people = [s for s in KoreanDetector().detect(text) if s.category is Category.PERSON]
    assert not any(s.start == 0 for s in people)
    assert any(s.text == '소재지' and s.start == text.rindex('소재지') for s in people)


@pytest.mark.parametrize('roman', ['Kim Minjun', 'Kim Min-jun', 'KIM MINJUN', 'KimMinjun', 'kim minjun', 'Kim van der Hoeven'])
@pytest.mark.parametrize('reverse', [False, True])
def test_real_bilingual_name_forms_keep_both_exact_surfaces(roman, reverse):
    text = f'{roman} (김민준)' if reverse else f'김민준 ({roman})'
    people = {s.text for s in KoreanDetector().detect(text) if s.category is Category.PERSON}
    assert {roman, '김민준'} <= people


@pytest.mark.parametrize('hangul,roman', [('이상인', 'lee sang in'), ('박상인', 'park sang in')])
@pytest.mark.parametrize('reverse', [False, True])
def test_dictionary_word_romanizations_keep_both_surfaces(hangul, roman, reverse):
    from redactor.detection.engine import HybridDetector
    text = f'{roman} ({hangul})' if reverse else f'{hangul} ({roman})'
    people = {s.text for s in HybridDetector([KoreanDetector()]).detect(text) if s.category is Category.PERSON}
    assert {hangul, roman} <= people


@pytest.mark.parametrize('label', ['Origin', 'Destination'])
def test_person_span_stops_before_next_pipe_delimited_field(label):
    text = 'Naomi Chen\n' + label + ' | Francis Lowe'
    start, end = _shrink_person(text, 0, text.index(' |'))
    assert text[start:end] == 'Naomi Chen'


def test_wrapped_surname_without_field_delimiter_is_preserved():
    text = 'Naomi\nDestination'
    assert _shrink_person(text, 0, len(text)) == (0, len(text))


def test_three_part_name_keeps_a_surname_that_is_also_a_given_name():
    text = 'Arthur Robin James'
    assert _shrink_person(text, 0, len(text)) == (0, len(text))


@pytest.mark.parametrize('surface,want', [
    ('남궁도윤, 엄지환', ['남궁도윤', '엄지환']),
    ('진하림, Daniel Watts', ['진하림', 'Daniel Watts']),
    ('Arthur Reed, Jamie Stone', ['Arthur Reed', 'Jamie Stone']),
    ('Reed, Arthur James', ['Reed, Arthur James']),
    ('Arthur Reed, Jr.', ['Arthur Reed, Jr.']),
])
def test_typed_comma_list_splits_only_complete_names(surface, want):
    detector = GlinerDetector.__new__(GlinerDetector)
    detector.profile, detector.threshold = 'entities', .5
    detector.model = SimpleNamespace(predict_entities=lambda *a, **kw: [
        dict(start=0, end=len(surface), label='person', score=.9)])
    spans = detector.detect(surface)
    assert [s.text for s in spans] == want
    assert all(surface[s.start:s.end] == s.text for s in spans)
