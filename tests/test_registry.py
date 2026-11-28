import pytest
from background_studio.templates.registry import DESIGN_IDS,original
from background_studio.validation import validate

CASES=[
 ('navy_cyan',5,((8,18,49),(16,46,89),(16,105,132)),[100,48,45,48,22],['normal']*4+['overlay']),
 ('white_diagonal',7,((250,251,252),(237,242,247),(215,225,234)),[100,24,100,20,100,70,17],['normal']*6+['overlay']),
 ('glowing_lines',6,((9,15,38),(15,36,68),(8,22,46)),[100,45,78,58,80,18],['normal']*2+['screen']*3+['overlay']),
 ('blue_halftone',5,((12,29,62),(25,70,126),(32,106,151)),[100,35,78,78,19],['normal']*2+['screen']*2+['overlay']),
 ('pastel_mesh',7,((206,204,245),(235,218,245),(247,215,226)),[100,65,65,58,50,65,20],['normal']*6+['overlay']),
 ('black_gold',5,((13,15,19),(30,32,38),(10,12,16)),[100,20,100,80,20],['normal']*4+['overlay']),
 ('digital_grid',5,((8,21,42),(17,47,79),(9,27,50)),[100,44,65,70,18],['normal']*2+['screen']*2+['overlay']),
 ('beige_paper',5,((249,244,232),(239,230,212),(219,202,177)),[100,63,25,32,18],['normal']*3+['overlay','normal']),
]

def test_registry():
    assert DESIGN_IDS==tuple(x[0] for x in CASES)
    assert sum(len(original(x).layers) for x in DESIGN_IDS)==45

@pytest.mark.parametrize('design,count,colors,opacity,blend',CASES)
def test_original_recipe(design,count,colors,opacity,blend):
    p=original(design); validate(p)
    assert len(p.layers)==count
    assert p.layers[0].params['colors']==colors
    assert [l.opacity for l in p.layers]==opacity
    assert [l.blend for l in p.layers]==blend
    assert (p.canvas.width,p.canvas.height,p.canvas.ppi,p.seed)==(6000,4000,300,8719)

def test_original_mist_coordinates():
    p=original('navy_cyan'); l=p.layers[1]
    assert l.name=='02 - Indigo atmosphere'
    assert l.params['center']==(330,200)
    assert l.params['radius']==(420,250)
    assert l.params['color']==(48,60,145)
    assert l.params['blur']==115

def test_glow_reference():
    p=original('glowing_lines')
    assert p.layers[3].params['source_id']==p.layers[2].id
    assert p.layers[3].params['blur']==9
