import os, tempfile
from pathlib import Path
TEST_DIR=tempfile.TemporaryDirectory(prefix='baseer-tests-')
os.environ['DATABASE_URL']='sqlite:///'+str(Path(TEST_DIR.name)/'test.db')
os.environ['APP_ENV']='development'
os.environ['VISION_PROVIDER']='none'
os.environ['SECRET_KEY']='test-only-not-a-production-secret-123456789'
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.db import Base,engine
@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as c:
        token=c.get('/api/session').json()['csrf']
        c.headers['X-CSRF-Token']=token
        yield c
@pytest.fixture()
def png():
    import io
    from PIL import Image
    out=io.BytesIO();Image.new('RGB',(128,128),'white').save(out,format='PNG');return out.getvalue()
