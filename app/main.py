import os, uuid, secrets, hmac, hashlib, time
from pathlib import Path
from datetime import timedelta, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, Header, Request as HTTPRequest, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, update, func, or_
from sqlalchemy.exc import IntegrityError
from .db import Base, engine, Session, Request, Event, now
from .schemas import Intake, Correction, Approval, Receipt, Resolution
from .services import CATALOG, extract, missing, quote, pdf_bytes
from .extraction import error_detail

@asynccontextmanager
async def lifespan(app):
    key = os.getenv('API_KEY','')
    if len(key) < 24 or key.startswith('CAMBIAR'):
        raise RuntimeError('Ejecuta python scripts/setup.py para configurar API_KEY')
    Base.metadata.create_all(engine)
    yield

app = FastAPI(title='NEXO', version='0.1.2', lifespan=lifespan)
app.mount('/static',StaticFiles(directory=Path(__file__).parent/'static'),name='static')

def session_signature(value):
    return hmac.new(os.getenv('API_KEY','').encode(), value.encode(), hashlib.sha256).hexdigest()

def auth(request: HTTPRequest, x_api_key: str = Header(default='')):
    if x_api_key:
        if secrets.compare_digest(x_api_key,os.getenv('API_KEY','')):
            return
        raise HTTPException(401,'API key incorrecta')
    cookie=request.cookies.get('nexo_session','')
    try:
        stamp,signature=cookie.split('.',1)
        age=time.time()-int(stamp)
        valid=0<=age<43200 and secrets.compare_digest(signature,session_signature(stamp))
    except (ValueError,TypeError):
        valid=False
    if not valid:
        raise HTTPException(401,'Sesión caducada. Recarga el panel.')
    if request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin')
        if origin and origin != str(request.base_url).rstrip('/'):
            raise HTTPException(403,'Origen no autorizado')
        if request.headers.get('sec-fetch-site')=='cross-site':
            raise HTTPException(403,'Origen no autorizado')

protected = [Depends(auth)]

@app.post('/api/session')
def local_session(request: HTTPRequest):
    # The panel is local by default in Compose. Never return the API secret.
    if request.url.hostname not in ('localhost','127.0.0.1','::1'):
        raise HTTPException(403,'La conexión automática está disponible en el panel local.')
    origin=request.headers.get('origin')
    if origin and origin != str(request.base_url).rstrip('/'):
        raise HTTPException(403,'Origen no autorizado')
    if request.headers.get('sec-fetch-site')=='cross-site':
        raise HTTPException(403,'Origen no autorizado')
    stamp=str(int(time.time()))
    response=Response(content='{"connected":true}',media_type='application/json')
    response.set_cookie('nexo_session',stamp+'.'+session_signature(stamp),
                        httponly=True,samesite='strict',secure=request.url.scheme=='https',max_age=43200)
    return response

@app.get('/api/sent',dependencies=protected)
def sent_requests(q:str=Query(default='',max_length=200),page:int=Query(default=1,ge=1)):
    with Session() as s:
        filters=[Request.status=='enviada']
        if q.strip():
            term='%'+q.strip()+'%'
            filters.append(or_(Request.cliente.ilike(term),Request.email.ilike(term),Request.texto.ilike(term)))
        total=s.scalar(select(func.count()).select_from(Request).where(*filters))
        rows=s.scalars(select(Request).where(*filters).order_by(Request.updated_at.desc(),Request.id).offset((page-1)*50).limit(50))
        return {'items':[view(r) for r in rows],'total':total,'page':page,'page_size':50}

def event(s,r,kind,detail=None):
    s.add(Event(request_id=r.id,kind=kind,detail=detail or {}))

def get(s,id):
    r = s.get(Request,id)
    if not r:
        raise HTTPException(404,'Solicitud no encontrada')
    return r

def view(r):
    d = dict(r.datos)
    return {'id':r.id,'message_id':r.message_id,'cliente':r.cliente,'email':r.email,'texto':r.texto,
            'datos':d,'faltantes':missing(d),'cotizacion':r.quote,'estado':r.status,'revision':r.revision,
            'created_at':r.created_at.isoformat(),'updated_at':r.updated_at.isoformat(),
            'borrador':f"Hola {r.cliente}, adjuntamos la cotización por S/ {r.quote.get('total','—')}. La disponibilidad queda sujeta a confirmación. Saludos, Andes Capacita.",
            'pdf_url':f'/api/requests/{r.id}/pdf'}

def calculated(d):
    q=quote(d)
    status='revision_humana' if d['tipo'] != 'cotizacion' else 'faltan_datos' if missing(d) else 'pendiente_aprobacion'
    return q,status

def guarded(s,r,values,states):
    count=s.execute(update(Request).where(Request.id==r.id, Request.revision==r.revision, Request.status.in_(states)).values(**values,updated_at=now())).rowcount
    if count != 1:
        raise HTTPException(409,'La solicitud cambió o su estado no permite esta acción; actualiza la vista')
    s.flush()
    s.refresh(r)

@app.get('/')
def index():
    return FileResponse(Path(__file__).parent/'static'/'index.html')

@app.get('/health')
def health():
    return {'status':'ok'}

@app.get('/api/config',dependencies=protected)
def config():
    return {'ai_mode':os.getenv('AI_MODE','demo'),'delivery_mode':os.getenv('DELIVERY_MODE','simulation')}

@app.get('/api/catalog',dependencies=protected)
def catalog():
    return CATALOG

@app.post('/api/requests',dependencies=protected)
def intake(data:Intake):
    with Session() as s:
        old=s.scalar(select(Request).where(Request.message_id==data.message_id))
        if old:
            return {**view(old),'duplicado':True}
        r=Request(id=str(uuid.uuid4()), **data.model_dump(),datos={},quote={},status='procesando')
        s.add(r)
        try:
            s.commit()
        except IntegrityError:
            s.rollback()
            old=s.scalar(select(Request).where(Request.message_id==data.message_id))
            if old:
                return {**view(old),'duplicado':True}
            raise
        event(s,r,'recibida',{'origen':'api'})
        s.commit()
        try:
            d,metrics=extract(data.texto)
            q,status=calculated(d)
            guarded(s,r,{'datos':d,'quote':q,'status':status},['procesando'])
            event(s,r,'extraccion',metrics)
        except HTTPException:
            raise
        except Exception as exc:
            # No registrar cuerpo/respuesta externos ni secretos del proveedor.
            r.status='error_extraccion'
            r.updated_at=now()
            event(s,r,'error_extraccion',error_detail(exc))
        s.commit()
        return view(r)

@app.get('/api/requests',dependencies=protected)
def requests():
    with Session() as s:
        return [view(r) for r in s.scalars(select(Request).order_by(Request.created_at.desc()).limit(200))]

@app.get('/api/requests/{id}',dependencies=protected)
def detail(id:str):
    with Session() as s:
        r=get(s,id)
        events=s.scalars(select(Event).where(Event.request_id==id).order_by(Event.id)).all()
        return {**view(r),'diagnostico_extraccion': next((e.detail for e in reversed(events) if e.kind in ('error_extraccion','extraccion','reintento_extraccion')), {}),'eventos':[{'tipo':e.kind,'detalle':e.detail,'fecha':e.created_at.isoformat()} for e in events]}

@app.put('/api/requests/{id}',dependencies=protected)
def correct(id:str,body:Correction):
    with Session() as s:
        r=get(s,id)
        if r.revision!=body.revision:
            raise HTTPException(409,'Versión desactualizada')
        d=body.datos.model_dump()
        q,status=calculated(d)
        previous={'revision':r.revision,'datos':r.datos,'cotizacion':r.quote}
        guarded(s,r,{'datos':d,'quote':q,'status':status,'revision':r.revision+1},
                ['faltan_datos','pendiente_aprobacion','revision_humana','error_extraccion','aprobada'])
        event(s,r,'correccion',{'anterior':previous,'nueva_revision':r.revision})
        s.commit()
        return view(r)

@app.post('/api/requests/{id}/retry',dependencies=protected)
def retry(id:str,body:Approval):
    with Session() as s:
        r=get(s,id)
        if r.revision!=body.revision:
            raise HTTPException(409,'Versión desactualizada')
        guarded(s,r,{'status':'procesando'},['error_extraccion'])
        s.commit()
        try:
            d,metrics=extract(r.texto)
            q,status=calculated(d)
            guarded(s,r,{'datos':d,'quote':q,'status':status,'revision':r.revision+1},['procesando'])
            event(s,r,'reintento_extraccion',metrics)
        except Exception as exc:
            r.status='error_extraccion'
            event(s,r,'error_extraccion',error_detail(exc))
        s.commit()
        return view(r)

@app.post('/api/requests/{id}/approve',dependencies=protected)
def approve(id:str,body:Approval):
    with Session() as s:
        r=get(s,id)
        if body.revision!=r.revision:
            raise HTTPException(409,'Versión desactualizada')
        guarded(s,r,{'status':'aprobada'},['pendiente_aprobacion'])
        event(s,r,'aprobacion',{'revision':r.revision,'cotizacion':r.quote})
        s.commit()
        return view(r)

@app.get('/api/requests/{id}/pdf',dependencies=protected)
def pdf(id:str):
    with Session() as s:
        r=get(s,id)
        if not r.quote:
            raise HTTPException(409,'Completa los datos para generar el PDF')
        return Response(pdf_bytes(r),media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="NEXO_{r.id}_v{r.revision}.pdf"'})

@app.post('/api/requests/{id}/simulate',dependencies=protected)
def simulate(id:str,body:Approval):
    if os.getenv('DELIVERY_MODE','simulation')!='simulation':
        raise HTTPException(409,'El modo actual utiliza n8n para envío real')
    with Session() as s:
        r=get(s,id)
        if r.revision!=body.revision:
            raise HTTPException(409,'Versión desactualizada')
        guarded(s,r,{'status':'envio_simulado'},['aprobada'])
        event(s,r,'envio_simulado',{'email':r.email,'nota':'No se envió correo real'})
        s.commit()
        return view(r)

@app.post('/api/outbox/claim',dependencies=protected)
def claim():
    if os.getenv('DELIVERY_MODE','simulation')!='n8n':
        raise HTTPException(409,'Configura DELIVERY_MODE=n8n para envío real')
    with Session() as s:
        # PostgreSQL: bloqueo por fila y SKIP LOCKED; update condicional también protege SQLite.
        r=s.scalar(select(Request).where(Request.status=='aprobada').order_by(Request.created_at).with_for_update(skip_locked=True).limit(1))
        if not r:
            return {'ready':False}
        token=str(uuid.uuid4())
        guarded(s,r,{'status':'enviando','delivery_token':token},['aprobada'])
        event(s,r,'envio_reclamado',{'revision':r.revision})
        s.commit()
        return {**view(r),'ready':True,'delivery_token':token}

@app.post('/api/requests/{id}/sent',dependencies=protected)
def sent(id:str,body:Receipt):
    with Session() as s:
        r=get(s,id)
        if r.delivery_token!=body.delivery_token:
            raise HTTPException(409,'Token de entrega incorrecto')
        if r.status=='enviada':
            return view(r)
        guarded(s,r,{'status':'enviada'},['enviando'])
        event(s,r,'envio_confirmado',{'provider_id':body.provider_id})
        s.commit()
        return view(r)

@app.post('/api/requests/{id}/resolve',dependencies=protected)
def resolve(id:str,body:Resolution):
    with Session() as s:
        r=get(s,id)
        if r.revision!=body.revision:
            raise HTTPException(409,'Versión desactualizada')
        guarded(s,r,{'status':'enviada' if body.action=='confirm_sent' else 'aprobada','delivery_token':None},['enviando'])
        event(s,r,'resolucion_manual',body.model_dump())
        s.commit()
        return view(r)

@app.get('/api/followups',dependencies=protected)
def followups():
    cutoff=now()-timedelta(days=int(os.getenv('FOLLOWUP_DAYS','3')))
    with Session() as s:
        return [view(r) for r in s.scalars(select(Request).where(Request.status=='enviada',Request.updated_at<cutoff).limit(200))]

@app.get('/api/metrics',dependencies=protected)
def metrics():
    with Session() as s:
        all=s.scalars(select(Request)).all()
        extraction=s.scalars(select(Event).where(Event.kind.in_(['extraccion','reintento_extraccion']))).all()
        return {'solicitudes':len(all),'por_estado':{k:sum(r.status==k for r in all) for k in sorted({r.status for r in all})},
                'extracciones':len(extraction),'latencia_media_ms':round(sum(e.detail.get('duracion_ms',0) for e in extraction)/len(extraction)) if extraction else 0,
                'modo_ia':os.getenv('AI_MODE','demo'),'nota':'Sin estimación de costo; uso de tokens disponible por evento cuando el proveedor lo devuelve.'}
