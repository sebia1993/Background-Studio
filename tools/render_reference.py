"""Generate and decode source-size PNGs and retain compact QA thumbnails."""
import argparse,hashlib,platform,time,json,tempfile
from pathlib import Path
from dataclasses import replace
from PIL import Image,ImageDraw
from background_studio.model import CanvasSpec
from background_studio.templates.registry import DESIGN_IDS,original
from background_studio.engine.renderer import render
try:
    import resource
except ImportError:
    resource=None


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--out',type=Path,default=Path('docs/qa')); parser.add_argument('--quick',action='store_true'); parser.add_argument('--designs',nargs='+',choices=DESIGN_IDS,default=DESIGN_IDS); args=parser.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    sizes=[(450,300)] if args.quick else [(3000,2000),(6000,4000)]
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        for design in args.designs:
            for w,h in sizes:
                start=time.perf_counter(); im=render(replace(original(design),canvas=CanvasSpec(w,h))); elapsed=time.perf_counter()-start
                path=Path(tmp)/f'{design}-{w}x{h}.png'; im.save(path,compress_level=1)
                with Image.open(path) as check:
                    check.load(); assert check.size==(w,h) and check.mode=='RGBA' and check.getchannel('A').getextrema()==(255,255)
                    pixhash=hashlib.sha256(check.tobytes()).hexdigest(); assert pixhash==hashlib.sha256(im.tobytes()).hexdigest()
                    if (w,h)==sizes[-1]: check.resize((360,240),Image.Resampling.LANCZOS).save(args.out/f'{design}-thumb.png')
                path.unlink(); del im
                item=dict(design=design,width=w,height=h,render_seconds=round(elapsed,3),pixel_sha256=pixhash,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None); results.append(item); print(json.dumps(item),flush=True)
    (args.out/('reference-'+args.designs[0]+'.json')).write_text(json.dumps(dict(platform=platform.platform(),quick=args.quick,results=results),indent=2))
    if all((args.out/f'{d}-thumb.png').exists() for d in DESIGN_IDS):
        sheet=Image.new('RGB',(2*380,4*275),'#edf0f4'); draw=ImageDraw.Draw(sheet)
        for i,name in enumerate(DESIGN_IDS):
            x=(i%2)*380+10; y=(i//2)*275+8
            with Image.open(args.out/f'{name}-thumb.png') as im: sheet.paste(im,(x,y))
            draw.text((x,y+244),name,fill='#243143')
        sheet.save(args.out/'reference-contact-sheet.png')

if __name__=='__main__': main()
