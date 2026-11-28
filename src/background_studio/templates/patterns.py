"""Procedural pattern layers migrated from the original JSX loops."""
import math
from PIL import Image,ImageDraw,ImageFilter
from ..engine.coordinates import Coordinates
from ..engine.primitives import lines,draw_line


def _rgba(color,opacity):
    return (*color,round(255*max(0,min(100,opacity))/100))


def _dot(draw,x,y,r,color,opacity):
    if r<=0: return
    coverage=min(1,math.pi*r*r)
    draw.ellipse((x-max(.5,r),y-max(.5,r),x+max(.5,r),y+max(.5,r)),fill=_rgba(color,opacity*coverage))


def diagonals(size,p):
    segments=[]
    for group in range(2):
        start,spacing=p['starts'][group],p['spacing'][group]
        for i in range(p['counts'][group]):
            x=start+i*spacing; width=p['widths'][2*group+(0 if i%3==0 else 1)]
            alpha=p['alphas'][2*group]+i*p['alphas'][2*group+1]
            segments.append((x,1000,x+p['run'],0,width,p['colors'][group],alpha))
    return lines(size,segments,angle_offset=p['angle_offset'])


def glow(source,blur):
    # Premultiplied color filtering avoids introducing black halos.
    if blur<=0: return source.copy()
    return source.convert('RGBa').filter(ImageFilter.GaussianBlur(blur)).convert('RGBA')


def halftone(size,p):
    w,h=size; c=Coordinates(w,h); s=c.scale
    out=Image.new('RGBA',size); draw=ImageDraw.Draw(out)
    for j in range(p['rows']):
        for i in range(p['cols']):
            x=p['inset']+i*p['spacing']+(j%2)*p['stagger']; y=p['inset']+j*p['spacing']
            t=max(0,1-math.hypot(x/p['falloff'][0],y/p['falloff'][1])); r=(p['radius_base']+p['radius_gain']*t)*s
            if t<=p['cutoff']: continue
            X,Y=x*s,y*s
            if p['corner']=='lower_right': X,Y=w-X,h-Y
            _dot(draw,X,Y,r,p['color'],p['alpha_base']+p['alpha_gain']*t)
    return out


def frame(size,p):
    segments=[]
    for i in range(p['count']):
        k=i*p['spacing']; a=p['inset']+k; b=p['vertical_end']-k; c=p['horizontal_end']-k
        if b<=a or c<=a: continue
        color=p['colors'][min(i,len(p['colors'])-1)]; w=p['width']
        segments.extend(((a,b,a,a,w,color,100),(a,a,c,a,w,color,100),
                         (1500-a,1000-b,1500-a,1000-a,w,color,100),
                         (1500-a,1000-a,1500-c,1000-a,w,color,100)))
    return lines(size,segments)


def grid(size,p,junctions=False):
    w,h=size; c=Coordinates(w,h); s=c.scale
    out=Image.new('RGBA',size); draw=ImageDraw.Draw(out)
    # In non-native aspect ratios extend the same square spacing around the center.
    # Reference positions remain identical at the original 3:2 aspect ratio.
    nx=min(128,max(1,round(p['cols']*w/(1500*s)))); ny=min(128,max(1,round(p['rows']*h/(1000*s))))
    x0=(w-1500*s)/2+p['origin'][0]*s-(nx-p['cols'])*p['spacing']*s/2
    y0=(h-1000*s)/2+p['origin'][1]*s-(ny-p['rows'])*p['spacing']*s/2
    cx,cy=c.point(*p['center']); step=p['spacing']*s
    for j in range(1 if junctions else 0,ny-(1 if junctions else 0),2 if junctions else 1):
        for i in range(1 if junctions else 0,nx-(1 if junctions else 0),2 if junctions else 1):
            x,y=x0+i*step,y0+j*step
            t=max(0,1-math.hypot((x-cx)/(p['falloff'][0]*s),(y-cy)/(p['falloff'][1]*s)))
            alpha=p['alpha_base']+p['alpha_gain']*t
            if junctions:
                if t>p['cutoff']: _dot(draw,x,y,p['radius']*s,p['color'],alpha)
            else:
                # Convert pixel coordinates back to the shared reference transform.
                a,b=x*1500/w,y*1000/h; X,Y=(x+step)*1500/w,(y+step)*1000/h
                draw_line(draw,c,(a,b,X,b,p['width'],p['color'],alpha))
                draw_line(draw,c,(a,b,a,Y,p['width'],p['color'],alpha))
    return out


def fibers(size,p,seed):
    # Original Park-Miller LCG sequence at seed 8719.
    modulus=2147483647; state=seed%modulus or 1
    def rnd():
        nonlocal state
        state=(state*16807)%modulus; return state/modulus
    segments=[]
    for i in range(p['count']):
        inset=p['inset']; x=inset+rnd()*(1500-2*inset); y=inset+rnd()*(1000-2*inset)
        length=p['length_base']+rnd()*p['length_gain']; jitter=(rnd()-.5)*p['vertical_jitter']
        segments.append((x,y,x+length,y+jitter,p['width'],p['colors'][0 if i%3==0 else 1],p['alpha_base']+rnd()*p['alpha_gain']))
    return lines(size,segments)
