"""Real Qt widget tests; skipped explicitly if the desktop dependencies are absent."""
import pytest
pytest.importorskip('PySide6', reason='PySide6 not installed: desktop verification required')
pytest.importorskip('pytestqt', reason='pytest-qt not installed')
from PySide6.QtCore import Qt
from PIL import Image
from dataclasses import replace
from background_studio.model import CanvasSpec
from background_studio.templates.registry import original
from background_studio.ui.main_window import MainWindow


@pytest.fixture
def window(qtbot):
    w = MainWindow(replace(original('navy_cyan'),canvas=CanvasSpec(300,256)))
    # Own the widget lifecycle here: pytest-qt closes registered widgets
    # before yield-fixture teardown, which can block on a dirty-project dialog.
    w.show()
    try:
        yield w
    finally:
        w.editor.mark_saved()
        w.close()
        qtbot.waitUntil(lambda: w.active_job is None and not w.isVisible(), timeout=15000)
        w.deleteLater()


def test_selection(window,qtbot):
    window.library.setCurrentRow(7)
    assert window.editor.state.design_id == 'beige_paper'
    qtbot.waitUntil(lambda: window.preview.image is not None,timeout=10000)
    assert window.library.currentItem().data(Qt.ItemDataRole.UserRole)=='beige_paper'


def test_layer_controls(window):
    window.layer_panel.list.setCurrentRow(0)
    layer_id = window.layer_panel.selected_id()
    window.layer_panel.visible.setChecked(False)
    window.layer_panel.opacity.setValue(24)
    window.layer_panel.blend.setCurrentText('multiply')
    layer = next(l for l in window.editor.state.layers if l.id==layer_id)
    assert not layer.visible and layer.opacity==24 and layer.blend=='multiply'
    window.layer_panel.down.click()
    assert window.editor.state.layers[-2].id == layer_id
    window.layer_panel.reset.click()
    assert next(l for l in window.editor.state.layers if l.id==layer_id).visible


def test_resolution_and_validation(window):
    window.settings.width.setValue(8192)
    window.settings.height.setValue(8192)
    window.settings.apply_canvas.click()
    assert window.editor.state.canvas==CanvasSpec(300,256)
    window.settings.width.setValue(1920); window.settings.height.setValue(1080)
    window.settings.apply_canvas.click()
    assert window.editor.state.canvas==CanvasSpec(1920,1080)


def test_latest_preview(window,qtbot):
    qtbot.waitUntil(lambda: window.preview.image is not None,timeout=10000)
    previous = window.preview.image
    stale = window.preview_request[0]
    window.editor.set_seed(123); window.changed()
    window.accept_preview(stale,Image.new('RGBA',(17,17)))
    assert window.preview.image is previous
    qtbot.waitUntil(lambda: window.preview.image is not previous,timeout=10000)


def test_unsaved_close(window,monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    window.editor.set_seed(123)
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k: QMessageBox.StandardButton.Cancel)
    assert not window.close()
    assert window.isVisible()


def test_close_during_render(window,qtbot):
    window.start_preview()
    window.editor.mark_saved()
    window.close()
    qtbot.waitUntil(lambda: window.active_job is None,timeout=15000)
    qtbot.waitUntil(lambda: not window.isVisible(),timeout=15000)


def test_batch_dialog_request(window,tmp_path):
    from background_studio.ui.batch_dialog import BatchDialog
    dialog=BatchDialog(window.editor.state,window)
    dialog.directory.setText(str(tmp_path)); dialog.variations.setValue(2)
    dialog._submit()
    assert dialog.request is not None
    assert dialog.request.design_ids==('navy_cyan',)
    assert dialog.request.variations==2 and dialog.request.canvases==(CanvasSpec(300,256),)


def test_final_job_produces_real_output(window,qtbot,tmp_path):
    from background_studio.ui.worker import JobThread
    from background_studio.export.image_writer import write_image
    from background_studio.engine.renderer import render
    p=tmp_path/'test.png'; state=window.editor.state
    window._start_final(JobThread('export',lambda cancel,progress:write_image(render(state,cancel=cancel),p,cancel=cancel),parent=window))
    qtbot.waitUntil(lambda: not window.final_active,timeout=15000)
    assert window.progress.value()==100
    with Image.open(p) as im:
        im.load(); assert im.size==(300,256)
