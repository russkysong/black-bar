import json
from pathlib import Path

import fitz
import pytest
from PIL import Image,ImageDraw,ImageFont

from redactor import service
from redactor.config import get_settings
from redactor.models import Proposal,ProposalStatus,RedactionBox
from redactor.ocr.engine import OcrError,tesseract_available
from redactor.session.store import SessionStore

FONT=Path('/System/Library/Fonts/AppleSDGothicNeo.ttc')


@pytest.fixture
def reviewed_png(tmp_path,monkeypatch):
    if not FONT.is_file() or not tesseract_available():pytest.skip('Korean font/Tesseract unavailable')
    monkeypatch.setenv('REDACTOR_OCR_LANG','eng+kor')
    monkeypatch.setenv('REDACTOR_OCR_BACKEND','tesseract')
    monkeypatch.setenv('REDACTOR_PSEUDONYMS_PATH',str(tmp_path/'vault.json'))
    get_settings.cache_clear();service._cached_engine.cache_clear()
    try:
        image=Image.new('RGB',(1800,520),'white');draw=ImageDraw.Draw(image)
        font=ImageFont.truetype(str(FONT),46)
        lines=['PUBLIC CLAUSE','Contact: Theodore Vossberg','담당자: 서다은',
               'Company: Alverton Components LLC','주소: 서울특별시 강남구 테헤란로 85']
        for i,line in enumerate(lines):draw.text((40,30+i*90),line,font=font,fill='black')
        source=tmp_path/'source.png';image.save(source)
        store=SessionStore(tmp_path/'sessions');doc_id=store.create_document(source.name,source.read_bytes())
        service.run_detection(store,doc_id,mode='regex')
        state=store.load(doc_id)
        assert state.meta.scanned_pages and all(p.ocr_used for p in state.meta.scanned_pages)
        with fitz.open(store.original_pdf(doc_id)) as pdf:
            sx,sy=pdf[0].rect.width/image.width,pdf[0].rect.height/image.height
        state.proposals=[]
        for i,line in enumerate(lines[1:],1):
            l,t,r,b=draw.textbbox((40,30+i*90),line,font=font)
            box=RedactionBox(page=0,x0=(l-3)*sx,y0=(t-3)*sy,x1=(r+3)*sx,y1=(b+3)*sy)
            state.proposals.append(Proposal(id=f'manual-{i}',boxes=[box],status=ProposalStatus.ACCEPTED))
        store.save(doc_id,state)
        yield store,doc_id
    finally:
        get_settings.cache_clear();service._cached_engine.cache_clear()


def test_reviewed_png_exports_with_truthful_embedded_verification(reviewed_png):
    store,doc_id=reviewed_png
    out,manifest_path,result=service.export_document(store,doc_id,require_all_reviewed=True)
    assert result.safe and out.is_file() and store.load(doc_id).exported
    manifest=json.loads(manifest_path.read_text());verification=manifest['verification']
    assert verification['raster_pages_checked']==[0]
    assert verification['embedded_image_ocr_pages_checked']==[0]
    assert verification['ocr_pages_checked']==[]
    assert 'tesseract re-ocr' not in verification['extractors']
    assert 'fitz search_for' not in verification['extractors']  # Manual boxes have no text query.
    receipt=json.loads(store.receipt_json(doc_id).read_text())
    assert receipt['verification']==verification and receipt['accepted_count']==4
    assert not any(key in receipt for key in ['proposals','detection_profile','notes','input_filename'])
    assert 'Theodore' not in json.dumps(receipt) and '서다은' not in json.dumps(receipt,ensure_ascii=False)


def test_pixel_failure_cannot_fall_back_or_publish(reviewed_png,monkeypatch):
    from redactor.pdf import raster_verify
    store,doc_id=reviewed_png
    service.export_document(store,doc_id,require_all_reviewed=True)
    def fail(*args):raise raster_verify.RasterVerificationError('pixels survived')
    monkeypatch.setattr(raster_verify,'verify_manual_raster',fail)
    with pytest.raises(service.ExportRefused,match='pixels survived'):
        service.export_document(store,doc_id,require_all_reviewed=True)
    assert not store.load(doc_id).exported
    assert not store.redacted_pdf(doc_id).exists() and not store.receipt_json(doc_id).exists()
    from fastapi.testclient import TestClient
    from redactor.api.app import create_app
    client=TestClient(create_app(sessions_dir=store.base_dir))
    assert client.get(f'/api/v1/documents/{doc_id}/export/redacted.pdf').status_code==404


def test_embedded_ocr_quality_failure_still_blocks_export(reviewed_png,monkeypatch):
    from redactor.ocr import engine
    store,doc_id=reviewed_png
    def low_quality(*args):raise OcrError('OCR quality is too low')
    monkeypatch.setattr(engine,'ocr_image',low_quality)
    with pytest.raises(OcrError,match='quality is too low'):
        service.export_document(store,doc_id,require_all_reviewed=True)
    assert not store.load(doc_id).exported and not store.redacted_pdf(doc_id).exists()


@pytest.mark.parametrize('change',['extension','label_mode','unsupported_structure','automatic_span','unattended'])
def test_out_of_scope_exports_keep_existing_page_ocr(reviewed_png,monkeypatch,change):
    from redactor.pdf import redact,raster_verify
    store,doc_id=reviewed_png
    if change=='extension':
        state=store.load(doc_id);state.meta.filename='source.jpg';store.save(doc_id,state)
    if change=='automatic_span':
        from redactor.models import TextSpan,Category,Source
        state=store.load(doc_id)
        state.proposals[0].span=TextSpan(start=0,end=6,text='PUBLIC',category=Category.PERSON,sources=[Source.OCR])
        store.save(doc_id,state)
    if change=='unsupported_structure':monkeypatch.setattr(raster_verify,'verify_manual_raster',lambda *args:None)
    def old_path(*args,**kwargs):raise OcrError('existing page verifier ran')
    monkeypatch.setattr(redact,'verify_ocr_pages',old_path)
    with pytest.raises(OcrError,match='existing page verifier ran'):
        service.export_document(store,doc_id,mode='label' if change=='label_mode' else 'box',
                                require_all_reviewed=True,unattended_accept_all=change=='unattended')


def test_legacy_manifest_verification_fields_default_empty():
    from redactor.session.manifest import verification_report
    result=verification_report(True)
    assert result['raster_pages_checked']==[] and result['embedded_image_ocr_pages_checked']==[]
