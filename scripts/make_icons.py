from pathlib import Path
from PIL import Image, ImageDraw
root=Path(__file__).resolve().parents[1]/'frontend/public'
for size in (192,512):
    im=Image.new('RGB',(size,size),'#112b2a');d=ImageDraw.Draw(im);s=size/192
    # Simple original vector geometry rendered at exact PWA icon sizes.
    d.rounded_rectangle((s*30,s*53,s*162,s*139),radius=int(s*43),outline='#52dfc4',width=int(s*9))
    d.ellipse((s*69,s*69,s*123,s*123),outline='#52dfc4',width=int(s*9))
    d.ellipse((s*90,s*90,s*102,s*102),fill='#b0fae8')
    im.save(root/f'icon-{size}.png')
