import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
ROOT = Path(__file__).resolve().parents[1]
PRODUCTION = os.getenv('APP_ENV', 'development') == 'production'
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./baseer.db')
if DATABASE_URL.startswith(('postgres://', 'postgresql://')):
    DATABASE_URL = 'postgresql+psycopg://' + DATABASE_URL.split('://', 1)[1]
if PRODUCTION and not DATABASE_URL.startswith('postgresql+psycopg://'):
    raise RuntimeError('Production requires PostgreSQL; ephemeral SQLite is forbidden')
SECRET = os.getenv('SECRET_KEY', '')
if PRODUCTION and len(SECRET) < 32:
    raise RuntimeError('Production requires SECRET_KEY with at least 32 characters')
if not SECRET:
    # Development only: stable secret per installation, excluded from archives/git.
    secret_file = ROOT / '.local_secret'
    if not secret_file.exists():
        import secrets
        secret_file.write_text(secrets.token_hex(32))
        secret_file.chmod(0o600)
    SECRET = secret_file.read_text().strip()
PROVIDER = os.getenv('VISION_PROVIDER', 'none').lower()
if PROVIDER not in ('none', 'openai', 'ollama'):
    raise RuntimeError('VISION_PROVIDER must be none/openai/ollama')
MAX_UPLOAD = 8 * 1024 * 1024
MAX_PIXELS = 24_000_000
MODEL_PATH = Path(os.getenv('DETECTOR_MODEL', str(ROOT / 'models/yolox_nano.onnx')))
EXTERNAL_URL = (os.getenv('PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL', '')).rstrip('/')
if (ROOT/'tessdata/ara.traineddata').exists():
    os.environ.setdefault('TESSDATA_PREFIX', str(ROOT/'tessdata'))
