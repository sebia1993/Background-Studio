from dataclasses import replace
import pytest
from background_studio.model import CanvasSpec
from background_studio.templates.registry import original
from background_studio.engine.renderer import render


def test_layer_edit_is_immutable_and_marks_dirty():
    from background_studio.ui.editor import Editor
    e = Editor(original('navy_cyan'))
    old = e.state
    e.edit_layer('grain', visible=False, opacity=31, blend='multiply')
    l = next(l for l in e.state.layers if l.id == 'grain')
    assert (l.visible, l.opacity, l.blend) == (False, 31, 'multiply')
    assert old.layers[-1].visible and e.dirty
    e.reset_layer('grain')
    assert e.state == old and not e.dirty


def test_reorder_and_reset_preserve_canvas_and_seed():
    from background_studio.ui.editor import Editor
    e = Editor(original('navy_cyan'))
    e.set_canvas(CanvasSpec(1920, 1080, 150)); e.set_seed(4294967295)
    first = e.state.layers[0].id
    e.move_layer(first, 1)
    assert e.state.layers[1].id == first
    e.reset_design()
    assert e.state.layers == original('navy_cyan').layers
    assert e.state.canvas == CanvasSpec(1920, 1080, 150)
    assert e.state.seed == 4294967295


def test_invalid_edit_does_not_replace_state():
    from background_studio.ui.editor import Editor
    e = Editor(original('navy_cyan')); previous = e.state
    for operation in (lambda: e.set_canvas(CanvasSpec(8192,8192)),
                      lambda: e.set_seed(-1), lambda: e.edit_layer('grain', opacity=101),
                      lambda: e.set_parameter('grain','amount',(), float('nan'))):
        with pytest.raises(ValueError): operation()
        assert e.state is previous and not e.dirty


def test_nested_color_change_renders_and_randomize_preserves_canvas():
    from background_studio.ui.editor import Editor
    e = Editor(replace(original('navy_cyan'),canvas=CanvasSpec(300,256)))
    before = render(e.state).tobytes()
    e.set_parameter('base','colors',(0,), (255,0,0))
    assert e.state.layers[0].params['colors'][0] == (255,0,0)
    assert render(e.state).tobytes() != before
    e.randomize('all',42)
    assert e.state.canvas == CanvasSpec(300,256) and e.state.seed == 42


def test_project_switch_and_saved_snapshot():
    from background_studio.ui.editor import Editor
    e = Editor(original('navy_cyan'))
    e.set_seed(23); e.mark_saved()
    assert not e.dirty
    e.set_seed(24); assert e.dirty
    e.load(original('beige_paper'))
    assert e.state.design_id == 'beige_paper' and not e.dirty


def test_latest_preview_invalidates_immediately_and_cancellation():
    from background_studio.ui.editor import PreviewGate
    g = PreviewGate()
    n, event = g.invalidate(); assert g.accepts(n)
    m, event2 = g.invalidate()
    assert m > n and event.is_set() and not event2.is_set()
    assert not g.accepts(n) and g.accepts(m)
    g.close()
    assert event2.is_set() and not g.accepts(m)


def test_preview_cache_is_bounded_and_separates_canvas_and_seed():
    from background_studio.ui.editor import PreviewCache
    from PIL import Image
    c=PreviewCache(max_bytes=32)
    s=original('navy_cyan'); other=replace(s,seed=1)
    img=Image.new('RGBA',(2,2),'red'); c.put(s,img)
    c.put(other,img)
    assert c.get(s).getpixel((0,0))==(255,0,0,255)
    third=replace(s,canvas=CanvasSpec(300,256)); c.put(third,img)
    assert c.get(other) is None and c.get(s) is not None
    c.put(other,Image.new('RGBA',(4,4)))
    assert c.get(other) is None and c.bytes_used<=32
    # Mutating retrieved pixels must not alter cache content.
    out=c.get(s); out.putpixel((0,0),(0,0,0,0))
    assert c.get(s).getpixel((0,0))==(255,0,0,255)
