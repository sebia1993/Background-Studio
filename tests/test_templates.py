from dataclasses import replace
from PIL import Image, ImageChops
import pytest
from background_studio.engine.renderer import render,render_layer
from background_studio.model import CanvasSpec
from background_studio.templates.registry import DESIGN_IDS,original,randomize
from background_studio.validation import validate

@pytest.mark.parametrize('design',DESIGN_IDS)
def test_eight_designs(design):
    p=replace(original(design),canvas=CanvasSpec(450,300)); im=render(p)
    assert im.mode=='RGBA' and im.size==(450,300)
    assert im.getchannel('A').getextrema()==(255,255)
    assert max(hi-lo for lo,hi in im.convert('RGB').getextrema())>15
    for l in p.layers:
        assert render_layer(l,p,(450,300)).getchannel('A').getbbox() is not None

@pytest.mark.parametrize('design',DESIGN_IDS)
def test_seed_reproduction(design):
    p=replace(original(design),canvas=CanvasSpec(300,256)); a=render(p); b=render(p)
    assert a.tobytes()==b.tobytes()
    assert a.tobytes()!=render(replace(p,seed=42)).tobytes()

def test_reorder_hide():
    p=replace(original('navy_cyan'),canvas=CanvasSpec(450,300)); a=render(p)
    hidden=replace(p,layers=(p.layers[0],replace(p.layers[1],visible=False),*p.layers[2:]))
    assert a.tobytes()!=render(hidden).tobytes()
    assert a.tobytes()!=render(replace(p,layers=tuple(reversed(p.layers)))).tobytes()

@pytest.mark.parametrize('size',[(640,360),(360,640),(400,400),(350,495)])
def test_aspect_ratio(size):
    p=replace(original('blue_halftone'),canvas=CanvasSpec(*size)); assert render(p).size==size

def test_glow_independent():
    p=replace(original('glowing_lines'),canvas=CanvasSpec(450,300)); glow=p.layers[3]
    a=render_layer(glow,p,(450,300)); source=replace(p.layers[2],visible=False)
    q=replace(p,layers=(glow,source,*p.layers[:2],*p.layers[4:]))
    assert render_layer(glow,q,(450,300)).tobytes()==a.tobytes()
    params=dict(source.params); params['colors']=((240,40,20),(240,40,20))
    q=replace(q,layers=(glow,replace(source,params=params),*q.layers[2:]))
    assert render_layer(glow,q,(450,300)).tobytes()!=a.tobytes()

@pytest.mark.parametrize('design',DESIGN_IDS)
@pytest.mark.parametrize('mode',['color','effects','all'])
def test_randomize(design,mode):
    p=original(design); q=randomize(p,mode,42); validate(q)
    assert q==randomize(p,mode,42) and q.canvas==p.canvas and q.seed==42
    assert q.layers!=p.layers
    for a,b in zip(p.layers,q.layers):
        assert (a.id,a.kind,a.blend,a.visible)==(b.id,b.kind,b.blend,b.visible)
        if mode=='color':
            assert a.opacity==b.opacity
            for k in a.params:
                if k not in ('color','colors','segments'): assert a.params[k]==b.params[k]
        elif mode=='effects':
            for k in ('color','colors'):
                if k in a.params: assert a.params[k]==b.params[k]

def test_randomize_invalid():
    p=original('navy_cyan')
    with pytest.raises(ValueError): randomize(p,'invalid',42)
    with pytest.raises(ValueError): randomize(p,'all',-1)
