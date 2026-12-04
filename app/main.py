from fastapi import FastAPI, Depends
from html import escape
from sqlalchemy.orm import Session
from fastapi.responses import HTMLResponse
from app.records import router, Base, engine, db, branding_out

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Mad Mallard AI Assessments", version="0.0.1")

app.include_router(router)

MODULES = [
    {"id": "time-leak", "name": "Time Leak", "source": "ActivityWatch", "status": "planned"},
    {"id": "ai-visibility", "name": "AI Visibility", "source": "Elmo", "status": "planned"},
    {"id": "lead-response", "name": "Lead Response", "source": "Browser Use", "status": "planned"},
]

# Indicative offer prices from the source video; hypotheses, not validated sales.
OFFERS = [
    {"id": "time-leak", "assessment_usd": 999, "recurring_usd": None, "requires_authorization": True},
    {"id": "ai-visibility", "assessment_usd": 999, "recurring_usd": 300, "requires_authorization": True},
    {"id": "lead-response", "assessment_usd": 999, "recurring_usd": None, "requires_authorization": True},
]

@app.get('/api/offers')
def offers():
    return {"offers": OFFERS, "pricing_status": "hypothesis", "currency": "USD"}

@app.get('/health')
def health():
    return {"status": "ok", "phase": "sprint-0"}

@app.get('/api/modules')
def modules():
    return {"modules": MODULES}

@app.get('/', response_class=HTMLResponse)
def home(session: Session = Depends(db)):
    brand = branding_out(session)
    name = escape(brand['name'])
    accent = brand['accent']
    cards = ''.join(f'<article><h2>{m["name"]}</h2><span>Integration planned</span></article>' for m in MODULES)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name}</title><style>body{{font:16px system-ui;background:#101827;color:#f8fafc;margin:0}}main{{max-width:1050px;margin:auto;padding:3rem 1.5rem}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}}article{{background:#1e293b;border:1px solid #475569;border-radius:12px;padding:1.5rem}}span{{color:#fbbf24}}p{{color:#cbd5e1}}</style></head><body><main><h1>{name}</h1><p>Assessment dashboard · Integration preview</p><div class="grid">{cards}</div><p>Health: <a style="color:{accent}" href="/health">/health</a> · API: <a style="color:#93c5fd" href="/api/modules">/api/modules</a> · Docs: <a style="color:#93c5fd" href="/docs">/docs</a></p><p><a href="/branding" style="color:{accent}">Brand settings</a></p></main></body></html>'''

@app.get('/branding', response_class=HTMLResponse)
def branding_settings():
    return """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Brand settings</title></head><body>
    <main><h1>Brand settings</h1><form id="settings">
    <p><label>Company name <input id="company" maxlength="100" required></label></p>
    <p><label>Accent color <input id="accent" type="color" required></label></p>
    <p><label>Operator key <input id="key" type="password" required autocomplete="off"></label></p>
    <button>Save branding</button></form><p id="status" role="status"></p><a href="/">Dashboard</a></main>
    <script>
    const company=document.getElementById('company'), accent=document.getElementById('accent'), key=document.getElementById('key'), status=document.getElementById('status');
    fetch('/api/branding').then(r=>r.json()).then(b=>{company.value=b.name;accent.value=b.accent}).catch(()=>{status.textContent='Unable to load branding'});
    document.getElementById('settings').addEventListener('submit',async e=>{
      e.preventDefault();
      try {
        const r=await fetch('/api/branding',{method:'PUT',headers:{'Content-Type':'application/json','X-Operator-Key':key.value},body:JSON.stringify({name:company.value,accent:accent.value})});
        status.textContent=r.ok?'Branding saved. Return to dashboard to view.':'Unable to save branding. Check key and settings.';
      } catch {status.textContent='Network error';} finally {key.value='';}
    });
    </script></body></html>"""
