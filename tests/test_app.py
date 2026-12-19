from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    assert client.get('/health').json()['status'] == 'ok'

def test_modules():
    modules = client.get('/api/modules').json()['modules']
    assert len(modules) == 3
    assert {m['id'] for m in modules} == {'time-leak', 'ai-visibility', 'lead-response'}

def test_dashboard():
    assert 'Mad Mallard AI Assessments' in client.get('/').text

def test_offers_are_explicit_hypotheses():
    data = client.get('/api/offers').json()
    assert data['pricing_status'] == 'hypothesis'
    assert len(data['offers']) == 3
    assert all(o['requires_authorization'] for o in data['offers'])
    assert next(o for o in data['offers'] if o['id'] == 'ai-visibility')['recurring_usd'] == 300

def test_operator_auth_required():
    assert client.get('/api/customers').status_code == 401
    assert client.post('/api/customers', json={'name': 'Demo'}).status_code == 401

def test_customer_assessment_lifecycle(monkeypatch):
    monkeypatch.setenv('OPERATOR_API_KEY', 'test-only-key')
    headers = {'X-Operator-Key': 'test-only-key'}
    customer = client.post('/api/customers', headers=headers, json={'name': 'Example Shop'})
    assert customer.status_code == 201
    customer_id = customer.json()['id']
    assert any(c['id'] == customer_id for c in client.get('/api/customers', headers=headers).json()['customers'])
    payload = {'customer_id': customer_id, 'module': 'ai-visibility', 'scope': 'Authorized brand visibility audit', 'authorization_reference': 'TEST-CONSENT-001'}
    created = client.post('/api/assessments', headers=headers, json=payload)
    assert created.status_code == 201
    assessment_id = created.json()['id']
    assert created.json()['status'] == 'draft'
    assert any(a['id'] == assessment_id for a in client.get('/api/assessments', headers=headers).json()['assessments'])
    assert client.post(f'/api/assessments/{assessment_id}/close', headers=headers).json()['status'] == 'closed'
    assert client.post('/api/assessments', headers=headers, json={**payload, 'module': 'unknown'}).status_code == 422

    export_url = f'/api/assessments/{assessment_id}/export'
    assert client.get(export_url).status_code == 401
    exported = client.get(export_url, headers=headers)
    assert exported.status_code == 200
    assert 'attachment' in exported.headers['content-disposition']
    assert 'TEST-CONSENT-001' in exported.text
    assert 'Administrative record only' in exported.text
    assert client.get('/api/assessments/missing/export', headers=headers).status_code == 404

    history_url = f'/api/assessments/{assessment_id}/history'
    assert client.get(history_url).status_code == 401
    assert client.post(f'/api/assessments/{assessment_id}/close', headers=headers).status_code == 200
    events = client.get(history_url, headers=headers).json()['events']
    assert [e['action'] for e in events] == ['created', 'closed']
    assert client.get('/api/assessments/missing/history', headers=headers).status_code == 404

def test_installation_branding(monkeypatch):
    monkeypatch.setenv('OPERATOR_API_KEY', 'test-only-key')
    headers = {'X-Operator-Key': 'test-only-key'}
    original = client.get('/api/branding').json()
    payload = {'name': 'Example <Agency>', 'accent': '#123456'}
    assert client.put('/api/branding', json=payload).status_code == 401
    try:
        assert client.put('/api/branding', headers=headers, json=payload).status_code == 200
        assert client.get('/api/branding').json() == payload
        page = client.get('/').text
        assert 'Example &lt;Agency&gt;' in page
        assert '#123456' in page
        assert 'ActivityWatch' not in page
        assert client.put('/api/branding', headers=headers, json={**payload, 'accent': 'red;'}).status_code == 422
        assert client.get('/branding').status_code == 200
    finally:
        client.put('/api/branding', headers=headers, json=original)

def test_operator_workspace_shell():
    page = client.get('/operator')
    assert page.status_code == 200
    assert 'Assessment workspace' in page.text
    assert 'Download record' in page.text
    assert 'downloadRecord(a.id)' in page.text
    assert 'URL.revokeObjectURL' in page.text
    assert 'Authorization reference' in page.text
    assert 'id="workspace" hidden' in page.text
    assert client.get('/api/assessments').status_code == 401
