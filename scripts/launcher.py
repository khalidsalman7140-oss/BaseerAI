"""Cross-platform interactive launcher. Run only from a trusted local checkout."""
import hashlib, os, sys, subprocess, shutil, time, webbrowser, urllib.request, socket
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def call(args,**kw):
    print('>', ' '.join(map(str,args)),flush=True)
    subprocess.run(list(map(str,args)),cwd=ROOT,check=True,**kw)
def main():
    if not ((3,12)<=sys.version_info[:2]<(3,14)):raise RuntimeError('Install Python 3.12 or 3.13 (64-bit); 3.12 is tested.')
    os.chdir(ROOT)
    npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
    if not shutil.which('node') or not npm:raise RuntimeError('Install Node.js 22 LTS, then run START_BASEER.bat again.')
    version=subprocess.check_output(['node','--version'],text=True)
    if int(version.strip().lstrip('v').split('.')[0])<22:raise RuntimeError('Node.js 22 or later is required.')
    tess=shutil.which('tesseract')
    if not tess and os.name=='nt':
        candidate=Path(os.getenv('ProgramFiles','C:/Program Files'))/'Tesseract-OCR/tesseract.exe'
        if candidate.exists():tess=str(candidate)
    if not tess:
        print('Tesseract not found. Arabic/English OCR needs a system executable.')
        if os.name=='nt' and shutil.which('winget'):
            answer=input('Install Tesseract with winget now? [y/N]: ').strip().lower()
            if answer=='y':
                call(['winget','install','--id','UB-Mannheim.TesseractOCR','--exact'])
                candidate=Path(os.getenv('ProgramFiles','C:/Program Files'))/'Tesseract-OCR/tesseract.exe'
                if candidate.exists():tess=str(candidate)
        if not tess:raise RuntimeError('Install Tesseract OCR first. See INSTALL_AR.md. No administrator elevation is attempted automatically.')
    venv=ROOT/'.venv';python=venv/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not python.exists():call([sys.executable,'-m','venv',venv])
    req=ROOT/'requirements.lock.txt'
    if not req.exists():req=ROOT/'requirements.txt'
    marker=venv/'.baseer-dependencies';digest=hashlib.sha256(req.read_bytes()).hexdigest()
    if not marker.exists() or marker.read_text()!=digest:
        call([python,'-m','pip','install','--disable-pip-version-check','-r',req]);marker.write_text(digest)
    if not (ROOT/'.env').exists():shutil.copy(ROOT/'.env.example',ROOT/'.env')
    env=os.environ.copy();env['TESSERACT_CMD']=tess;env['TESSDATA_PREFIX']=str(ROOT/'tessdata')
    call([python,ROOT/'scripts/setup_assets.py'],env=env)
    if not (ROOT/'frontend/dist/index.html').exists():
        call([npm,'ci','--prefix','frontend','--no-audit','--no-fund'])
        call([npm,'run','build','--prefix','frontend'])
    host='127.0.0.1';port=8000
    with socket.socket() as probe:
        if probe.connect_ex((host,port))==0:raise RuntimeError('Port 8000 is in use. Stop the other application first.')
    print('Starting Baseer AI. Local computer only. Stop safely with Ctrl+C in this window.')
    proc=subprocess.Popen([str(python),'-m','uvicorn','backend.main:app','--host',host,'--port',str(port)],cwd=ROOT,env=env)
    try:
        for _ in range(80):
            if proc.poll() is not None:raise RuntimeError('Server exited; inspect the error above.')
            try:
                with urllib.request.urlopen(f'http://{host}:{port}/api/health',timeout=1) as r:
                    if r.status==200:break
            except Exception:time.sleep(.4)
        else:raise RuntimeError('Startup timeout.')
        webbrowser.open(f'http://{host}:{port}')
        proc.wait()
    except KeyboardInterrupt:
        print('Stopping Baseer AI...')
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=8)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('ERROR:',str(exc),file=sys.stderr)
        if sys.stdin.isatty():input('Press Enter to close...')
        sys.exit(1)
