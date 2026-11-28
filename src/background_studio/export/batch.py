"""Sequential batch renderer with deterministic variation seeds and durable manifest."""
from dataclasses import dataclass,replace
from pathlib import Path
from collections.abc import Callable
import hashlib,json,os,tempfile,time,uuid
from ..model import CanvasSpec
from ..templates.registry import DESIGN_IDS,original,randomize
from ..validation import validate
from ..engine.renderer import render,RenderCancelled
from ..project.storage import project_dict,SCHEMA_VERSION,ENGINE_VERSION
from .image_writer import write_image

@dataclass(frozen=True,slots=True)
class BatchRequest:
    design_ids:tuple[str,...]
    variations:int
    canvases:tuple[CanvasSpec,...]
    format:str
    directory:Path
    seed:int
    mode:str
    confirmed:bool=False
    collision:str='number'
    quality:int=95
    lossless:bool=True

@dataclass(frozen=True,slots=True)
class BatchProgress:
    total:int
    completed:int
    success:int
    failed:int
    cancelled:int
    elapsed_seconds:float
    eta_seconds:float|None
    current:str|None=None

@dataclass(frozen=True,slots=True)
class BatchResult:
    manifest:Path
    success:int
    failed:int
    cancelled:int


def validate_request(request:BatchRequest)->int:
    r=request
    if not 1<=len(r.design_ids)<=8 or len(set(r.design_ids))!=len(r.design_ids) or any(d not in DESIGN_IDS for d in r.design_ids): raise ValueError('Invalid design selection')
    if type(r.variations) is not int or not 1<=r.variations<=100: raise ValueError('Variations must be 1–100')
    if not 1<=len(r.canvases)<=5 or len(set(r.canvases))!=len(r.canvases): raise ValueError('Choose 1–5 distinct resolutions')
    for canvas in r.canvases: validate(replace(original(r.design_ids[0]),canvas=canvas))
    if r.format not in ('png','jpg','webp') or r.mode not in ('color','effects','all'): raise ValueError('Invalid format or random mode')
    if type(r.seed) is not int or not 0<=r.seed<=4294967295: raise ValueError('Invalid seed')
    if r.collision not in ('number','skip') or type(r.quality) is not int or not 1<=r.quality<=100 or type(r.lossless) is not bool: raise ValueError('Invalid output policy')
    if not Path(r.directory).is_dir(): raise ValueError('Output directory does not exist')
    return len(r.design_ids)*r.variations*len(r.canvases)


def _variation_seed(seed,design,index):
    return int.from_bytes(hashlib.sha256(f'{seed}:{design}:{index}'.encode()).digest()[:4],'big')


def _checkpoint(path,data):
    fd,temp=tempfile.mkstemp(prefix='.manifest-',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,ensure_ascii=False,allow_nan=False,separators=(',',':')); f.flush(); os.fsync(f.fileno())
        os.replace(temp,path)
    finally: Path(temp).unlink(missing_ok=True)


def run_batch(request:BatchRequest,*,cancel:Callable[[],bool]|None=None,progress:Callable[[BatchProgress],None]|None=None)->BatchResult:
    total=validate_request(request); r=request
    if total>100 and not r.confirmed: raise ValueError('Explicit confirmation required for more than 100 images')
    directory=Path(r.directory); job=uuid.uuid4().hex
    manifest=directory/f'bgstudio-batch-{job}.json'
    projects={}; items=[]; states={}
    for design in r.design_ids:
        for i in range(1,r.variations+1):
            seed=_variation_seed(r.seed,design,i); project_id=f'{design}-{i:04d}'
            state=randomize(original(design),r.mode,seed); states[project_id]=state
            projects[project_id]=project_dict(state)
            for canvas in r.canvases:
                items.append(dict(project_id=project_id,design_id=design,seed=seed,variation=i,width=canvas.width,height=canvas.height,ppi=canvas.ppi,format=r.format,path=None,status='pending',error=None))
    data=dict(job_id=job,schema_version=SCHEMA_VERSION,engine_version=ENGINE_VERSION,seed=r.seed,mode=r.mode,format=r.format,quality=r.quality,lossless=r.lossless,projects=projects,items=items)
    _checkpoint(manifest,data)
    start=time.monotonic(); success=failed=cancelled=0
    def stopped(): return cancel is not None and cancel()
    def notify(current=None):
        if progress:
            elapsed=time.monotonic()-start; completed=success+failed+cancelled
            eta=elapsed/completed*(total-completed) if completed else None
            progress(BatchProgress(total,completed,success,failed,cancelled,elapsed,eta,current))
    for index,item in enumerate(items):
        if stopped():
            for pending in items[index:]: pending['status']='cancelled'
            cancelled+=total-index; _checkpoint(manifest,data); notify(); break
        basename=f"{item['design_id']}_s{item['seed']:010d}_{item['width']}x{item['height']}"
        state=replace(states[item['project_id']],canvas=CanvasSpec(item['width'],item['height'],item['ppi']))
        try:
            image=render(state,cancel=cancel)
            for serial in range(item['variation'],item['variation']+100000):
                path=directory/f'{basename}_{serial:04d}.{r.format}'
                try:
                    write_image(image,path,ppi=item['ppi'],quality=r.quality,lossless=r.lossless,cancel=cancel)
                    break
                except FileExistsError:
                    if r.collision=='skip': raise FileExistsError('Output exists; skipped')
            else: raise FileExistsError('No available output number')
            item['path']=path.name; item['status']='success'; success+=1
        except RenderCancelled:
            for pending in items[index:]: pending['status']='cancelled'
            cancelled+=total-index; _checkpoint(manifest,data); notify(); break
        except (OSError,ValueError) as exc:
            item['status']='failed'; item['error']=str(exc).replace(str(directory),'[output directory]'); failed+=1
        finally:
            if 'image' in locals(): del image
        _checkpoint(manifest,data); notify(item['path'] or basename)
    return BatchResult(manifest,success,failed,cancelled)
