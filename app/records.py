from __future__ import annotations

"""Consent-gated customer and assessment API with durable PostgreSQL records."""
import os
import secrets
from datetime import datetime, timezone
from uuid import uuid4
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, String, DateTime, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./assessments-dev.db')
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {}, pool_pre_ping=True)
SessionLocal = sessionmaker(engine)

class Base(DeclarativeBase):
    pass

class Customer(Base):
    __tablename__ = 'customers'
    id = Column(String(36), primary_key=True)
    name = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)

class Assessment(Base):
    __tablename__ = 'assessments'
    id = Column(String(36), primary_key=True)
    customer_id = Column(String(36), ForeignKey('customers.id'), nullable=False)
    module = Column(String(32), nullable=False)
    scope = Column(String(1000), nullable=False)
    authorization_reference = Column(String(300), nullable=False)
    status = Column(String(24), nullable=False, default='draft')
    created_at = Column(DateTime(timezone=True), nullable=False)

class AssessmentEvent(Base):
    __tablename__ = 'assessment_events'
    id = Column(String(36), primary_key=True)
    assessment_id = Column(String(36), ForeignKey('assessments.id'), nullable=False, index=True)
    action = Column(String(24), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)

def record_event(session, assessment_id, action):
    session.add(AssessmentEvent(id=str(uuid4()), assessment_id=assessment_id,
                                action=action, created_at=datetime.now(timezone.utc)))

class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)

class AssessmentIn(BaseModel):
    customer_id: str
    module: str
    scope: str = Field(min_length=5, max_length=1000)
    authorization_reference: str = Field(min_length=3, max_length=300)

router = APIRouter(prefix='/api', tags=['operator'])

def authorize(x_operator_key: Optional[str] = Header(default=None)):
    key = os.getenv('OPERATOR_API_KEY', '')
    if not key or not x_operator_key or not secrets.compare_digest(key, x_operator_key):
        raise HTTPException(status_code=401, detail='Operator API key required')

def db():
    with SessionLocal() as session:
        yield session

def customer_out(c):
    return {'id': c.id, 'name': c.name, 'created_at': c.created_at.isoformat()}

def assessment_out(a):
    return {'id': a.id, 'customer_id': a.customer_id, 'module': a.module, 'scope': a.scope, 'authorization_reference': a.authorization_reference, 'status': a.status, 'created_at': a.created_at.isoformat()}

@router.post('/customers', status_code=201, dependencies=[Depends(authorize)])
def create_customer(data: CustomerIn, session: Session = Depends(db)):
    c = Customer(id=str(uuid4()), name=data.name.strip(), created_at=datetime.now(timezone.utc))
    session.add(c); session.commit()
    return customer_out(c)

@router.get('/customers', dependencies=[Depends(authorize)])
def list_customers(session: Session = Depends(db)):
    return {'customers': [customer_out(c) for c in session.scalars(select(Customer).order_by(Customer.created_at.desc()))]}

@router.post('/assessments', status_code=201, dependencies=[Depends(authorize)])
def create_assessment(data: AssessmentIn, session: Session = Depends(db)):
    if data.module not in {'time-leak', 'ai-visibility', 'lead-response'}:
        raise HTTPException(422, 'Unknown assessment module')
    if session.get(Customer, data.customer_id) is None:
        raise HTTPException(404, 'Customer not found')
    a = Assessment(id=str(uuid4()), customer_id=data.customer_id, module=data.module, scope=data.scope, authorization_reference=data.authorization_reference, status='draft', created_at=datetime.now(timezone.utc))
    session.add(a)
    session.flush()
    record_event(session, a.id, 'created')
    session.commit()
    return assessment_out(a)

@router.get('/assessments', dependencies=[Depends(authorize)])
def list_assessments(session: Session = Depends(db)):
    return {'assessments': [assessment_out(a) for a in session.scalars(select(Assessment).order_by(Assessment.created_at.desc()))]}

@router.post('/assessments/{assessment_id}/close', dependencies=[Depends(authorize)])
def close_assessment(assessment_id: str, session: Session = Depends(db)):
    a = session.get(Assessment, assessment_id)
    if a is None:
        raise HTTPException(404, 'Assessment not found')
    if a.status != 'closed':
        a.status = 'closed'
        record_event(session, a.id, 'closed')
        session.commit()
    return assessment_out(a)

@router.get('/assessments/{assessment_id}/history', dependencies=[Depends(authorize)])
def assessment_history(assessment_id: str, session: Session = Depends(db)):
    if session.get(Assessment, assessment_id) is None:
        raise HTTPException(404, 'Assessment not found')
    events = session.scalars(select(AssessmentEvent).where(
        AssessmentEvent.assessment_id == assessment_id).order_by(AssessmentEvent.created_at, AssessmentEvent.id))
    return {'events': [{'id': e.id, 'action': e.action, 'created_at': e.created_at.isoformat()} for e in events]}

# Single-installation branding; not a multi-tenant authorization boundary.
class Branding(Base):
    __tablename__ = 'branding'
    id = Column(String(20), primary_key=True)
    name = Column(String(100), nullable=False)
    accent = Column(String(7), nullable=False)

class BrandingIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    accent: str = Field(pattern=r'^#[0-9a-fA-F]{6}$')

def branding_out(session):
    row = session.get(Branding, 'installation')
    return {'name': row.name, 'accent': row.accent} if row else {
        'name': 'Mad Mallard AI Assessments', 'accent': '#93c5fd'}

@router.get('/branding')
def get_branding(session: Session = Depends(db)):
    return branding_out(session)

@router.put('/branding', dependencies=[Depends(authorize)])
def update_branding(data: BrandingIn, session: Session = Depends(db)):
    if not data.name.strip():
        raise HTTPException(422, 'Brand name cannot be blank')
    session.merge(Branding(id='installation', name=data.name.strip(), accent=data.accent))
    session.commit()
    return branding_out(session)

@router.get('/assessments/{assessment_id}/export', dependencies=[Depends(authorize)])
def export_assessment(assessment_id: str, session: Session = Depends(db)):
    from fastapi.responses import HTMLResponse
    from html import escape
    a = session.get(Assessment, assessment_id)
    if a is None:
        raise HTTPException(404, 'Assessment not found')
    customer = session.get(Customer, a.customer_id)
    brand = branding_out(session)
    fields = [('Customer', customer.name if customer else 'Unavailable'),
              ('Module', a.module), ('Status', a.status), ('Scope', a.scope),
              ('Authorization reference', a.authorization_reference)]
    rows = ''.join('<dt>'+escape(k)+'</dt><dd>'+escape(v)+'</dd>' for k,v in fields)
    events = assessment_history(assessment_id, session)['events']
    history = ''.join('<li>'+escape(e['action'])+' — '+escape(e['created_at'])+'</li>' for e in events)
    page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Assessment record</title>'
            '<style>body{font:16px system-ui;max-width:800px;margin:2rem auto;padding:1rem}dd{white-space:pre-wrap;margin-bottom:1rem}h1{border-bottom:4px solid '+brand['accent']+'}</style></head><body>'
            '<h1>'+escape(brand['name'])+'</h1><h2>Assessment record</h2>'
            '<p>Administrative record only; no assessment findings are implied.</p><dl>'+rows+
            '</dl><h2>Recorded history</h2><ul>'+history+'</ul></body></html>')
    return HTMLResponse(page, headers={'Content-Disposition': 'attachment; filename="assessment-'+a.id+'.html"', 'Cache-Control':'no-store'})
