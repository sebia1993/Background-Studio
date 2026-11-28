"""Reusable gradient, vector-like masks, and blurred light primitives."""
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from .coordinates import Coordinates


def gradient(size,colors,angle=0):
    w,h=size; theta=math.radians(angle%360)
    dx,dy=math.cos(theta),math.sin(theta)
    dx=0 if abs(dx)<1e-9 else dx; dy=0 if abs(dy)<1e-9 else dy
    low=min(0,dx)+min(0,dy); span=abs(dx)+abs(dy)
    c=np.asarray(colors,dtype=np.float32)
    def pixels(t):
        p=np.where((t<=.5)[...,None],c[0]+(c[1]-c[0])*t[...,None]*2,c[1]+(c[2]-c[1])*(t[...,None]-.5)*2)
        return np.rint(np.clip(p,0,255)).astype('uint8')
    if dy==0:
        x=np.linspace(0,1,w,dtype=np.float32); rgb=pixels((dx*x-low)/span)[None,:,:]
        return Image.fromarray(rgb).resize(size).convert('RGBA')
    if dx==0:
        y=np.linspace(0,1,h,dtype=np.float32); rgb=pixels((dy*y-low)/span)[:,None,:]
        return Image.fromarray(rgb).resize(size).convert('RGBA')
    out=Image.new('RGBA',size); x=np.linspace(0,1,w,dtype=np.float32)[None,:]*dx
    ys=np.linspace(0,1,h,dtype=np.float32)*dy
    for i in range(0,h,128):
        t=np.clip((x+ys[i:i+128,None]-low)/span,0,1)
        out.paste(Image.fromarray(pixels(t)).convert('RGBA'),(0,i))
    return out


def colored_mask(mask,color,blur=0):
    if blur>0: mask=mask.filter(ImageFilter.GaussianBlur(blur))
    img=Image.new('RGBA',mask.size,(*color,0)); img.putalpha(mask); return img


def mist(size,center,radius,color,blur):
    coords=Coordinates(*size); x,y=coords.point(*center); rx,ry=coords.radius(*radius)
    mask=Image.new('L',size); ImageDraw.Draw(mask).ellipse((x-rx,y-ry,x+rx,y+ry),fill=255)
    return colored_mask(mask,color,blur*coords.scale)


def polygon(size,points,color,blur=0):
    coords=Coordinates(*size); mask=Image.new('L',size)
    ImageDraw.Draw(mask).polygon([coords.point(*p) for p in points],fill=255)
    return colored_mask(mask,color,blur*coords.scale)


def draw_line(draw,coords,segment,angle_offset=0,width_scale=1):
    x,y,X,Y,width,color,alpha=segment
    if angle_offset:
        theta=math.radians(angle_offset); dx,dy=X-x,Y-y
        X=x+dx*math.cos(theta)-dy*math.sin(theta); Y=y+dx*math.sin(theta)+dy*math.cos(theta)
    a,b=coords.point(x,y); A,B=coords.point(X,Y)
    width=width*width_scale*coords.scale
    # Approximate subpixel coverage when a stroke is smaller than one pixel.
    opacity=round(255*max(0,min(100,alpha))/100*min(1,width))
    if opacity==0: return
    length=math.hypot(A-a,B-b)
    if length==0: return
    hw=max(1,width)/2; nx=-(B-b)*hw/length; ny=(A-a)*hw/length
    draw.polygon(((a+nx,b+ny),(A+nx,B+ny),(A-nx,B-ny),(a-nx,b-ny)),fill=(*color,opacity))


def lines(size,segments,width_scale=1,angle_offset=0):
    out=Image.new('RGBA',size); draw=ImageDraw.Draw(out); coords=Coordinates(*size)
    for s in segments: draw_line(draw,coords,s,angle_offset,width_scale)
    return out
