"""PNG/JPEG/WebP output with sRGB metadata and atomic no-clobber writes."""
from pathlib import Path
from PIL import Image,ImageCms
from ..project.atomic import atomic_write


def write_image(image:Image.Image,path:Path,*,ppi:int=300,quality:int=95,lossless:bool=True,cancel=None)->Path:
    path=Path(path); ext=path.suffix.lower()
    if ext not in ('.png','.jpg','.jpeg','.webp'): raise ValueError('Unsupported output format')
    if type(ppi) is not int or not 72<=ppi<=600: raise ValueError('Invalid PPI')
    if type(quality) is not int or not 1<=quality<=100 or type(lossless) is not bool: raise ValueError('Invalid quality')
    if image.mode not in ('RGB','RGBA'): raise ValueError('Expected RGB or RGBA')
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    def encode(temp):
        if ext=='.png': image.convert('RGBA').save(temp,format='PNG',icc_profile=profile,dpi=(ppi,ppi))
        elif ext=='.webp': image.save(temp,format='WEBP',lossless=lossless,quality=quality,icc_profile=profile,exact=True)
        else:
            rgba=image.convert('RGBA'); base=Image.new('RGBA',rgba.size,(255,255,255,255))
            Image.alpha_composite(base,rgba).convert('RGB').save(temp,format='JPEG',quality=quality,icc_profile=profile,dpi=(ppi,ppi),subsampling=0)
    return atomic_write(path,encode,cancel)
