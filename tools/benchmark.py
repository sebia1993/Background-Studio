"""Measure representative preview and full-size rendering on the active host."""
from dataclasses import replace
import json
import platform
import statistics
import time
from pathlib import Path

import numpy
from PIL import Image, __version__ as pillow_version

from background_studio.engine.renderer import render
from background_studio.model import CanvasSpec
from background_studio.templates.registry import DESIGN_IDS, original


def main():
    try:
        import resource
    except ImportError:
        resource = None
    def rss_mib():
        if resource is None:
            return None
        raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(raw / (1024*1024 if platform.system() == 'Darwin' else 1024), 2)
    timings=[]
    for i in range(20):
        state = original(DESIGN_IDS[i % len(DESIGN_IDS)])
        t=time.perf_counter(); image=render(state,preview=True); timings.append(time.perf_counter()-t)
        assert image.size == (960,640)
        del image
    preview_peak=rss_mib()
    state=replace(original('pastel_mesh'),canvas=CanvasSpec(7680,4320))
    t=time.perf_counter(); image=render(state); full_seconds=time.perf_counter()-t
    assert image.mode=='RGBA' and image.size==(7680,4320)
    full_peak=rss_mib()
    # Decode a lossless 8K PNG without retaining full-size files in the checkpoint.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/'8k.png'; image.save(p,compress_level=1)
        with Image.open(p) as decoded:
            decoded.load(); assert decoded.size==image.size and decoded.mode==image.mode
    result={
        'environment':platform.platform(),'python':platform.python_version(),
        'pillow':pillow_version,'numpy':numpy.__version__,
        'preview_count':len(timings),'preview_median_ms':round(statistics.median(timings)*1000,2),
        'preview_max_ms':round(max(timings)*1000,2),'preview_peak_rss_mib':preview_peak,
        '8k_design':'pastel_mesh','8k_render_seconds':round(full_seconds,3),'8k_render_peak_rss_mib':full_peak,
        '8k_png_decoded':True,'process_peak_after_decode_mib':rss_mib(),
    }
    print(json.dumps(result,indent=2,ensure_ascii=False))

if __name__=='__main__': main()
