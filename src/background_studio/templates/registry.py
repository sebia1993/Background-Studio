"""Original JSX constants. Coordinates use the 1500 x 1000 reference space.
Formula-driven layers retain the original loop constants in editable parameters.
"""
from ..model import CanvasSpec, LayerState, ProjectState

DESIGN_IDS = ('navy_cyan','white_diagonal','glowing_lines','blue_halftone','pastel_mesh','black_gold','digital_grid','beige_paper')


def layer(id,name,kind,opacity=100,blend='normal',**params):
    return LayerState(id,name,kind,True,opacity,blend,params)

def grad(name,a,b,c,angle):
    return layer('base',name,'gradient',colors=(a,b,c),angle=angle)

def mist(id,name,center,radius,color,opacity,blur):
    return layer(id,name,'mist',opacity,center=center,radius=radius,color=color,blur=blur)

def grain(amount,opacity):
    return layer('grain','Fine grain / optional','grain',opacity,'overlay',amount=amount)

def polygon(id,name,points,color,opacity=100,blur=0):
    return layer(id,name,'polygon',opacity,points=points,color=color,blur=blur)

def lines(id,name,segments,opacity=100,blend='normal'):
    return layer(id,name,'lines',opacity,blend,segments=segments,width_scale=1.,angle_offset=0.)

# Segment format: x, y, X, Y, width, RGB, fill opacity.
_RECIPES = {
 'navy_cyan': (
    grad('01 - Deep ocean gradient',(8,18,49),(16,46,89),(16,105,132),0),
    mist('indigo','02 - Indigo atmosphere',(330,200),(420,250),(48,60,145),48,115),
    mist('turquoise','03 - Soft turquoise light',(1090,670),(435,260),(25,174,183),45,125),
    mist('shade','04 - Midnight shading',(730,900),(650,170),(6,18,48),48,120),grain(3,22)),
 'white_diagonal': (
    grad('01 - Pearl gradient',(250,251,252),(237,242,247),(215,225,234),90),
    polygon('upper_shadow','02 - Upper plane shadow',((-160,0),(650,0),(230,490),(-160,820)),(110,130,149),24,26),
    polygon('upper_plane','03 - Upper pearl plane',((-160,0),(620,0),(200,465),(-160,770)),(251,252,253)),
    polygon('lower_shadow','04 - Lower plane shadow',((880,1000),(1500,280),(1500,1000)),(100,123,145),20,30),
    polygon('lower_plane','05 - Lower cool plane',((925,1000),(1500,330),(1500,1000)),(225,234,241)),
    lines('highlights','06 - Fold edge highlight',((925,1000,1500,330,1.8,(255,255,255),100),(620,0,200,465,1.6,(255,255,255),100)),70),grain(2,17)),
 'glowing_lines': (
    grad('01 - Midnight gradient',(9,15,38),(15,36,68),(8,22,46),90),
    mist('atmosphere','02 - Blue atmosphere',(800,480),(590,240),(24,83,144),45,120),
    layer('diagonals','03 - Soft diagonal lines','diagonals',78,'screen',counts=(8,7),starts=(-310,820),spacing=(35,38),run=950,widths=(2.,1.,1.8,1.),colors=((36,108,172),(39,131,178)),alphas=(38,4,55,-3),angle_offset=0.),
    layer('glow','04 - Diffused light','glow',58,'screen',source_id='diagonals',blur=9),
    lines('highlights','05 - Fine highlights',((-105,1000,845,0,1.,(87,181,225),68),(970,1000,1920,0,1.1,(90,205,228),65)),80,'screen'),grain(3,18)),
 'blue_halftone': (
    grad('01 - Blue gradient',(12,29,62),(25,70,126),(32,106,151),90),
    mist('center','02 - Gentle center light',(750,500),(500,260),(49,133,179),35,100),
    layer('upper_dots','03 - Upper left halftone','halftone',78,'screen',corner='upper_left',color=(90,174,221),rows=13,cols=19,spacing=42,stagger=21,inset=20,falloff=(810,560),radius_base=1.,radius_gain=10.,cutoff=.045,alpha_base=14,alpha_gain=64),
    layer('lower_dots','04 - Lower right halftone','halftone',78,'screen',corner='lower_right',color=(97,193,226),rows=13,cols=19,spacing=42,stagger=21,inset=20,falloff=(810,560),radius_base=1.,radius_gain=10.,cutoff=.045,alpha_base=14,alpha_gain=64),grain(3,19)),
 'pastel_mesh': (
    grad('01 - Lavender base',(206,204,245),(235,218,245),(247,215,226),0),
    mist('periwinkle','02 - Periwinkle',(240,175),(480,300),(155,181,245),65,125),
    mist('peach','03 - Peach light',(1250,165),(450,260),(255,203,178),65,140),
    mist('aqua','04 - Aqua haze',(390,825),(450,260),(174,230,230),58,125),
    mist('rose','05 - Rose haze',(1110,780),(460,310),(236,167,214),50,135),
    mist('cream','06 - Soft cream center',(750,470),(350,240),(255,249,241),65,150),grain(2.8,20)),
 'black_gold': (
    grad('01 - Charcoal gradient',(13,15,19),(30,32,38),(10,12,16),90),
    mist('warm','02 - Warm charcoal light',(800,490),(580,260),(77,61,40),20,130),
    layer('frame','03 - Warm metallic frame','frame',count=3,spacing=16,width=1.7,inset=64,vertical_end=350,horizontal_end=455,colors=((160,114,59),(176,130,73),(192,146,87))),
    lines('highlights','04 - Delicate gold highlight',((64,64,270,64,.9,(239,213,154),100),(1230,936,1436,936,.9,(239,213,154),100)),80),grain(3,20)),
 'digital_grid': (
    grad('01 - Deep blue gradient',(8,21,42),(17,47,79),(9,27,50),90),
    mist('center','02 - Central blue light',(750,480),(510,250),(22,106,149),44,125),
    layer('grid','03 - Soft grid','grid',65,'screen',rows=15,cols=23,origin=(12,5),spacing=66,width=.9,center=(750,500),falloff=(930,740),color=(54,130,174),alpha_base=9,alpha_gain=28),
    layer('junctions','04 - Quiet grid junctions','junctions',70,'screen',rows=15,cols=23,origin=(12,5),spacing=66,radius=1.8,center=(750,500),falloff=(900,650),color=(86,166,196),alpha_base=15,alpha_gain=40,cutoff=.12),grain(3,18)),
 'beige_paper': (
    grad('01 - Warm ivory paper',(249,244,232),(239,230,212),(219,202,177),90),
    mist('daylight','02 - Soft natural daylight',(590,300),(600,330),(255,252,241),63,140),
    mist('edge','03 - Warm edge shading',(1310,820),(400,290),(181,152,114),25,125),grain(7,32),
    layer('fibers','05 - Fine paper fibers','fibers',18,count=180,inset=12,length_base=1.8,length_gain=3.,vertical_jitter=2.,width=.65,colors=((255,249,230),(159,140,117)),alpha_base=35,alpha_gain=28)),
}

def original(design_id: str) -> ProjectState:
    if not isinstance(design_id,str) or design_id not in _RECIPES:
        raise ValueError('Unknown design ID')
    return ProjectState(design_id,CanvasSpec(),8719,_RECIPES[design_id])


def randomize(state:ProjectState,mode:str,seed:int)->ProjectState:
    """Produce repeatable, bounded variations without changing the canvas or layer identity."""
    from dataclasses import replace
    import random
    from ..validation import validate
    validate(state)
    if mode not in ('color','effects','all') or type(seed) is not int or not 0<=seed<=4294967295:
        raise ValueError('Invalid randomization mode or seed')
    rng=random.Random(seed)
    def color(c):
        return tuple(max(0,min(255,n+d)) for n,d in zip(c,(rng.randint(-35,35) for _ in range(3))))
    def factor(v,lo=.01,hi=3000): return max(lo,min(hi,v*rng.uniform(.8,1.2)))
    layers=[]
    for l in state.layers:
        p=dict(l.params); opacity=l.opacity
        if mode in ('color','all'):
            if 'color' in p: p['color']=color(p['color'])
            if 'colors' in p: p['colors']=tuple(color(c) for c in p['colors'])
            if 'segments' in p: p['segments']=tuple((*s[:5],color(s[5]),s[6]) for s in p['segments'])
        if mode in ('effects','all'):
            if l.kind!='gradient': opacity=max(0,min(100,round(opacity*rng.uniform(.75,1.25))))
            if 'blur' in p: p['blur']=factor(p['blur'],0,300) if p['blur'] else 0
            if 'amount' in p: p['amount']=factor(p['amount'],0,100)
            for k in ('width','width_scale','radius_base','radius_gain','length_base','length_gain'):
                if k in p: p[k]=factor(p[k])
            if 'radius' in p: p['radius']=tuple(factor(v) for v in p['radius']) if isinstance(p['radius'],tuple) else factor(p['radius'])
            if 'angle_offset' in p: p['angle_offset']=max(-360,min(360,p['angle_offset']+rng.uniform(-8,8)))
        layers.append(replace(l,params=p,opacity=opacity))
    result=replace(state,seed=seed,layers=tuple(layers)); validate(result); return result
