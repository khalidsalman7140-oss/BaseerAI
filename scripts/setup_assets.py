"""Install reproducible inference weights with integrity checks. No training."""
import hashlib, os, urllib.request, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ASSETS=[('tessdata/eng.traineddata','https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata','7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2'),('models/yolox_nano.onnx','https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx','c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d'),
('tessdata/ara.traineddata','https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/ara.traineddata','e3206d3dc87fd50c24a0fb9f01838615911d25168f4e64415244b67d2bb3e729')]
def install():
    for name,url,expected in ASSETS:
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==expected:
            print('Verified',name);continue
        print('Downloading',name)
        tmp=p.with_suffix(p.suffix+'.part')
        try:
            with urllib.request.urlopen(url,timeout=120) as r,open(tmp,'wb') as out: shutil.copyfileobj(r,out)
            if hashlib.sha256(tmp.read_bytes()).hexdigest()!=expected:raise RuntimeError('Integrity verification failed: '+name)
            tmp.replace(p)
        finally:
            tmp.unlink(missing_ok=True)
    print('Assets ready. Install the Tesseract executable separately if unavailable.')
if __name__=='__main__':install()
