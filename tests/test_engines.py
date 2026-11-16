import asyncio,io,os
from pathlib import Path
import pytest
from PIL import Image,ImageDraw,ImageFont
from backend.vision import ocr,detect,decode_image,understand,ToolUnavailable
from backend.agent import agent

def test_real_english_ocr():
    font_path=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    if not font_path.exists():pytest.skip('Linux fixture font absent; manually test on this OS')
    im=Image.new('RGB',(1200,330),'white');d=ImageDraw.Draw(im)
    d.text((45,90),'BASEER VISION 2026',font=ImageFont.truetype(str(font_path),65),fill='black')
    assert 'BASEER' in ocr(im)['text']

def test_real_arabic_ocr():
    p=Path('/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf')
    if not p.exists():pytest.skip('Arabic fixture font unavailable')
    im=Image.new('RGB',(1300,360),'white');d=ImageDraw.Draw(im)
    d.text((1180,90),'مرحبا بكم في عالم الذكاء',font=ImageFont.truetype(str(p),82),fill='black',direction='rtl',anchor='ra')
    text=ocr(im)['text']
    assert 'مرحبا' in text or 'الذكاء' in text

def test_real_detector_blank():
    r=detect(Image.new('RGB',(640,480),'white'))
    assert r['objects']==[];assert 'YOLOX' in r['engine']

def test_real_detector_photo():
    path=os.getenv('BASEER_TEST_PHOTO','')
    if not path or not Path(path).exists():pytest.skip('Optional consented cat fixture not supplied; not bundled')
    r=detect(Image.open(path).convert('RGB'))
    assert any(o['label']=='cat' for o in r['objects'])

def test_decode_strips_metadata():
    im=Image.new('RGB',(3000,200),'white');buf=io.BytesIO();im.save(buf,format='JPEG',comment=b'private')
    image,jpg=decode_image(buf.getvalue());assert image.width<=2200
    assert b'private' not in jpg

def test_real_no_provider_error():
    with pytest.raises(ToolUnavailable):asyncio.run(understand(b'jpeg','سؤال',[],{}))

def test_agent_routes_to_real_tools():
    assert agent.plan('read','anything')==['ocr']
    assert 'vision' in agent.plan('auto','ما هذا')
    assert agent.plan('detect','anything')==['detect']
