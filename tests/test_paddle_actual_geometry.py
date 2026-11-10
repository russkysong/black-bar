"""Captured actual Paddle output, with independent injected glyph pixel truth."""
import hashlib
import copy
import io
import json
from pathlib import Path

import fitz
from PIL import Image,ImageChops
import pytest

from redactor.config import get_settings
from redactor.models import RedactionBox
from redactor.ocr.paddle import words_from_paddle_result
from redactor.ocr.engine import OcrError
from redactor.pdf.document import PdfDocument
from redactor.pdf.redact import apply_redactions
from redactor.pdf.raster_verify import verify_manual_raster

FIXTURE=Path(__file__).parent/'fixtures/paddle-actual-v5'


@pytest.mark.parametrize('targets',[['김민준','Jane','Doe'],['Jane'],['terms']])
def test_actual_paddle_boxes_remove_all_target_ink_and_preserve_public_words(tmp_path,targets):
    data=json.loads((FIXTURE/'output.json').read_text());image=FIXTURE/'known-source.png'
    assert hashlib.sha256(image.read_bytes()).hexdigest()==data['source_sha256']
    words=words_from_paddle_result(data['output'],1.0)
    assert [w.text for w in words]==['김민준','Jane','Doe','Public','terms','remain']
    with fitz.open(image) as png:
        with fitz.open(stream=png.convert_to_pdf(),filetype='pdf') as pdf:
            width,height=pdf[0].rect.width,pdf[0].rect.height;pdf.save(tmp_path/'source.pdf')
    sx,sy=width/1000,height/280
    boxes=[RedactionBox(page=0,x0=w.x0*sx,y0=w.y0*sy,x1=w.x1*sx,y1=w.y1*sy) for w in words if w.text in targets]
    apply_redactions(tmp_path/'source.pdf',boxes,tmp_path/'out.pdf')
    cleared=verify_manual_raster(tmp_path/'source.pdf',tmp_path/'out.pdf',boxes)
    assert cleared is not None
    with Image.open(io.BytesIO(cleared)) as after,Image.open(image) as before:
        for target in targets:assert after.crop(tuple(data['truth'][target])).getextrema()==((255,255),)*3
        for public in set(data['truth'])-set(targets):
            region=tuple(data['truth'][public]);assert ImageChops.difference(before.convert('RGB').crop(region),after.crop(region)).getbbox() is None


def test_explicit_paddle_word_boundaries_do_not_use_tesseract_syllable_joining(tmp_path,monkeypatch):
    source=tmp_path/'source.pdf'
    with fitz.open() as pdf:pdf.new_page();pdf.save(source)
    monkeypatch.setenv('REDACTOR_OCR_BACKEND','paddle');get_settings.cache_clear()
    monkeypatch.setattr(PdfDocument,'_collect_page_word_lists',lambda doc:[[(10,10,15,20,'과',0,0,0,.99),(15,10,20,20,'송',0,0,1,.99)]])
    try:
        with PdfDocument(source,ocr=True) as pdf:assert pdf.text=='과 송'
    finally:get_settings.cache_clear()


@pytest.mark.parametrize('damage',['missing_parent','overlap','outside','nonfinite','zero_area'])
def test_ambiguous_word_envelopes_fail_closed(damage):
    data=copy.deepcopy(json.loads((FIXTURE/'output.json').read_text())['output'][0])
    if damage=='missing_parent':
        for key in ['rec_boxes','rec_polys','dt_polys']:data.pop(key,None)
    elif damage=='overlap':data['text_word_boxes'][1][2][0]=450
    elif damage=='outside':data['text_word_boxes'][0][0][0]=0
    elif damage=='nonfinite':data['text_word_boxes'][0][0][2]=float('inf')
    elif damage=='zero_area':data['text_word_boxes'][0][0][2]=data['text_word_boxes'][0][0][0]
    with pytest.raises(OcrError):words_from_paddle_result(data,1.0)


def test_vertical_cells_preserve_recognition_order_and_confidence():
    output={'rec_texts':['Jane Doe'],'rec_scores':[.99],'rec_boxes':[[40,10,70,200]],
            'text_word':[['Jane',' ','Doe']],'text_word_boxes':[[[45,120,65,190],[45,100,65,110],[45,20,65,90]]]}
    words=words_from_paddle_result(output,.5)
    assert [w.text for w in words]==['Jane','Doe']
    assert all(w.confidence==.99 for w in words)
    assert (words[0].x0,words[0].y0,words[0].x1,words[0].y1)==(20,52.5,35,100)
    assert (words[1].x0,words[1].y0,words[1].x1,words[1].y1)==(20,5,35,52.5)


def test_overlapping_parent_lines_refuse_cross_line_public_pixel_ownership():
    output={'rec_texts':['SECRET nearby','PUBLIC'],'rec_scores':[.99,.99],
            'rec_boxes':[[0,0,200,80],[35,35,100,100]],
            'text_word':[['SECRET',' ','nearby'],['PUBLIC']],
            'text_word_boxes':[[[5,5,30,25],[35,5,45,25],[130,5,190,25]],[[50,50,80,65]]]}
    with pytest.raises(OcrError,match='overlapping detected lines'):
        words_from_paddle_result(output,1.0)


@pytest.mark.parametrize('location',['parent','word'])
def test_nonfinite_polygon_vertices_cannot_be_hidden_by_extrema(location):
    output={'rec_texts':['SECRET'],'rec_scores':[.99],
            'rec_polys':[[[0,0],[200,0],[200,80],[0,80]]],
            'text_word':[['SECRET']],
            'text_word_boxes':[[[[5,5],[30,5],[30,25],[5,25]]]]}
    polygon=output['rec_polys'][0] if location=='parent' else output['text_word_boxes'][0][0]
    polygon[3][0]=float('nan')
    with pytest.raises(OcrError,match='nonfinite'):
        words_from_paddle_result(output,1.0)
