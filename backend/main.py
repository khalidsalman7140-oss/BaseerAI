import asyncio, json, logging, time, uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, Response, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, delete, text
from starlette.concurrency import run_in_threadpool
from .config import ROOT, MAX_UPLOAD
from .db import init_db, Session, Visitor, Record
from .security import current, new_session, rate_limit
from .vision import decode_image, capabilities
from .agent import agent
logging.basicConfig(level=logging.INFO,format='%(levelname)s %(name)s %(message)s')
@asynccontextmanager
async def lifespan(app):
    init_db()
    yield
app=FastAPI(title='Baseer AI',version='0.2.0',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

class BodyLimit:
    # Bound entire request before Starlette's multipart parser spools data.
    def __init__(self,app): self.app=app
    async def __call__(self,scope,receive,send):
        if scope['type']!='http': return await self.app(scope,receive,send)
        headers=dict(scope.get('headers',[]));limit=MAX_UPLOAD+65536
        try:
            if int(headers.get(b'content-length',b'0'))>limit:
                return await JSONResponse({'detail':'حجم الطلب يتجاوز 8 ميجابايت'},413)(scope,receive,send)
        except ValueError:
            return await JSONResponse({'detail':'طول طلب غير صالح'},400)(scope,receive,send)
        chunks=[];count=0
        while True:
            message=await receive()
            if message['type']=='http.disconnect': return
            count+=len(message.get('body',b''))
            if count>limit: return await JSONResponse({'detail':'حجم الطلب يتجاوز 8 ميجابايت'},413)(scope,receive,send)
            chunks.append(message)
            if not message.get('more_body',False):break
        async def replay():
            if chunks:return chunks.pop(0)
            return await receive()
        await self.app(scope,replay,send)
app.add_middleware(BodyLimit)
@app.middleware('http')
async def headers(request,call_next):
    try: response=await call_next(request)
    except Exception:
        logging.getLogger('baseer').error('Unhandled server error; details intentionally suppressed')
        response=JSONResponse({'detail':'خطأ داخلي؛ حاول لاحقا.'},500)
    response.headers.update({'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
        'X-Frame-Options':'DENY','Permissions-Policy':'camera=(self), microphone=(self), geolocation=()',
        'Content-Security-Policy':"default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"})
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control']='no-store'
    if request.url.path=='/sw.js':response.headers['Cache-Control']='no-cache'
    from .config import PRODUCTION
    if PRODUCTION:response.headers['Strict-Transport-Security']='max-age=31536000'
    return response
@app.get('/api/health')
def health():
    try:
        with Session() as db:db.execute(text('SELECT 1'))
        return {'status':'ok','version':'0.2.0'}
    except Exception:return JSONResponse({'status':'unhealthy'},503)
@app.get('/api/session')
def session(request:Request,response:Response):return new_session(request,response)
@app.get('/api/capabilities')
def caps(request:Request):
    current(request)
    return capabilities()
class Settings(BaseModel):
    model_config=ConfigDict(extra='forbid')
    auto_speak:bool=True
    rate:float=Field(1,ge=0.5,le=2)
    language:str=Field('ar-SA',pattern=r'^(ar-SA|ar-EG|en-US)$')
    high_contrast:bool=False
    large_text:bool=False
    save_history:bool=False
    cloud_consent:bool=False
    theme:str=Field('dark',pattern=r'^(dark|light)$')
@app.get('/api/settings')
def get_settings(request:Request):
    sid=current(request)
    with Session() as db:return Settings(**json.loads(db.get(Visitor,sid).settings)).model_dump()
@app.put('/api/settings')
def set_settings(request:Request,body:Settings):
    sid=current(request,True)
    with Session() as db:db.get(Visitor,sid).settings=body.model_dump_json();db.commit()
    return body
@app.get('/api/history')
def history(request:Request):
    sid=current(request)
    with Session() as db:
        rows=db.scalars(select(Record).where(Record.visitor==sid).order_by(Record.created.desc()).limit(100)).all()
        return [{'id':r.id,'question':r.question,'answer':r.answer,'created':r.created,'mode':r.mode} for r in rows]
@app.delete('/api/history')
def clear_history(request:Request):
    sid=current(request,True)
    with Session() as db:db.execute(delete(Record).where(Record.visitor==sid));db.commit()
    return {'deleted':True}
@app.delete('/api/account')
def forget(request:Request,response:Response):
    sid=current(request,True)
    with Session() as db:db.execute(delete(Visitor).where(Visitor.id==sid));db.commit()
    response.delete_cookie('baseer_session',path='/')
    return {'deleted':True}
@app.post('/api/analyze')
async def analyze(request:Request,image:UploadFile=File(...),question:str=Form('صف ما يظهر في الصورة'),
                  mode:str=Form('auto'),conversation:str=Form('')):
    sid=await run_in_threadpool(current,request,True)
    await run_in_threadpool(rate_limit,sid,request)
    if mode not in ('auto','describe','read','detect','find'):raise HTTPException(422,'نوع تحليل غير صالح')
    if len(question)>2000 or not question.strip():raise HTTPException(422,'اكتب سؤالا حتى 2000 حرف')
    try:conversation=str(uuid.UUID(conversation)) if conversation else str(uuid.uuid4())
    except ValueError:raise HTTPException(422,'معرف محادثة غير صالح')
    data=await image.read(MAX_UPLOAD+1)
    await image.close()
    if len(data)>MAX_UPLOAD:raise HTTPException(413,'الحد الأقصى للصورة 8 ميجابايت')
    decoded,jpeg=await run_in_threadpool(decode_image,data)
    with Session() as db:settings=Settings(**json.loads(db.get(Visitor,sid).settings))
    return await agent.run(decoded,jpeg,question.strip(),mode,sid,conversation,settings.save_history,settings.cloud_consent)

DIST=ROOT/'frontend/dist'
if DIST.is_dir():
    app.mount('/assets',StaticFiles(directory=DIST/'assets'),name='assets')
    @app.get('/{path:path}')
    async def frontend(path:str):
        if path.startswith('api/'):raise HTTPException(404,'غير موجود')
        if path in ('sw.js','manifest.webmanifest','icon.svg','icon-192.png','icon-512.png','privacy.html','terms.html','legal.css','owner.jpg','owner-160.jpg'):
            if not (DIST/path).is_file():raise HTTPException(404,'غير موجود')
            return FileResponse(DIST/path)
        if path and path!='index.html':raise HTTPException(404,'غير موجود')
        return FileResponse(DIST/'index.html')
