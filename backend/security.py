import hashlib, hmac, secrets, time
from fastapi import Request, HTTPException
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from .config import SECRET, EXTERNAL_URL
from .db import Session, Visitor, Bucket, cleanup
COOKIE='baseer_session'
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
def csrf(token): return hmac.new(SECRET.encode(), token.encode(), 'sha256').hexdigest()
def current(request: Request, write=False):
    token=request.cookies.get(COOKIE, '')
    if len(token)!=64: raise HTTPException(401, 'انتهت الجلسة. أعد تحميل الصفحة.')
    sid=digest(token)
    with Session() as db:
        if not db.get(Visitor,sid): raise HTTPException(401, 'جلسة غير صالحة')
    if write:
        origin=request.headers.get('origin','')
        allowed={EXTERNAL_URL} if EXTERNAL_URL else {str(request.base_url).rstrip('/')}
        if origin and origin not in allowed: raise HTTPException(403, 'مصدر الطلب غير مسموح')
        if not hmac.compare_digest(request.headers.get('x-csrf-token',''),csrf(token)):
            raise HTTPException(403, 'رمز حماية الطلب غير صالح')
    return sid
def new_session(request, response):
    token=request.cookies.get(COOKIE,'')
    sid=digest(token)
    with Session() as db:
        if len(token)!=64 or not db.get(Visitor,sid):
            token=secrets.token_hex(32);sid=digest(token)
            db.add(Visitor(id=sid))
        else:
            db.get(Visitor,sid).last_seen=time.time()
        cleanup(db);db.commit()
    from .config import PRODUCTION
    response.set_cookie(COOKIE,token,httponly=True,secure=PRODUCTION,samesite='strict',max_age=30*86400,path='/')
    response.headers['Cache-Control']='no-store'
    return {'csrf':csrf(token)}
def rate_limit(sid, request):
    minute=int(time.time()//60)
    # Session and client limits persist in PostgreSQL, including across workers.
    ip=request.client.host if request.client else 'unknown'
    for key,limit in [('u:'+sid,12),('ip:'+digest(ip),30),('global',120)]:
        bid=f'{key}:{minute}'
        with Session() as db:
            try:
                db.add(Bucket(id=bid,minute=minute,count=0));db.commit()
            except IntegrityError: db.rollback()
            result=db.execute(update(Bucket).where(Bucket.id==bid,Bucket.count < limit).values(count=Bucket.count+1))
            db.commit()
            if not result.rowcount: raise HTTPException(429,'طلبات كثيرة؛ انتظر دقيقة وأعد المحاولة',headers={'Retry-After':'60'})
