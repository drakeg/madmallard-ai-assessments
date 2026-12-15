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
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name}</title><style>body{{font:16px system-ui;background:#101827;color:#f8fafc;margin:0}}main{{max-width:1050px;margin:auto;padding:3rem 1.5rem}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}}article{{background:#1e293b;border:1px solid #475569;border-radius:12px;padding:1.5rem}}span{{color:#fbbf24}}p{{color:#cbd5e1}}</style></head><body><main><h1>{name}</h1><p>Assessment dashboard · Integration preview</p><div class="grid">{cards}</div><p>Health: <a style="color:{accent}" href="/health">/health</a> · API: <a style="color:#93c5fd" href="/api/modules">/api/modules</a> · Docs: <a style="color:#93c5fd" href="/docs">/docs</a></p><p><a href="/operator" style="color:{accent}">Manage assessments</a></p><p><a href="/branding" style="color:{accent}">Brand settings</a></p></main></body></html>'''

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

@app.get('/operator', response_class=HTMLResponse)
def operator_workspace(session: Session = Depends(db)):
    name = escape(branding_out(session)['name'])
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + name + """ | Assessments</title>
    <style>body{font:16px system-ui;max-width:960px;margin:2rem auto;padding:0 1rem}form,section{border:1px solid #bbb;padding:1rem;margin:1rem 0}label{display:block;margin:.5rem 0}input,select,textarea,button{font:inherit;padding:.4rem;max-width:100%}li{margin:.5rem 0}textarea{width:90%}</style></head><body><main><a href="/">Dashboard</a><h1>Assessment workspace</h1>
    <form id="login"><label>Operator key <input id="key" type="password" required autocomplete="off"></label><button>Unlock workspace</button></form>
    <p id="notice" role="status"></p><div id="workspace" hidden>
    <button id="lock">Lock workspace</button>
    <form id="customer"><h2>New customer</h2><label>Name <input id="customerName" required maxlength="200"></label><button>Create customer</button></form>
    <form id="assessment"><h2>New assessment</h2><label>Customer <select id="customerId" required></select></label>
    <label>Module <select id="module"><option value="time-leak">Time Leak</option><option value="ai-visibility">AI Visibility</option><option value="lead-response">Lead Response</option></select></label>
    <label>Authorized scope <textarea id="scope" required minlength="5" maxlength="1000"></textarea></label>
    <label>Authorization reference <input id="consent" required minlength="3" maxlength="300"></label><button>Create assessment</button></form>
    <section><h2>Assessments</h2><ul id="records"></ul></section><section><h2>Selected assessment history</h2><ul id="history"></ul></section></div></main>
    <script>
    const el=id=>document.getElementById(id); let token='', generation=0;
    function message(s){el('notice').textContent=s}
    async function api(path,method='GET',data){
      const g=generation;
      const response=await fetch('/api/'+path,{method,headers:{'X-Operator-Key':token,'Content-Type':'application/json'},...(data===undefined?{}:{body:JSON.stringify(data)})});
      if(g!==generation)throw Error('Workspace locked');
      if(!response.ok)throw Error('Request failed ('+response.status+')');
      return response.json();
    }
    async function downloadRecord(id){
      const g=generation;
      const response=await fetch('/api/assessments/'+encodeURIComponent(id)+'/export',{headers:{'X-Operator-Key':token},cache:'no-store'});
      if(!response.ok)throw Error('Export failed ('+response.status+')');
      const blob=await response.blob();
      if(g!==generation)throw Error('Workspace locked');
      const url=URL.createObjectURL(blob);
      const link=document.createElement('a');
      link.href=url;link.download='assessment-'+id+'.html';
      document.body.append(link);
      try{link.click();}finally{link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
    }
    function lock(){generation++;token='';el('workspace').hidden=true;el('login').hidden=false;el('key').value='';el('records').replaceChildren();el('history').replaceChildren();el('customerId').replaceChildren();el('customer').reset();el('assessment').reset();}
    async function refresh(){
      const [customers,assessments]=await Promise.all([api('customers'),api('assessments')]);
      const names=new Map(customers.customers.map(c=>[c.id,c.name]));
      el('customerId').replaceChildren(...customers.customers.map(c=>new Option(c.name,c.id)));
      el('records').replaceChildren();
      for(const a of assessments.assessments){
        const li=document.createElement('li');li.textContent=(names.get(a.customer_id)||'Unknown customer')+' | '+a.module+' | '+a.status+' ';
        const history=document.createElement('button');history.textContent='History';history.onclick=()=>run(async()=>{const h=await api('assessments/'+encodeURIComponent(a.id)+'/history');el('history').replaceChildren(...h.events.map(e=>{const item=document.createElement('li');item.textContent=e.action+' — '+e.created_at;return item;}));});li.append(history);
        const download=document.createElement('button');download.textContent='Download record';download.onclick=()=>run(()=>downloadRecord(a.id));li.append(download);
        if(a.status!=='closed'){const close=document.createElement('button');close.textContent='Close';close.onclick=()=>run(async()=>{await api('assessments/'+encodeURIComponent(a.id)+'/close','POST');await refresh();});li.append(close);}
        el('records').append(li);
      }
    }
    async function run(fn){try{await fn();message('Ready');}catch(e){message(e.message);}}
    el('login').onsubmit=async e=>{e.preventDefault();token=el('key').value;el('key').value='';try{await refresh();el('workspace').hidden=false;el('login').hidden=true;message('Workspace unlocked');}catch(e){lock();message(e.message);}};
    el('lock').onclick=()=>{lock();message('Workspace locked');};
    el('customer').onsubmit=e=>{e.preventDefault();run(async()=>{await api('customers','POST',{name:el('customerName').value});el('customer').reset();await refresh();});};
    el('assessment').onsubmit=e=>{e.preventDefault();run(async()=>{await api('assessments','POST',{customer_id:el('customerId').value,module:el('module').value,scope:el('scope').value,authorization_reference:el('consent').value});el('assessment').reset();await refresh();});};
    </script></body></html>"""
