from pathlib import Path
from dataclasses import replace
import json
from PIL import Image
import pytest
from background_studio.model import CanvasSpec
from background_studio.templates.registry import DESIGN_IDS
from background_studio.export.batch import BatchRequest,run_batch,validate_request
from background_studio.export import batch


def req(tmp_path,**kw):
    values=dict(design_ids=('navy_cyan','black_gold'),variations=3,canvases=(CanvasSpec(256,256),CanvasSpec(384,256)),format='png',directory=tmp_path,seed=123,mode='all')
    values.update(kw); return BatchRequest(**values)


def test_batch_twelve(tmp_path):
    events=[]; result=run_batch(req(tmp_path),progress=events.append)
    assert (result.success,result.failed,result.cancelled)==(12,0,0)
    data=json.loads(result.manifest.read_text('utf-8'))
    assert len(data['items'])==12 and len(data['projects'])==6
    assert len(list(tmp_path.glob('*.png')))==12
    for item in data['items']:
        assert item['status']=='success' and item['project_id'] in data['projects']
        with Image.open(tmp_path/item['path']) as im:
            assert im.size==(item['width'],item['height']); im.load()
    assert events[-1].completed==12 and events[-1].total==12


def test_maximum(tmp_path):
    canvases=tuple(CanvasSpec(256+i,256) for i in range(5))
    r=req(tmp_path,design_ids=DESIGN_IDS,variations=100,canvases=canvases)
    assert validate_request(r)==4000
    with pytest.raises(ValueError): validate_request(replace(r,variations=101))
    with pytest.raises(ValueError): validate_request(replace(r,canvases=canvases+(CanvasSpec(300,300),)))


def test_large_batch_requires_confirmation(tmp_path):
    r=req(tmp_path,variations=100)
    with pytest.raises(ValueError): run_batch(r)
    assert not list(tmp_path.iterdir())


def test_collision(tmp_path):
    r=req(tmp_path,design_ids=('navy_cyan',),variations=1,canvases=(CanvasSpec(256,256),))
    first=run_batch(r); path=tmp_path/json.loads(first.manifest.read_text())['items'][0]['path']; before=path.read_bytes()
    second=run_batch(r); path2=tmp_path/json.loads(second.manifest.read_text())['items'][0]['path']
    assert path2!=path and path.read_bytes()==before and path2.is_file()


def test_partial_failure(tmp_path,monkeypatch):
    original_write=batch.write_image; calls=[]
    def fail_one(*a,**k):
        calls.append(1)
        if len(calls)==1: raise OSError('simulated disk error')
        return original_write(*a,**k)
    monkeypatch.setattr(batch,'write_image',fail_one)
    result=run_batch(req(tmp_path,variations=1,canvases=(CanvasSpec(256,256),)))
    assert (result.success,result.failed,result.cancelled)==(1,1,0)
    items=json.loads(result.manifest.read_text())['items']
    assert items[0]['status']=='failed' and items[1]['status']=='success'
    assert len(list(tmp_path.glob('*.png')))==1


def test_cancel_preserves_completed(tmp_path):
    stop=[]
    result=run_batch(req(tmp_path),cancel=lambda:bool(stop),progress=lambda p:stop.append(True) if p.success else None)
    assert (result.success,result.failed,result.cancelled)==(1,0,11)
    assert len(list(tmp_path.glob('*.png')))==1
    items=json.loads(result.manifest.read_text())['items']
    assert [x['status'] for x in items]==['success']+['cancelled']*11
