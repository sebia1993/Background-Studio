import json
from dataclasses import replace
import pytest
from background_studio.templates.registry import DESIGN_IDS, original,randomize
from background_studio.project.storage import load_project,save_project

@pytest.mark.parametrize('design',DESIGN_IDS)
def test_roundtrip(tmp_path,design):
    p=randomize(original(design),'all',42)
    p=replace(p,layers=tuple(reversed(p.layers)))
    path=tmp_path/'배경 디자인.bgstudio.json'; assert save_project(p,path)==path
    assert load_project(path)==p
    data=json.loads(path.read_text('utf-8')); assert data['schema_version']==1 and data['canvas']['color_space']=='sRGB'

@pytest.mark.parametrize('bad',['{broken','{"schema_version":2}','{"schema_version":1,"schema_version":1}', '{"schema_version":NaN}'])
def test_bad_json(tmp_path,bad):
    path=tmp_path/'bad.bgstudio.json'; path.write_text(bad)
    with pytest.raises(ValueError): load_project(path)

def test_unknown_layer_id(tmp_path):
    path=tmp_path/'bad.bgstudio.json'; save_project(original('navy_cyan'),path)
    data=json.loads(path.read_text()); data['layers'][1]['id']=data['layers'][0]['id']; path.write_text(json.dumps(data))
    with pytest.raises(ValueError): load_project(path)

def test_oversize(tmp_path):
    path=tmp_path/'huge.bgstudio.json'; path.write_bytes(b' '*(1024*1024+1))
    with pytest.raises(ValueError): load_project(path)

def test_project_no_overwrite(tmp_path):
    path=tmp_path/'exists.bgstudio.json'; path.write_bytes(b'existing')
    with pytest.raises(FileExistsError): save_project(original('navy_cyan'),path)
    assert path.read_bytes()==b'existing' and list(tmp_path.iterdir())==[path]
