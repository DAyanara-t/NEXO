import json
import httpx
import pytest
from app import extraction as x

TEXT='Necesitamos una cotización de Power BI para 80 trabajadores, modalidad virtual y duración de 12 horas.'
DATA={'tipo':'cotizacion','servicio':'power_bi','participantes':80,'modalidad':'virtual','duracion_horas':12,'fecha_solicitada':None}

def provider(monkeypatch, replies):
    monkeypatch.setenv('AI_MODE','gemini')
    monkeypatch.setenv('GEMINI_API_KEY','test-key-not-real')
    monkeypatch.setenv('GEMINI_MODEL','test-model')
    monkeypatch.setenv('EXTRACTION_LOCAL_FALLBACK','true')
    monkeypatch.setattr(x.time,'sleep',lambda _:None)
    calls=[]
    def handler(request):
        calls.append(request)
        return replies[min(len(calls)-1,len(replies)-1)]
    real=httpx.Client
    monkeypatch.setattr(x.httpx,'Client',lambda **kw:real(transport=httpx.MockTransport(handler),**kw))
    return calls

def ok():
    return httpx.Response(200,json={'candidates':[{'content':{'parts':[{'text':json.dumps(DATA)}]}}],'usageMetadata':{'totalTokenCount':10}})

def test_retries_transient_then_success(monkeypatch):
    calls=provider(monkeypatch,[httpx.Response(429,json={}),httpx.Response(503,json={}),ok()])
    d,m=x.extract_text(TEXT)
    assert d['participantes']==80 and m['metodo']=='llm' and m['intentos']==3
    assert len(calls)==3

def test_permanent_error_fallback_is_visible_and_no_retry(monkeypatch):
    calls=provider(monkeypatch,[httpx.Response(404,json={'error':{'message':'SECRET CLIENT TEXT'}})])
    d,m=x.extract_text(TEXT)
    assert d==DATA and m['metodo']=='reglas_respaldo'
    assert m['error_proveedor']['http_status']==404 and 'advertencia' in m
    assert len(calls)==1 and 'SECRET' not in json.dumps(m)

def test_ambiguous_request_does_not_fallback(monkeypatch):
    provider(monkeypatch,[httpx.Response(429,json={})])
    with pytest.raises(x.ExtractionError) as e:
        x.extract_text('Cotización de Power BI para 25 o 80 personas virtual 12 horas.')
    assert e.value.detail['http_status']==429 and e.value.detail['intentos']==3

def test_fallback_can_be_disabled(monkeypatch):
    provider(monkeypatch,[httpx.Response(403,json={})])
    monkeypatch.setenv('EXTRACTION_LOCAL_FALLBACK','false')
    with pytest.raises(x.ExtractionError):x.extract_text(TEXT)

def test_invalid_response_recovers_without_pretending_llm_success(monkeypatch):
    calls=provider(monkeypatch,[httpx.Response(200,json={'candidates':[]})])
    d,m=x.extract_text(TEXT)
    assert d['duracion_horas']==12 and m['error_proveedor']['codigo']=='respuesta_invalida'
    assert len(calls)==1

@pytest.mark.parametrize('text',[
    'Cotización de Excel para -5 personas virtual 12 horas.',
    'Cotización de Excel para 25.5 personas virtual 12 horas.',
    'Cotización de Excel para 25 personas virtual y presencial 12 horas.',
    'Cotización de Excel y Python para 25 personas virtual 12 horas.',
    'Cotización de Excel para 25 personas virtual 12 horas en noviembre.',
    'Reclamo por Excel para 25 personas virtual 12 horas.',
    'Cotización de Excel para 25 personas no virtual 12 horas.',
    'Cotización de Excel para 25 personas virtual 8-12 horas.'
])
def test_conservative_backup(text):
    assert x.local_extract(text,strict=True) is None

def test_clear_demo_and_missing_fields(monkeypatch):
    monkeypatch.setenv('AI_MODE','demo')
    assert x.extract_text(TEXT)[0]==DATA
    d,_=x.extract_text('Necesito cotización de Excel para 20 empleados.')
    assert d['participantes']==20 and d['duracion_horas'] is None

def test_diagnostics_reach_api(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    import os
    provider(monkeypatch,[httpx.Response(403,json={})])
    monkeypatch.setenv('EXTRACTION_LOCAL_FALLBACK','false')
    with TestClient(app) as c:
        headers={'X-API-Key':os.environ['API_KEY']}
        r=c.post('/api/requests',headers=headers,json={'message_id':'diagnostic-test','cliente':'Prueba','email':'test@example.com','texto':TEXT}).json()
        detail=c.get('/api/requests/'+r['id'],headers=headers).json()
    assert detail['estado']=='error_extraccion'
    assert detail['diagnostico_extraccion']['http_status']==403
    assert 'test-key-not-real' not in json.dumps(detail)
