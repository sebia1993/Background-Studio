"""Executable diagnostic: exercise the bundled renderer and image codecs without Qt.

All sample files are temporary; the caller gets a durable JSON evidence report.
This deliberately does not certify GUI, Windows performance or license compliance.
"""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import platform
import sys
import time

from PIL import Image
from .engine.renderer import render
from .export.batch import BatchRequest, run_batch
from .export.image_writer import write_image
from .model import CanvasSpec
from .project.atomic import atomic_write
from .project.storage import load_project, save_project
from .templates.registry import DESIGN_IDS, original, randomize


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _verify_image(path, size, mode, expected=None):
    with Image.open(path) as decoded:
        decoded.load()
        require(decoded.size == size and decoded.mode == mode, f'Unexpected image format: {path.name}')
        require(bool(decoded.info.get('icc_profile')), f'Missing ICC profile: {path.name}')
        if expected is not None:
            require(decoded.tobytes() == expected, f'Pixel mismatch: {path.name}')


def _batch_evidence(result):
    return {key:getattr(result,key) for key in ('success','failed','cancelled')}


def run_self_check(directory):
    """Return zero only after successful diagnostic and committed evidence."""
    directory = Path(directory)
    report = {'status':'failed','frozen':bool(getattr(sys,'frozen',False)),
              'platform':platform.platform(),'python':platform.python_version(),
              'designs':{},'formats':[]}
    start = time.monotonic()
    try:
        # Refuse nonempty destinations instead of overwriting previous evidence.
        directory.mkdir(parents=True, exist_ok=True)
        require(not any(directory.iterdir()), 'Diagnostic output directory must be empty.')
    except (OSError, RuntimeError) as exc:
        if sys.stderr is not None: print(str(exc), file=sys.stderr)
        return 2
    try:
        with TemporaryDirectory(prefix='samples-',dir=directory) as scratch:
            work = Path(scratch)
            size = (450,300)
            for design in DESIGN_IDS:
                state = replace(randomize(original(design),'all',20261128), canvas=CanvasSpec(*size))
                project = work/f'{design}.bgstudio.json'
                save_project(state,project)
                pixels = render(state).tobytes()
                actual = render(load_project(project))
                require(actual.size==size and actual.tobytes()==pixels, f'Project round-trip mismatch: {design}')
                path = write_image(actual,work/f'{design}.png')
                _verify_image(path,size,'RGBA',pixels)
                report['designs'][design] = hashlib.sha256(pixels).hexdigest()
            report['formats'].append('png')
            opaque = render(replace(original('navy_cyan'),canvas=CanvasSpec(*size)))
            for fmt,mode in [('jpg','RGB'),('webp','RGBA')]:
                path=write_image(opaque,work/f'codec.{fmt}')
                # Pillow can decode fully opaque WebP as RGB. Validate lossless RGB pixels.
                if fmt=='webp':
                    with Image.open(path) as decoded:
                        decoded.load()
                        require(decoded.size==size and decoded.info.get('icc_profile') and decoded.convert('RGBA').tobytes()==opaque.tobytes(),'WebP round-trip mismatch')
                else:
                    _verify_image(path,size,mode)
                report['formats'].append(fmt)
            batch_dir=work/'batch';batch_dir.mkdir()
            request=BatchRequest(('navy_cyan','beige_paper'),3,(CanvasSpec(300,256),CanvasSpec(450,300)),'png',batch_dir,20261128,'all')
            result=run_batch(request)
            report['batch']=_batch_evidence(result)
            require(report['batch']=={'success':12,'failed':0,'cancelled':0},'Batch did not complete all twelve images')
            manifest=json.loads(result.manifest.read_text(encoding='utf-8'))
            require(len(manifest['items'])==12,'Batch manifest count mismatch')
            for item in manifest['items']:
                require(item['status']=='success','Batch manifest item not successful')
                _verify_image(batch_dir/item['path'],(item['width'],item['height']),'RGBA')
            cancelled=run_batch(request,cancel=lambda:True)
            report['cancelled_batch']=_batch_evidence(cancelled)
            require(report['cancelled_batch']=={'success':0,'failed':0,'cancelled':12},'Batch cancellation failed')
        report['status']='passed'
    except Exception as exc:
        report['error']=f'{type(exc).__name__}: {exc}'
    report['elapsed_seconds']=round(time.monotonic()-start,3)
    try:
        atomic_write(directory/'self-check.json',lambda temp:temp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'))
    except OSError as exc:
        if sys.stderr is not None: print(str(exc),file=sys.stderr)
        return 2
    return 0 if report['status']=='passed' else 1
