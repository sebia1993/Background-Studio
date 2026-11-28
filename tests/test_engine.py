from dataclasses import replace
import pytest
from PIL import Image
from background_studio.engine.compositor import composite
from background_studio.engine.primitives import gradient
from background_studio.engine.renderer import render,RenderCancelled
from background_studio.templates.registry import original
from background_studio.model import CanvasSpec

@pytest.mark.parametrize('mode,expected',[('normal',128),('screen',160),('overlay',64),('multiply',32)])
def test_blends(mode,expected):
    a=Image.new('RGBA',(1,1),(64,64,64,255)); b=Image.new('RGBA',(1,1),(128,128,128,255))
    p=composite(a,b,100,mode).getpixel((0,0))
    assert p[3]==255 and all(abs(c-expected)<=1 for c in p[:3])

@pytest.mark.parametrize('mode',['normal','screen','overlay','multiply'])
def test_transparent_base(mode):
    a=Image.new('RGBA',(1,1),(77,99,11,0)); b=Image.new('RGBA',(1,1),(128,80,17,128))
    assert composite(a,b,100,mode).getpixel((0,0))==(128,80,17,128)

def test_transparent_source():
    a=Image.new('RGBA',(1,1),(50,70,90,128)); b=Image.new('RGBA',(1,1),(255,1,1,0))
    assert composite(a,b,100,'screen').getpixel((0,0))==(50,70,90,128)

def test_partial_alpha():
    a=Image.new('RGBA',(1,1),(0,0,255,128)); b=Image.new('RGBA',(1,1),(255,0,0,128))
    assert composite(a,b,100,'normal').getpixel((0,0))==(170,0,85,192)

def test_opacity():
    a=Image.new('RGBA',(1,1),(0,0,0,255)); b=Image.new('RGBA',(1,1),(255,255,255,255))
    assert composite(a,b,0,'normal').getpixel((0,0))==(0,0,0,255)
    assert composite(a,b,50,'normal').getpixel((0,0))==(128,128,128,255)
    assert composite(a,b,100,'normal').getpixel((0,0))==(255,255,255,255)

@pytest.mark.parametrize('angle,coords',[(0,[(0,0),(2,0),(4,0)]),(90,[(0,0),(0,2),(0,4)])])
def test_gradient(angle,coords):
    im=gradient((5,5),((0,0,0),(50,100,150),(255,255,255)),angle)
    assert [im.getpixel(x) for x in coords]==[(0,0,0,255),(50,100,150,255),(255,255,255,255)]

def test_preview_size():
    p=original('navy_cyan'); p=replace(p,layers=tuple(replace(l,visible=i==0) for i,l in enumerate(p.layers)))
    assert render(p,preview=True).size==(960,640)
    assert render(replace(p,canvas=CanvasSpec(1440,2560)),preview=True).size==(540,960)

def test_cancel_before():
    with pytest.raises(RenderCancelled): render(original('navy_cyan'),cancel=lambda:True)

def test_cancel_between_layers():
    p=replace(original('navy_cyan'),canvas=CanvasSpec(300,256)); calls=[]
    with pytest.raises(RenderCancelled): render(p,cancel=lambda:bool(calls),progress=lambda n,t:calls.append(n))
    assert calls==[1]

def test_hidden_layers_transparency():
    p=original('navy_cyan'); p=replace(p,canvas=CanvasSpec(256,256),layers=tuple(replace(l,visible=False) for l in p.layers))
    assert render(p).getbbox() is None
