"""Shared parser boundaries must not manufacture entities from prose."""
import pytest
from redactor.detection.korean import KoreanDetector
from redactor.detection.patterns import _shrink_org
from redactor.models import Category


@pytest.mark.parametrize('tail',['and another party','appoints its adviser','retains counsel','in this matter','to another company','사이에 체결한다','\n담당자: 황지은'])
def test_suffix_company_does_not_seed_a_new_prefix_company_or_prose_alias(tail):
    company='빛여울연구 주식회사'
    text=f'{company} {tail}'
    spans=[s for s in KoreanDetector().detect(text) if s.category is Category.ORG]
    assert spans and all(s.text in {company,'빛여울연구'} for s in spans)
    assert any(s.text==company for s in spans)


@pytest.mark.parametrize('lead',['제조사','수탁자','회사'])
@pytest.mark.parametrize('brand',['toss','NAVER','새움테크'])
def test_real_prefix_company_after_role_label_is_preserved(lead,brand):
    text=f'{lead} 주식회사 {brand}'
    spans=[s for s in KoreanDetector().detect(text) if s.category is Category.ORG]
    assert any(s.text==f'주식회사 {brand}' for s in spans)
    assert not any(s.text==f'{lead} 주식회사' for s in spans)


@pytest.mark.parametrize('suffix',['LLC','LLP','PLC'])
def test_undotted_legal_suffix_does_not_swallow_sentence_period(suffix):
    name=f'Altravia Trading {suffix}'
    text=f'{name}. The public clause survives.'
    start,end=_shrink_org(text,0,len(name)+1)
    assert text[start:end]==name


@pytest.mark.parametrize('suffix',['Ltd.','Inc.','L.L.C.'])
def test_conventional_dotted_suffix_retains_its_abbreviation_period(suffix):
    text=f'Altravia Trading {suffix}'
    assert _shrink_org(text,0,len(text))==(0,len(text))




@pytest.mark.parametrize('text,name',[
    ('Counsel Julian Cross reviewed the draft.','Julian Cross'),
    ('Notice to Robin Wood; copies follow.','Robin Wood'),
    ('The draft was forwarded to Evan Stone.','Evan Stone'),
    ('Miles Green signed the copy.','Miles Green'),
    ('Corvenna Trading LLC — Martin Reed','Martin Reed'),
    ('Reviewed by Evan Stone.','Evan Stone'),
    ('수권 대리인: Julian Cross','Julian Cross'),
    ('입회인: Robin Wood','Robin Wood'),
])
def test_model_backed_dictionary_names_survive_strong_narrative_person_context(text,name):
    from redactor.detection.gliner import GlinerDetector
    from types import SimpleNamespace
    start=text.index(name)
    detector=GlinerDetector.__new__(GlinerDetector);detector.profile='entities';detector.threshold=.5
    detector.model=SimpleNamespace(predict_entities=lambda *args,**kw:[dict(start=start,end=start+len(name),label='person',score=.9)])
    assert [s.text for s in detector.detect(text)]==[name]


@pytest.mark.parametrize('name',['황지은','성민호','고윤아','남궁지은','제갈수이'])
def test_explicit_korean_person_label_preserves_complete_name(name):
    text=f'성명: {name}'
    assert any(s.text==name and s.category is Category.PERSON for s in KoreanDetector().detect(text))


@pytest.mark.parametrize('text,name',[
    ('Notice to 유은서; copy retained.','유은서'),
    ('Mr. 고윤아 reviewed it.','고윤아'),
    ('초안을 서민수에게 전달했다.','서민수'),
    ('유은서의 증명서를 보관했다.','유은서'),
    ('서민수\n해오름물류 주식회사','서민수'),
])
def test_strong_korean_person_context_recovers_names_without_model_seed(text,name):
    assert any(s.text==name and s.category is Category.PERSON for s in KoreanDetector().detect(text))


@pytest.mark.parametrize('role',['공급자','인수인','양수인','양도인','이메일','수탁자'])
def test_korean_role_or_form_noun_is_not_a_narrative_person(role):
    text=f'{role}에게 전달했다. {role}의 증명서를 보관했다.\n{role}: 공개 조항'
    assert not any(s.category is Category.PERSON and s.text==role for s in KoreanDetector().detect(text))


def test_korean_legal_suffix_proves_company_person_layout_boundary():
    from redactor.detection.engine import HybridDetector
    from redactor.models import TextSpan,Source
    from types import SimpleNamespace
    text='은솔기획 주식회사 — 성민호'
    start=text.index('성민호')
    spans=[TextSpan(start=0,end=len(text),text=text,category=Category.ORG,confidence=.9,sources=[Source.NER]),
           TextSpan(start=start,end=len(text),text=text[start:],category=Category.PERSON,confidence=.9,sources=[Source.NER])]
    engine=HybridDetector([SimpleNamespace(name='synthetic',detect=lambda _:spans)])
    assert [(s.text,s.category) for s in engine.detect(text)]==[
        ('은솔기획 주식회사',Category.ORG),('성민호',Category.PERSON)]




def test_person_stopped_mid_address_field_drops_the_whole_field_label():
    from redactor.detection.patterns import _shrink_person
    text='Martin Reed\nRecords address: 121 Linden Street'
    start,end=_shrink_person(text,0,text.index(' address'))
    assert text[start:end]=='Martin Reed'
    name='Peter Records'
    assert _shrink_person(name,0,len(name))==(0,len(name))


def test_person_honorific_is_not_part_of_name_but_named_firm_keeps_it():
    from redactor.detection.patterns import _shrink_person
    text='Mr. Cameron Moss'
    start,end=_shrink_person(text,0,len(text))
    assert text[start:end]=='Cameron Moss'
    firm='Mr. Cooper Group LLC'
    assert _shrink_person(firm,0,len(firm))==(0,len(firm))


@pytest.mark.parametrize('text,name',[
    ('초안을 Evan Stone에게 전달했다.','Evan Stone'),
    ('확인서와 Robin Wood의 증명서를 보관했다.','Robin Wood'),
    ('Altravia Trading LLC appoints Evan Stone as adviser.','Evan Stone'),
])
def test_model_person_context_follows_cross_language_grammar(text,name):
    from redactor.detection.gliner import GlinerDetector
    from types import SimpleNamespace
    start=text.index(name)
    detector=GlinerDetector.__new__(GlinerDetector);detector.profile='entities';detector.threshold=.5
    detector.model=SimpleNamespace(predict_entities=lambda *a,**kw:[dict(start=start,end=start+len(name),label='person',score=.9)])
    assert [s.text for s in detector.detect(text)]==[name]


def test_suffix_fragment_cannot_absorb_person_when_full_company_boundary_is_known():
    from redactor.detection.engine import HybridDetector
    from redactor.models import TextSpan,Source
    from types import SimpleNamespace
    text='Corvenna Trading LLC — Julian Cross\nReviewed by Grace Bell'
    company='Corvenna Trading LLC';person='Julian Cross'
    spans=[]
    for value,category in [(company,Category.ORG),('LLC — Julian Cross\nReviewed',Category.ORG),(person,Category.PERSON)]:
        start=text.index(value)
        spans.append(TextSpan(start=start,end=start+len(value),text=value,category=category,confidence=.9,sources=[Source.NER]))
    output=HybridDetector([SimpleNamespace(name='synthetic',detect=lambda _:spans)]).detect(text)
    assert [(s.text,s.category) for s in output]==[(company,Category.ORG),(person,Category.PERSON)]


def test_company_dash_signature_recovers_korean_name_when_model_loses_the_dash_cue():
    text='은솔기획 주식회사 — 성민호\n검토인: Evan Stone'
    assert any(s.text=='성민호' and s.category is Category.PERSON for s in KoreanDetector().detect(text))


@pytest.mark.parametrize('label',['공개조건','임대기간','공급자','인수인'])
def test_company_dash_form_label_is_not_a_signature_name(label):
    text=f'은솔기획 주식회사 — {label}\n다음 조항'
    assert not any(s.text==label and s.category is Category.PERSON for s in KoreanDetector().detect(text))


@pytest.mark.parametrize('name',['김도한','김주한','남궁서한'])
def test_complete_name_ending_han_survives_person_action_context(name):
    from redactor.detection.gliner import GlinerDetector
    from types import SimpleNamespace
    text=f'{name} signed the copy.'
    detector=GlinerDetector.__new__(GlinerDetector);detector.profile='entities';detector.threshold=.5
    detector.model=SimpleNamespace(predict_entities=lambda *a,**kw:[dict(start=0,end=len(name),label='person',score=.9)])
    assert [s.text for s in detector.detect(text)]==[name]
    korean=f'{name}은 서명했다.'
    assert any(s.text==name and s.category is Category.PERSON for s in KoreanDetector().detect(korean))


@pytest.mark.parametrize('noun',['고용주','송달인','고객사'])
@pytest.mark.parametrize('layout',['{noun}는 서명했다.','{noun}\n청운상사 주식회사','청운상사 주식회사 — {noun}'])
def test_generic_roles_do_not_become_trusted_people_in_new_contexts(noun,layout):
    assert not any(s.text==noun and s.category is Category.PERSON for s in KoreanDetector().detect(layout.format(noun=noun)))


def test_adjective_ending_han_without_person_context_stays_rejected():
    from redactor.detection.gliner import GlinerDetector
    from types import SimpleNamespace
    text='유효한 계약 기간'
    detector=GlinerDetector.__new__(GlinerDetector);detector.profile='entities';detector.threshold=.5
    detector.model=SimpleNamespace(predict_entities=lambda *a,**kw:[dict(start=0,end=3,label='person',score=.9)])
    assert detector.detect(text)==[]


def test_korean_ner_keeps_complete_han_name_in_explicit_person_field():
    from redactor.detection.korean_ner import KoreanNerDetector
    from types import SimpleNamespace
    text='성명: 남궁서한'
    class Entity:
        start_char=4
        end_char=len(text)
        label_='PS'
        def __iter__(self):return iter([SimpleNamespace(pos_='PROPN',tag_='NNP')])
    detector=KoreanNerDetector.__new__(KoreanNerDetector)
    detector.nlp=lambda _:SimpleNamespace(ents=[Entity()])
    assert [s.text for s in detector.detect(text)]==['남궁서한']


