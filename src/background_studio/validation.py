"""Validate untrusted project settings before allocating image buffers."""
import math
from collections.abc import Mapping
from .model import ProjectState, CanvasSpec, LayerState
from .templates.registry import original

BLENDS = ('normal','screen','overlay','multiply')

def _int(v,lo,hi,label):
    if type(v) is not int or not lo<=v<=hi:
        raise ValueError(f'Invalid {label}: expected integer {lo}..{hi}')

def _num(v,lo,hi,label):
    if type(v) not in (int,float) or not lo<=v<=hi or not math.isfinite(v):
        raise ValueError(f'Invalid {label}: expected finite value {lo}..{hi}')

def _color(v):
    if not isinstance(v,tuple) or len(v)!=3: raise ValueError('Invalid RGB color')
    for x in v: _int(x,0,255,'RGB component')

def _shape(v,ref,key):
    if isinstance(ref,tuple):
        if not isinstance(v,tuple) or len(v)!=len(ref): raise ValueError(f'Invalid shape: {key}')
        for x,y in zip(v,ref): _shape(x,y,key)
    elif isinstance(ref,str):
        if v!=ref: raise ValueError(f'Invalid immutable parameter: {key}')
    else:
        _num(v,-10000,10000,key)

def _params(params,ref):
    if not isinstance(params,Mapping) or set(params)!=set(ref): raise ValueError('Missing/unknown layer parameters')
    for k,v in params.items():
        _shape(v,ref[k],k)
        if k=='color': _color(v)
        elif k=='colors':
            for c in v: _color(c)
        elif k in ('rows','cols','count'):
            _int(v,1,{'rows':128,'cols':128,'count':1000}[k],k)
        elif k=='counts':
            for n in v: _int(n,1,100,k)
        elif k in ('width','width_scale','spacing','radius','falloff','widths','length_base','length_gain','radius_gain','radius_base'):
            for n in v if isinstance(v,tuple) else (v,): _num(n,.01,3000,k)
        elif k in ('blur','amount'): _num(v,0,300 if k=='blur' else 100,k)
        elif k in ('angle','angle_offset'): _num(v,-360,360,k)
        elif k=='cutoff': _num(v,0,1,k)
        elif k in ('alpha_base','alpha_gain'): _num(v,0,100,k)
        elif k=='segments':
            for s in v:
                _color(s[5]); _num(s[4],.01,3000,'line width'); _num(s[6],0,100,'line opacity')

def validate(state: ProjectState) -> None:
    if not isinstance(state,ProjectState) or not isinstance(state.canvas,CanvasSpec): raise ValueError('Invalid project')
    ref=original(state.design_id)
    c=state.canvas
    _int(c.width,256,8192,'width'); _int(c.height,256,8192,'height'); _int(c.ppi,72,600,'PPI')
    if c.width*c.height>33177600: raise ValueError('Canvas exceeds pixel limit')
    _int(state.seed,0,4294967295,'seed')
    known={l.id:l for l in ref.layers}
    if len(state.layers)!=len(known): raise ValueError('Wrong layer count')
    seen=set()
    for l in state.layers:
        if not isinstance(l,LayerState) or not isinstance(l.id,str) or l.id not in known or l.id in seen: raise ValueError('Unknown or duplicate layer ID')
        seen.add(l.id); default=known[l.id]
        if l.kind!=default.kind or l.name!=default.name: raise ValueError('Wrong layer type/name')
        if type(l.visible) is not bool or l.blend not in BLENDS: raise ValueError('Invalid visibility or blend')
        _int(l.opacity,0,100,'opacity'); _params(l.params,default.params)
