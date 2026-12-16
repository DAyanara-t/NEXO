import os
from fastapi.testclient import TestClient
from app.main import app

def test_local_session_and_n8n_key():
    with TestClient(app,base_url='http://localhost') as c:
        assert c.get('/api/requests').status_code==401
        res=c.post('/api/session')
        assert res.status_code==200
        assert os.environ['API_KEY'] not in res.text
        assert 'HttpOnly' in res.headers['set-cookie']
        assert c.get('/api/requests').status_code==200
        assert c.post('/api/requests',headers={'Origin':'https://external.example'},json={}).status_code==403
    with TestClient(app) as c:
        assert c.get('/api/requests',headers={'X-API-Key':os.environ['API_KEY']}).status_code==200

def test_session_rejects_external_origin_and_host():
    with TestClient(app,base_url='http://localhost') as c:
        assert c.post('/api/session',headers={'Origin':'https://external.example'}).status_code==403
        assert c.post('/api/session',headers={'Sec-Fetch-Site':'cross-site'}).status_code==403
        c.cookies.set('nexo_session','invalid.cookie')
        assert c.get('/api/config').status_code==401
    with TestClient(app,base_url='http://external.example') as c:
        assert c.post('/api/session').status_code==403

def test_sent_registry_search_and_pdf(monkeypatch):
    monkeypatch.setenv('AI_MODE','demo')
    monkeypatch.setenv('DELIVERY_MODE','n8n')
    with TestClient(app,base_url='http://localhost') as c:
        c.post('/api/session')
        r=c.post('/api/requests',json={'message_id':'sent-registry-unique','cliente':'Registro Cliente','email':'registry@example.com','texto':'Cotización de Excel para 25 personas virtual 12 horas.'}).json()
        c.post('/api/requests/'+r['id']+'/approve',json={'revision':r['revision']})
        for _ in range(30):
            claim=c.post('/api/outbox/claim').json()
            if not claim['ready']:break
            c.post('/api/requests/'+claim['id']+'/sent',json={'delivery_token':claim['delivery_token'],'provider_id':'test-smtp'})
        data=c.get('/api/sent?q=registry@example.com').json()
        assert data['total']==1 and data['items'][0]['id']==r['id']
        assert data['items'][0]['texto']==r['texto']
        assert c.get(data['items'][0]['pdf_url']).content.startswith(b'%PDF')
        assert c.get('/api/sent?q=unmatched-client').json()['total']==0
        assert c.get('/api/sent?page=0').status_code==422
