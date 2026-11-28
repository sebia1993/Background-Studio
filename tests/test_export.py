import pytest
from PIL import Image,ImageCms
from io import BytesIO
from background_studio.export.image_writer import write_image
from background_studio.engine.renderer import RenderCancelled

@pytest.mark.parametrize('ext,mode',[('png','RGBA'),('jpg','RGB'),('webp','RGBA')])
def test_output_formats(tmp_path,ext,mode):
    p=tmp_path/f'한글 이미지.{ext}'; im=Image.new('RGBA',(16,16),(240,10,20,128))
    assert write_image(im,p)==p
    with Image.open(p) as actual:
        actual.load(); assert actual.mode==mode and actual.size==im.size
        profile=ImageCms.ImageCmsProfile(BytesIO(actual.info['icc_profile']))
        assert 'sRGB' in ImageCms.getProfileName(profile)
        if ext=='jpg':
            assert all(abs(a-b)<=3 for a,b in zip(actual.getpixel((0,0)),(247,132,137)))
        else: assert actual.getpixel((0,0))==(240,10,20,128)
        if ext in ('png','jpg'): assert abs(actual.info['dpi'][0]-300)<1

def test_no_overwrite(tmp_path):
    path=tmp_path/'existing.png'; path.write_bytes(b'original')
    with pytest.raises(FileExistsError): write_image(Image.new('RGBA',(2,2)),path)
    assert path.read_bytes()==b'original' and list(tmp_path.iterdir())==[path]

def test_cancel_before_commit(tmp_path):
    calls=[]
    def cancel():
        calls.append(1); return len(calls)>1
    path=tmp_path/'new.png'
    with pytest.raises(RenderCancelled): write_image(Image.new('RGBA',(20,20)),path,cancel=cancel)
    assert not list(tmp_path.iterdir())

def test_unsupported_format(tmp_path):
    with pytest.raises(ValueError): write_image(Image.new('RGBA',(2,2)),tmp_path/'x.exe')
    assert not list(tmp_path.iterdir())

def test_invalid_quality(tmp_path):
    with pytest.raises(ValueError): write_image(Image.new('RGBA',(2,2)),tmp_path/'x.jpg',quality=0)
    assert not list(tmp_path.iterdir())

def test_missing_directory(tmp_path):
    with pytest.raises(FileNotFoundError): write_image(Image.new('RGBA',(2,2)),tmp_path/'missing'/'x.png')
