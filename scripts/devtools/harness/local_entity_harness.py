"""The opt-in local entity profile must be reproducible and preserve boundaries."""
import sys
from types import SimpleNamespace

import pytest

from redactor.config import Settings
from redactor.detection.gliner import GlinerDetector
from redactor.detection.engine import HybridDetector, propagate
from redactor.detection.patterns import _shrink_org, _shrink_person
from redactor.models import Category, Source, TextSpan


def fake_detector(monkeypatch, surface, label="person", score=.9, profile="entities", threshold=.6):
    monkeypatch.setitem(sys.modules, "gliner", SimpleNamespace())
    detector = GlinerDetector("test-checkpoint", threshold, profile=profile)
    calls = []
    def predict(text, labels, threshold):
        calls.append((labels, threshold))
        start = text.index(surface)
        return [dict(start=start, end=start + len(surface), label=label, score=score)]
    detector.model = SimpleNamespace(predict_entities=predict)
    return detector, calls


def test_entity_profile_queries_only_three_labels_and_uses_configured_floor(monkeypatch):
    detector, calls = fake_detector(monkeypatch, "Theodore Vossberg", score=.65, threshold=.7)
    assert detector.detect("Theodore Vossberg") == []
    assert calls == [(["person", "organization", "address"], .7)]
    assert detector.profile_info()["thresholds"] == dict(person=.7, organization=.7, address=.7)


def test_general_profile_keeps_legacy_name_floor(monkeypatch):
    detector, calls = fake_detector(monkeypatch, "Theodore Vossberg", score=.55, profile="general", threshold=.8)
    assert detector.detect("Theodore Vossberg")
    assert len(calls[0][0]) > 3 and calls[0][1] == .5


def test_unrequested_label_is_not_accepted(monkeypatch):
    detector, _ = fake_detector(monkeypatch, "500", label="money amount")
    with pytest.raises(ValueError, match="label"):
        detector.detect("500")


@pytest.mark.parametrize("kwargs", [dict(gliner_profile="typo"), dict(gliner_score_threshold=-.1), dict(gliner_score_threshold=1.1)])
def test_invalid_profile_settings_are_rejected(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


@pytest.mark.parametrize("name", ["Dorian Vale", "Tobias Hale", "Jane Vance"])
def test_explicit_person_context_recovers_dictionary_names_and_propagates(monkeypatch, name):
    detector, _ = fake_detector(monkeypatch, name)
    text = f"Contact: {name}\nA copy was delivered to {name}."
    spans = detector.detect(text)
    assert [s.text for s in spans] == [name]
    assert [s.text for s in propagate(text, spans)] == [name]


@pytest.mark.parametrize("surface", ["Work Product", "Business Day", "Purchase Price", "Authorized Signatory", "SUMMER HOUSE"])
def test_role_context_cannot_turn_contract_terms_into_names(monkeypatch, surface):
    detector, _ = fake_detector(monkeypatch, surface)
    assert detector.detect(f"Signed: {surface}") == []


@pytest.mark.parametrize("field", ["Contact", "Reviewer", "Name", "담당자"])
def test_wrapped_org_ends_before_next_explicit_field(field):
    text = f"Fenwick Trading LLC\n{field}: details"
    start, end = _shrink_org(text, 0, text.index(":"))
    assert text[start:end] == "Fenwick Trading LLC"


def test_person_field_boundary_requires_delimiter():
    text = "Tobias Hale\nReviewer: another person"
    start, end = _shrink_person(text, 0, text.index(":"))
    assert text[start:end] == "Tobias Hale"
    wrapped_name = "Theodore\nReviewer"
    assert _shrink_person(wrapped_name, 0, len(wrapped_name)) == (0, len(wrapped_name))


@pytest.mark.parametrize("text, person, org", [
    ("Felix Arden\nCendril Trading LLC", "Felix Arden", "Cendril Trading LLC"),
    ("Cendril Trading LLC — Ines Duarte\nAcknowledged", "Ines Duarte", "Cendril Trading LLC"),
])
def test_person_company_layout_is_resolved_before_containment_merge(text, person, org):
    def span(value, category):
        start = text.index(value)
        return TextSpan(start=start, end=start + len(value), text=value, category=category, confidence=.9, sources=[Source.NER])
    detector = SimpleNamespace(name="synthetic", detect=lambda _: [span(text, Category.ORG), span(person, Category.PERSON)])
    spans = HybridDetector([detector]).detect(text)
    assert {(s.text, s.category) for s in spans} == {(person, Category.PERSON), (org, Category.ORG)}


def test_person_inside_same_line_company_is_not_split():
    text = "Theodore Vossberg Consulting LLC"
    def span(end, category):
        return TextSpan(start=0, end=end, text=text[:end], category=category, confidence=.9, sources=[Source.NER])
    detector = SimpleNamespace(name="synthetic", detect=lambda _: [span(len(text), Category.ORG), span(17, Category.PERSON)])
    spans = HybridDetector([detector]).detect(text)
    assert len(spans) == 1 and spans[0].text == text


def test_scan_snapshot_survives_settings_change_and_failed_rerun(tmp_path, monkeypatch):
    import fitz
    import redactor.service as service
    from redactor.session.store import SessionStore, DetectionStatus
    from redactor.session.manifest import detection_profile_for
    pdf = fitz.open()
    pdf.new_page().insert_text((72, 72), "Public synthetic test document")
    store = SessionStore(tmp_path / "sessions")
    doc_id = store.create_document("synthetic.pdf", pdf.tobytes())
    pdf.close()
    monkeypatch.setattr(service, "get_settings", lambda: Settings(gliner_model="settings-B"))
    engine = HybridDetector([])
    engine.configuration = {"gliner": {"model": "actually-scanned-A", "profile": "entities"}}
    monkeypatch.setattr(service, "_cached_engine", lambda mode: engine)
    service.run_detection(store, doc_id, mode="enhanced")
    state = store.load(doc_id)
    assert state.detection.status == DetectionStatus.DONE
    profile = detection_profile_for(state)
    assert profile["gliner"]["model"] == "actually-scanned-A"
    assert profile["registered_detectors"] == []
    assert profile["mode"] == "enhanced"
    monkeypatch.setattr(service, "_cached_engine", lambda mode: (_ for _ in ()).throw(RuntimeError("synthetic failure")))
    service.run_detection(store, doc_id, mode="deterministic")
    failed = store.load(doc_id)
    assert failed.detection.status == DetectionStatus.ERROR
    assert detection_profile_for(failed) == profile


def test_legacy_session_does_not_fabricate_run_identity():
    from redactor.models import DocumentMeta
    from redactor.session.store import DocumentState
    from redactor.session.manifest import detection_profile_for
    state = DocumentState(meta=DocumentMeta(id="legacy", filename="synthetic.pdf", page_count=0, page_sizes=[], sha256="0" * 64))
    assert detection_profile_for(state)["provenance"] == "legacy_unknown"
    assert "gliner" not in detection_profile_for(state)


def test_missing_explicit_entity_layer_fails_instead_of_claiming_success(monkeypatch):
    from redactor.detection.engine import build_engine
    monkeypatch.setitem(sys.modules, "gliner", None)
    with pytest.raises(ImportError):
        build_engine("enhanced", Settings(gliner_enabled=True, gliner_profile="entities", multilingual_ner=False))


@pytest.mark.parametrize("company", ["Theodore Vossberg\nConsulting LLC", "Theodore Vossberg\nConsulting Services LLC"])
def test_wrapped_eponym_company_is_not_cut_by_a_person_hit(company):
    person = "Theodore Vossberg"
    spans = [TextSpan(start=0, end=len(value), text=value, category=category, confidence=.9, sources=[Source.NER])
             for value, category in [(company, Category.ORG), (person, Category.PERSON)]]
    engine = HybridDetector([SimpleNamespace(name="synthetic", detect=lambda _: spans)])
    assert [s.text for s in engine.detect(company)] == [company]


def test_person_ends_at_separate_confirmed_company_line_even_if_prediction_stops_mid_company():
    text = "Felix Arden\nCendril Trading LLC"
    company_start = text.index("Cendril")
    spans = [TextSpan(start=0, end=text.index(" LLC"), text=text[:text.index(" LLC")],
                      category=Category.PERSON, confidence=.9, sources=[Source.NER]),
             TextSpan(start=company_start, end=len(text), text=text[company_start:],
                      category=Category.ORG, confidence=.9, sources=[Source.NER])]
    engine = HybridDetector([SimpleNamespace(name="synthetic", detect=lambda _: spans)])
    assert [(s.text, s.category) for s in engine.detect(text)] == [
        ("Felix Arden", Category.PERSON), ("Cendril Trading LLC", Category.ORG)]


def test_company_split_uses_cleaned_person_candidates_with_real_pattern_layer():
    from redactor.detection.patterns import PatternDetector
    text = "Felix Arden\nCendril Trading LLC"
    start = text.index("Cendril")
    spans = [TextSpan(start=0,end=text.index(" LLC"),text=text[:text.index(" LLC")],category=Category.PERSON,confidence=.9,sources=[Source.NER]),
             TextSpan(start=start,end=len(text),text=text[start:],category=Category.ORG,confidence=.9,sources=[Source.NER])]
    engine = HybridDetector([PatternDetector(), SimpleNamespace(name="synthetic", detect=lambda _: spans)])
    assert [(s.text,s.category) for s in engine.detect(text)] == [
        ("Felix Arden",Category.PERSON),("Cendril Trading LLC",Category.ORG)]
