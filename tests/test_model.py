from dataclasses import replace
import pytest
from background_studio.model import CanvasSpec
from background_studio.templates.registry import original
from background_studio.validation import validate

@pytest.mark.parametrize('size',[(6000,4000),(7680,4320),(256,256),(8192,256)])
def test_valid_dimensions(size):
    validate(replace(original('navy_cyan'),canvas=CanvasSpec(*size)))

@pytest.mark.parametrize('size',[(8192,8192),(255,256),(256,8193),(6000,4000,601),(6000,4000,71),(True,256),(256.5,256)])
def test_invalid_dimensions(size):
    with pytest.raises(ValueError): validate(replace(original('navy_cyan'),canvas=CanvasSpec(*size)))

@pytest.mark.parametrize('seed',[-1,4294967296,True,1.5])
def test_invalid_seed(seed):
    with pytest.raises(ValueError): validate(replace(original('navy_cyan'),seed=seed))

def test_duplicate_layer():
    p=original('navy_cyan')
    with pytest.raises(ValueError): validate(replace(p,layers=(p.layers[0],)*len(p.layers)))

@pytest.mark.parametrize('changes',[{'blend':'unknown'},{'id':'unknown'},{'visible':1},{'opacity':101},{'params':{'amount':float('nan')}},{'kind':'unknown'}])
def test_invalid_layer(changes):
    p=original('navy_cyan')
    with pytest.raises(ValueError): validate(replace(p,layers=(replace(p.layers[0],**changes),*p.layers[1:])))

def test_invalid_design():
    with pytest.raises(ValueError): validate(replace(original('navy_cyan'),design_id='unknown'))

def test_invalid_color():
    p=original('navy_cyan'); params=dict(p.layers[0].params); params['colors']=((300,0,0),*params['colors'][1:])
    with pytest.raises(ValueError): validate(replace(p,layers=(replace(p.layers[0],params=params),*p.layers[1:])))

def test_snapshot_immutable():
    p=original('navy_cyan'); colors=[[8,18,49],[16,46,89],[16,105,132]]
    l=replace(p.layers[0],params={'colors':colors,'angle':0})
    colors[0][0]=99
    assert l.params['colors'][0][0]==8
    with pytest.raises(TypeError): l.params['angle']=90
