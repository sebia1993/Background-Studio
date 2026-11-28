from dataclasses import replace
from pathlib import Path

from PIL import Image

from background_studio.engine.renderer import render
from background_studio.model import CanvasSpec
from background_studio.templates.registry import DESIGN_IDS, original, randomize
from background_studio.project.storage import save_project, load_project
from background_studio.export.image_writer import write_image


def test_project_export_roundtrip(tmp_path):
    for design in DESIGN_IDS:
        state = replace(randomize(original(design), 'all', 20261128), canvas=CanvasSpec(450,300))
        project_path = tmp_path / f'{design}.bgstudio.json'
        save_project(state, project_path)
        restored = load_project(project_path)
        expected = render(state)
        actual = render(restored)
        assert actual.tobytes() == expected.tobytes()
        path = tmp_path / f'{design}.png'
        write_image(actual, path)
        with Image.open(path) as check:
            check.load()
            assert check.mode == 'RGBA' and check.size == (450,300)
            assert check.tobytes() == expected.tobytes()


def test_twenty_preview_renders():
    state = original('navy_cyan')
    for i in range(20):
        actual = render(randomize(state, 'all', i), preview=True)
        assert actual.size == (960,640)
        assert actual.getchannel('A').getextrema()[1] == 255
