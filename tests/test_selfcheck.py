"""Check the actual desktop entrypoint's dependency-free diagnostic path."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def invoke(directory):
    env = os.environ.copy()
    env['PYTHONPATH'] = str(ROOT / 'src')
    return subprocess.run([sys.executable, '-m', 'background_studio', '--self-check', str(directory)],
                          cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)


def test_entrypoint_self_check_runs_all_workflows(tmp_path):
    target = tmp_path / '한글 test output'
    result = invoke(target)
    assert result.returncode == 0, result.stderr
    report = json.loads((target/'self-check.json').read_text(encoding='utf-8'))
    assert report['status'] == 'passed'
    assert report['frozen'] is False
    assert set(report['designs']) == {'navy_cyan', 'white_diagonal', 'glowing_lines', 'blue_halftone', 'pastel_mesh', 'black_gold', 'digital_grid', 'beige_paper'}
    assert report['formats'] == ['png', 'jpg', 'webp']
    assert report['batch']['success'] == 12
    assert report['cancelled_batch']['cancelled'] == 12
    assert not list(target.glob('*.png'))


def test_entrypoint_self_check_preserves_existing_files(tmp_path):
    target = tmp_path / 'existing'; target.mkdir()
    old = target/'self-check.json'; old.write_text('old', encoding='utf-8')
    result = invoke(target)
    assert result.returncode != 0
    assert old.read_text(encoding='utf-8') == 'old'
