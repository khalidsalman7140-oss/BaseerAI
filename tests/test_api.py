import io,json,uuid
import pytest
from PIL import Image
from backend.db import Session,Record
from backend.security import digest

def upload(c,png,**data):return c.post('/api/analyze',files={'image':('image.png',png,'image/png')},data={'mode':'read',**data})
def test_health_and_session(client):
    assert client.get('/api/health').json()['status']=='ok'
    r=client.get('/api/session');assert len(r.json()['csrf'])==64
    assert 'httponly' in r.headers['set-cookie'].lower()
def test_no_auth():
    from fastapi.testclient import TestClient
    from backend.main import app
    with TestClient(app) as c:assert c.get('/api/history').status_code==401

def test_csrf(client):
    del client.headers['x-csrf-token']
    assert client.delete('/api/history').status_code==403

def test_origin(client):assert client.delete('/api/history',headers={'Origin':'https://evil.example'}).status_code==403

def test_settings_and_validation(client):
    settings=client.get('/api/settings').json();assert settings['save_history'] is False
    settings['rate']=1.4;assert client.put('/api/settings',json=settings).json()['rate']==1.4
    settings['rate']=99;assert client.put('/api/settings',json=settings).status_code==422

def test_invalid_image(client):assert upload(client,b'not an image').status_code==422

def test_image_content_not_extension(client,png):
    r=client.post('/api/analyze',files={'image':('payload.exe',png,'application/octet-stream')},data={'mode':'read'})
    assert r.status_code==200
    assert r.json()['tools']['ocr']['engine'].startswith('Tesseract')

def test_too_big(client):assert upload(client,b'x'*(8*1024*1024+70000)).status_code==413

def test_no_mime_svg(client):assert upload(client,b'<svg xmlns="http://www.w3.org/2000/svg"></svg>').status_code==422

def test_invalid_mode(client,png):assert upload(client,png,mode='shell').status_code==422

def test_invalid_conversation(client,png):assert upload(client,png,conversation='bad').status_code==422

def test_empty_question(client,png):assert upload(client,png,question=' ').status_code==422

def test_oversized_dimensions(client):
    im=Image.new('RGB',(6000,4200),'white');buf=io.BytesIO();im.save(buf,format='PNG')
    assert upload(client,buf.getvalue()).status_code==422

def test_real_ocr_blank(client,png):
    r=upload(client,png);assert r.status_code==200
    j=r.json();assert j['status']=='ok';assert j['generated'] is False
    assert j['saved'] is False;assert client.get('/api/history').json()==[]

def test_unconfigured_vision_honest(client,png):
    j=upload(client,png,mode='describe').json()
    assert j['generated'] is False
    assert any(w['tool']=='vision' for w in j['warnings'])

def test_rate_limit(client):
    # Reject invalid images after incrementing rate counter; avoid model execution.
    for _ in range(12):assert upload(client,b'bad').status_code==422
    assert upload(client,b'bad').status_code==429

def test_history_ownership_and_delete(client):
    sid=digest(client.cookies.get('baseer_session'))
    with Session() as db:
        db.add(Record(id=str(uuid.uuid4()),visitor=sid,conversation=str(uuid.uuid4()),question='سؤال',answer='جواب',mode='read'));db.commit()
    assert len(client.get('/api/history').json())==1
    token=client.cookies.get('baseer_session');client.cookies.clear();client.get('/api/session')
    assert client.get('/api/history').json()==[]
    client.cookies.clear();client.cookies.set('baseer_session',token)
    client.headers['x-csrf-token']=client.get('/api/session').json()['csrf']
    assert client.delete('/api/history').status_code==200
    assert client.get('/api/history').json()==[]

def test_forget_removes_session(client):
    assert client.delete('/api/account').status_code==200
    assert client.get('/api/history').status_code==401

def test_static_security(client):
    r=client.get('/');assert r.status_code==200;assert 'frame-ancestors' in r.headers['Content-Security-Policy']
    assert client.get('/.env').status_code==404
    assert client.get('/api/unknown').status_code==404
    assert client.get('/privacy.html').status_code==200
    assert client.get('/legal.css').status_code==200
    assert client.get('/icon-192.png').status_code==200

def test_api_cache_disabled(client):assert client.get('/api/history').headers['Cache-Control']=='no-store'

def test_dev_agent_path_protection():
    from tools.developer_agent import safe_path
    for name in ['../outside','.env','.local_secret','backend/../../secret','models/yolox_nano.onnx']:
        with pytest.raises(ValueError):safe_path(name)
    assert safe_path('backend/main.py').name=='main.py'
