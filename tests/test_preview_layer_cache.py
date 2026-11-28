from dataclasses import replace
from background_studio.engine.renderer import render
from background_studio.model import CanvasSpec
from background_studio.templates.registry import original
from background_studio.ui.editor import Editor


def project(design):
    return replace(original(design),canvas=CanvasSpec(384,256))


def test_opacity_edit_reuses_unchanged_pixel_layers():
    from background_studio.engine.preview_cache import LayerPreviewCache
    state=project('navy_cyan'); cache=LayerPreviewCache()
    render(state,preview=True,layer_cache=cache)
    assert cache.misses==5 and cache.hits==0
    editor=Editor(state); editor.edit_layer('grain',opacity=31)
    cached=render(editor.state,preview=True,layer_cache=cache)
    assert cached.tobytes()==render(editor.state,preview=True).tobytes()
    assert cache.misses==5 and cache.hits==5


def test_parameter_and_seed_changes_invalidate_only_dependent_layers():
    from background_studio.engine.preview_cache import LayerPreviewCache
    cache=LayerPreviewCache(); editor=Editor(project('navy_cyan'))
    render(editor.state,preview=True,layer_cache=cache)
    editor.set_parameter('base','colors',(0,),(255,0,0))
    result=render(editor.state,preview=True,layer_cache=cache)
    assert result.tobytes()==render(editor.state,preview=True).tobytes()
    assert cache.misses==6 and cache.hits==4
    editor.set_seed(42)
    result=render(editor.state,preview=True,layer_cache=cache)
    assert result.tobytes()==render(editor.state,preview=True).tobytes()
    assert cache.misses==7 and cache.hits==8


def test_glow_invalidates_when_source_pixels_change():
    from background_studio.engine.preview_cache import LayerPreviewCache
    cache=LayerPreviewCache(); editor=Editor(project('glowing_lines'))
    state=editor.state; glow=next(l for l in state.layers if l.kind=='glow')
    source=next(l for l in state.layers if l.id==glow.params['source_id'])
    assert source.kind=='diagonals' and source.visible and glow.visible
    render(state,preview=True,layer_cache=cache); misses=cache.misses
    editor.set_parameter(source.id,'colors',(0,),(255,128,64))
    result=render(editor.state,preview=True,layer_cache=cache)
    assert result.tobytes()==render(editor.state,preview=True).tobytes()
    assert cache.misses==misses+2


def test_cache_is_bounded_and_full_render_never_reads_or_populates_it():
    from background_studio.engine.preview_cache import LayerPreviewCache
    cache=LayerPreviewCache(max_bytes=384*256*4*2); state=project('navy_cyan')
    render(state,preview=True,layer_cache=cache)
    assert cache.bytes_used==384*256*4*2
    old=(cache.hits,cache.misses,cache.bytes_used)
    assert render(state,layer_cache=cache).tobytes()==render(state).tobytes()
    assert (cache.hits,cache.misses,cache.bytes_used)==old
    render(replace(state,canvas=CanvasSpec(512,256)),preview=True,layer_cache=cache)
    assert cache.bytes_used<=cache.max_bytes
