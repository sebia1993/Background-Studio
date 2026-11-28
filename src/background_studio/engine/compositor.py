"""Straight-alpha sRGB compositing, with bounded float32 working buffers."""
import numpy as np
from PIL import Image


def composite(base: Image.Image, source: Image.Image, opacity: int, blend: str) -> Image.Image:
    if base.mode!='RGBA' or source.mode!='RGBA' or base.size!=source.size:
        raise ValueError('Compositing requires equally sized RGBA images')
    if type(opacity) is not int or not 0<=opacity<=100 or blend not in ('normal','screen','overlay','multiply'):
        raise ValueError('Invalid opacity or blend')
    if opacity==0: return base.copy()
    if blend=='normal' and opacity==100: return Image.alpha_composite(base,source)
    w,h=base.size; out=Image.new('RGBA',base.size)
    for y in range(0,h,128):
        box=(0,y,w,min(y+128,h))
        b=np.asarray(base.crop(box),dtype=np.float32)/255
        s=np.asarray(source.crop(box),dtype=np.float32)/255
        cb,cs=b[:,:,:3],s[:,:,:3]
        ab,as_=b[:,:,3:4],s[:,:,3:4]*(opacity/100)
        if blend=='normal': mixed=cs
        elif blend=='screen': mixed=1-(1-cb)*(1-cs)
        elif blend=='multiply': mixed=cb*cs
        else: mixed=np.where(cb<=.5,2*cb*cs,1-2*(1-cb)*(1-cs))
        alpha=as_+ab*(1-as_)
        premul=as_*(1-ab)*cs+as_*ab*mixed+(1-as_)*ab*cb
        rgb=np.divide(premul,alpha,out=np.zeros_like(premul),where=alpha>0)
        pixels=np.rint(np.clip(np.concatenate((rgb,alpha),axis=2),0,1)*255).astype(np.uint8)
        out.paste(Image.fromarray(pixels),(0,y))
    return out
