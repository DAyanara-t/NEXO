import os, tempfile
from pathlib import Path
os.environ['DATABASE_URL']='sqlite:///'+str(Path(tempfile.mkdtemp())/'test.db')
os.environ['API_KEY']='test-secret-with-at-least-24-characters'
os.environ['AI_MODE']='demo'
os.environ['DELIVERY_MODE']='simulation'
from fastapi.testclient import TestClient
from app.main import app
from app.services import quote

H={'X-API-Key':os.environ['API_KEY']}
def payload(id='complete'):
    return {'message_id':id,'cliente':'Empresa de prueba','email':'cliente@example.com','texto':'Cotización de Power BI para 50 trabajadores virtual 12 horas.'}

def test_quote_decimal_discount_tax():
    q=quote({'tipo':'cotizacion','servicio':'power_bi','participantes':50,'modalidad':'virtual','duracion_horas':12})
    assert q['base']=='7200.00'
    assert q['subtotal']=='6480.00'
    assert q['igv']=='1166.40'
    assert q['total']=='7646.40'

def test_auth():
    with TestClient(app) as c:
        assert c.get('/api/requests').status_code==401
        assert c.get('/health').status_code==200

def test_lifecycle_duplicate_approval_pdf():
    with TestClient(app) as c:
        r=c.post('/api/requests',headers=H,json=payload()).json()
        assert r['estado']=='pendiente_aprobacion'
        id=r['id']
        again=c.post('/api/requests',headers=H,json=payload()).json()
        assert again['duplicado'] and again['id']==id
        assert c.post(f'/api/requests/{id}/simulate',headers=H,json={'revision':1}).status_code==409
        pdf=c.get(f'/api/requests/{id}/pdf',headers=H)
        assert pdf.content.startswith(b'%PDF')
        assert c.post(f'/api/requests/{id}/approve',headers=H,json={'revision':1}).json()['estado']=='aprobada'
        assert c.post(f'/api/requests/{id}/simulate',headers=H,json={'revision':1}).json()['estado']=='envio_simulado'
        assert c.post(f'/api/requests/{id}/simulate',headers=H,json={'revision':1}).status_code==409

def test_missing_correction_and_stale_revision():
    with TestClient(app) as c:
        p=payload('missing');p['texto']='Cotización de Excel para 20 personas.'
        r=c.post('/api/requests',headers=H,json=p).json();id=r['id']
        assert r['estado']=='faltan_datos'
        assert c.post(f'/api/requests/{id}/approve',headers=H,json={'revision':1}).status_code==409
        d=r['datos'];d.update(modalidad='virtual',duracion_horas=8)
        revised=c.put(f'/api/requests/{id}',headers=H,json={'revision':1,'datos':d}).json()
        assert revised['revision']==2 and revised['estado']=='pendiente_aprobacion'
        assert c.post(f'/api/requests/{id}/approve',headers=H,json={'revision':1}).status_code==409
        assert c.post(f'/api/requests/{id}/approve',headers=H,json={'revision':2}).status_code==200

def test_claim_ack_and_uncertain_delivery(monkeypatch):
    monkeypatch.setenv('DELIVERY_MODE','n8n')
    with TestClient(app) as c:
        r=c.post('/api/requests',headers=H,json=payload('dispatch')).json();id=r['id']
        c.post(f'/api/requests/{id}/approve',headers=H,json={'revision':1})
        # Puede haber otra aprobación de un test previo; reclama hasta obtener el objetivo.
        claims=[]
        for _ in range(10):
            result=c.post('/api/outbox/claim',headers=H).json()
            if not result['ready']:break
            claims.append(result)
        target=next(x for x in claims if x['id']==id)
        assert sum(x['id']==id for x in claims)==1
        assert c.post('/api/outbox/claim',headers=H).json()=={'ready':False}
        assert c.put(f'/api/requests/{id}',headers=H,json={'revision':1,'datos':r['datos']}).status_code==409
        assert c.post(f'/api/requests/{id}/sent',headers=H,json={'delivery_token':'incorrect','provider_id':'smtp-1'}).status_code==409
        body={'delivery_token':target['delivery_token'],'provider_id':'smtp-1'}
        assert c.post(f'/api/requests/{id}/sent',headers=H,json=body).json()['estado']=='enviada'
        assert c.post(f'/api/requests/{id}/sent',headers=H,json=body).status_code==200

def test_no_automatic_quote_for_complaint():
    with TestClient(app) as c:
        p=payload('complaint');p['texto']='Reclamo por Python para 10 personas virtual 8 horas.'
        r=c.post('/api/requests',headers=H,json=p).json()
        assert r['estado']=='revision_humana' and not r['cotizacion']

def test_invalid_numbers():
    with TestClient(app) as c:
        r=c.post('/api/requests',headers=H,json=payload('invalid')).json()
        d=r['datos'];d['participantes']=-1
        assert c.put('/api/requests/'+r['id'],headers=H,json={'revision':1,'datos':d}).status_code==422

def test_extraction_failure_is_persisted(monkeypatch):
    monkeypatch.setenv('AI_MODE','gemini');monkeypatch.setenv('GEMINI_API_KEY','');monkeypatch.setenv('GEMINI_MODEL','')
    with TestClient(app) as c:
        r=c.post('/api/requests',headers=H,json=payload('api-failure')).json()
        assert r['estado']=='error_extraccion'
        detail=c.get('/api/requests/'+r['id'],headers=H).json()
        assert detail['eventos'][-1]['tipo']=='error_extraccion'
