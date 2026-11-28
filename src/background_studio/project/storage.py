"""Versioned JSON project storage. No executable project serialization."""
import json
from collections.abc import Mapping
from pathlib import Path
from ..model import ProjectState,CanvasSpec,LayerState
from ..validation import validate
from .atomic import atomic_write

SCHEMA_VERSION=1
ENGINE_VERSION='0.1.0.dev0'
MAX_PROJECT_BYTES=1024*1024


def thaw(value):
    if isinstance(value,Mapping): return {k:thaw(v) for k,v in value.items()}
    if isinstance(value,tuple): return [thaw(v) for v in value]
    return value


def project_dict(state:ProjectState)->dict:
    validate(state)
    return {'schema_version':SCHEMA_VERSION,'engine_version':ENGINE_VERSION,'design_id':state.design_id,
        'canvas':{'width':state.canvas.width,'height':state.canvas.height,'ppi':state.canvas.ppi,'color_space':'sRGB'},
        'seed':state.seed,'parameters':{},'layers':[{'id':l.id,'name':l.name,'kind':l.kind,'visible':l.visible,
            'opacity':l.opacity,'blend':l.blend,'params':thaw(l.params)} for l in state.layers],
        'export':{'format':'png','quality':95}}


def _keys(data,keys):
    if not isinstance(data,dict) or set(data)!=set(keys): raise ValueError('Unexpected or missing project fields')


def parse_project(data:dict)->ProjectState:
    _keys(data,('schema_version','engine_version','design_id','canvas','seed','parameters','layers','export'))
    if type(data['schema_version']) is not int or data['schema_version']!=SCHEMA_VERSION: raise ValueError('Unsupported project schema')
    if not isinstance(data['engine_version'],str) or not data['engine_version']: raise ValueError('Invalid engine version')
    if data['parameters']!={}: raise ValueError('Unsupported project parameters')
    _keys(data['canvas'],('width','height','ppi','color_space'))
    c=data['canvas']
    if c['color_space']!='sRGB': raise ValueError('Unsupported color space')
    _keys(data['export'],('format','quality'))
    e=data['export']
    if e['format'] not in ('png','jpg','webp') or type(e['quality']) is not int or not 1<=e['quality']<=100: raise ValueError('Invalid export settings')
    if not isinstance(data['layers'],list) or not 1<=len(data['layers'])<=7: raise ValueError('Invalid layer list')
    layers=[]
    for l in data['layers']:
        _keys(l,('id','name','kind','visible','opacity','blend','params'))
        layers.append(LayerState(**l))
    state=ProjectState(data['design_id'],CanvasSpec(c['width'],c['height'],c['ppi']),data['seed'],tuple(layers))
    validate(state); return state


def _unique_pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError('Duplicate JSON key')
        result[k]=v
    return result


def _reject_constant(value): raise ValueError(f'Invalid numeric constant {value}')


def load_project(path:Path)->ProjectState:
    with Path(path).open('rb') as f: raw=f.read(MAX_PROJECT_BYTES+1)
    if len(raw)>MAX_PROJECT_BYTES: raise ValueError('Project exceeds 1 MiB')
    try: return parse_project(json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_unique_pairs,parse_constant=_reject_constant))
    except (TypeError,KeyError,RecursionError,UnicodeError) as e: raise ValueError('Invalid project JSON') from e


def save_project(state:ProjectState,path:Path)->Path:
    path=Path(path)
    if not path.name.lower().endswith('.bgstudio.json'): raise ValueError('Use .bgstudio.json extension')
    raw=json.dumps(project_dict(state),ensure_ascii=False,allow_nan=False,indent=2).encode('utf-8')
    if len(raw)>MAX_PROJECT_BYTES: raise ValueError('Project exceeds 1 MiB')
    return atomic_write(path,lambda temp:temp.write_bytes(raw))
