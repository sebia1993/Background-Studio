"""Qt-independent sequential rendering entry point."""
from collections.abc import Callable
from PIL import Image
from ..model import ProjectState
from ..validation import validate
from .coordinates import preview_size,Coordinates
from ..templates import patterns
from .compositor import composite
from .preview_cache import LayerPreviewCache
from . import primitives,noise

class RenderCancelled(Exception): pass


def render_layer(layer,state,size):
    p=layer.params
    if layer.kind=='gradient': return primitives.gradient(size,**p)
    if layer.kind=='mist': return primitives.mist(size,**p)
    if layer.kind=='polygon': return primitives.polygon(size,**p)
    if layer.kind=='lines': return primitives.lines(size,**p)
    if layer.kind=='grain': return noise.grain(size,p['amount'],noise.layer_seed(state.seed,state.design_id,layer.id))
    if layer.kind=='diagonals': return patterns.diagonals(size,p)
    if layer.kind=='glow':
        source=next(l for l in state.layers if l.id==p['source_id'])
        return patterns.glow(render_layer(source,state,size),p['blur']*Coordinates(*size).scale)
    if layer.kind=='halftone': return patterns.halftone(size,p)
    if layer.kind=='frame': return patterns.frame(size,p)
    if layer.kind in ('grid','junctions'): return patterns.grid(size,p,layer.kind=='junctions')
    if layer.kind=='fibers': return patterns.fibers(size,p,state.seed)
    raise ValueError(f'Unknown renderer: {layer.kind}')


def render(state:ProjectState,*,preview:bool=False,cancel:Callable[[],bool]|None=None,progress:Callable[[int,int],None]|None=None,layer_cache:LayerPreviewCache|None=None)->Image.Image:
    validate(state)
    def check():
        if cancel is not None and cancel(): raise RenderCancelled('Render cancelled')
    check(); size=(state.canvas.width,state.canvas.height)
    if preview: size=preview_size(size)
    else: layer_cache=None
    out=Image.new('RGBA',size)
    for index,layer in enumerate(state.layers,1):
        check()
        if layer.visible and layer.opacity:
            source=layer_cache.get(layer,state,size) if layer_cache is not None else None
            if source is None:
                source=render_layer(layer,state,size); check()
                if layer_cache is not None: layer_cache.put(layer,state,size,source)
            check()
            out=composite(out,source,layer.opacity,layer.blend); del source
        check()
        if progress: progress(index,len(state.layers))
    check(); return out
