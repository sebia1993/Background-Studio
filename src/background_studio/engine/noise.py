"""Deterministic monochrome grain. Photoshop Add Noise is approximated."""
import hashlib
import numpy as np
from PIL import Image


def layer_seed(seed:int,design_id:str,layer_id:str)->int:
    return int.from_bytes(hashlib.sha256(f'{seed}:{design_id}:{layer_id}'.encode()).digest()[:8],'big')


def grain(size,amount,seed):
    w,h=size; out=Image.new('L',size); rng=np.random.default_rng(seed)
    # Provisional conversion, requires reference image calibration.
    sigma=amount*2.55
    for y in range(0,h,128):
        values=rng.normal(128,sigma,size=(min(128,h-y),w))
        out.paste(Image.fromarray(np.rint(np.clip(values,0,255)).astype('uint8')),(0,y))
    return out.convert('RGBA')
