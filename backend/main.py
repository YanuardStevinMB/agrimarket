import os, secrets, hashlib, re, base64, io, uuid, datetime
from pathlib import Path
from decimal import Decimal
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, Header, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import (create_engine, MetaData, Table, Column, Integer, String, Text, Numeric, Boolean, ForeignKey, UniqueConstraint, select, insert, update, func, and_)
from sqlalchemy.exc import IntegrityError
from sqlalchemy import event
from argon2 import PasswordHasher
from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
DATABASE_URL=os.getenv('DATABASE_URL',f'sqlite:///{ROOT / "agrimarket.db"}')
engine=create_engine(DATABASE_URL, **({'connect_args':{'check_same_thread':False,'timeout':15}} if DATABASE_URL.startswith('sqlite') else {'pool_pre_ping':True}))
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def sqlite_setup(conn, record):
        cursor=conn.cursor(); cursor.execute("PRAGMA foreign_keys=ON"); cursor.execute("PRAGMA busy_timeout=15000"); cursor.close()
md=MetaData(); ph=PasswordHasher(); now=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
CATEGORIES=['Hortalizas','Tubérculos','Frutas','Granos','Otros']; MUNICIPALITIES=['Barranquilla','Soledad','Malambo','Puerto Colombia','Galapa','Neiva','Rivera','Palermo','Campoalegre']; UNITS=['kg','libra','unidad','manojo','bulto']
users=Table('users',md,Column('id',Integer,primary_key=True),Column('name',String(100),nullable=False),Column('phone',String(15),unique=True,nullable=False),Column('password_hash',Text,nullable=False),Column('role',String(20),nullable=False),Column('municipality',String(80),nullable=False),Column('demo',Boolean,nullable=False,default=False))
sessions=Table('sessions',md,Column('token_hash',String(64),primary_key=True),Column('user_id',ForeignKey('users.id'),nullable=False),Column('expires',String(40),nullable=False))
products=Table('products',md,Column('id',Integer,primary_key=True),Column('producer_id',ForeignKey('users.id'),nullable=False),Column('name',String(100),nullable=False),Column('description',Text,nullable=False),Column('category',String(40),nullable=False),Column('municipality',String(80),nullable=False),Column('price',Numeric(14,2),nullable=False),Column('unit',String(20),nullable=False),Column('image',Text,nullable=False),Column('available',Boolean,nullable=False),Column('retired',Boolean,nullable=False,default=False),Column('version',Integer,nullable=False,default=1),Column('updated_at',String(40),nullable=False))
requests=Table('purchase_requests',md,Column('id',String(36),primary_key=True),Column('consumer_id',ForeignKey('users.id'),nullable=False),Column('producer_id',ForeignKey('users.id'),nullable=False),Column('product_id',ForeignKey('products.id'),nullable=False),Column('product_name',String(100),nullable=False),Column('quantity',Numeric(14,3),nullable=False),Column('unit',String(20),nullable=False),Column('price',Numeric(14,2),nullable=False),Column('note',Text,nullable=False),Column('status',String(20),nullable=False),Column('created_at',String(40),nullable=False),Column('answered_at',String(40)),Column('request_key',String(36),nullable=False),UniqueConstraint('consumer_id','request_key'))

def fail(code,msg): raise HTTPException(code,msg)
def phone_normalize(v):
    v=re.sub(r'[\s()+-]','',v)
    if len(v)==12 and v.startswith('57'): v=v[2:]
    if not re.fullmatch(r'3\d{9}',v): fail(422,'Ingresa un celular colombiano de 10 dígitos.')
    return v

def safe_user(u): return {k:u[k] for k in ('id','name','phone','role','municipality','demo')}
def token_hash(t): return hashlib.sha256(t.encode()).hexdigest()
def get_user(authorization:str|None=Header(None)):
    if not authorization or not authorization.startswith('Bearer '): fail(401,'Inicia sesión para continuar.')
    with engine.connect() as c:
        u=c.execute(select(users).join(sessions,sessions.c.user_id==users.c.id).where(sessions.c.token_hash==token_hash(authorization[7:]),sessions.c.expires>now())).mappings().first()
    if not u: fail(401,'Sesión no válida o vencida.')
    return dict(u)
def role(u,r):
    if u['role']!=r: fail(403,'Esta acción no está permitida para tu rol.')
def get_product(c,id,lock=False):
    q=select(products).where(products.c.id==id)
    if lock: q=q.with_for_update()
    p=c.execute(q).mappings().first()
    if not p: fail(404,'Producto no encontrado.')
    return dict(p)
def seed():
    with engine.begin() as c:
        if c.execute(select(func.count()).select_from(users)).scalar(): return
        for name,phone,r,city in [('Productor demostrativo A','3000000001','productor','Barranquilla'),('Consumidora demostrativa','3000000002','consumidor','Barranquilla'),('Productor demostrativo B','3000000003','productor','Soledad')]:
            c.execute(insert(users).values(name=name,phone=phone,password_hash=ph.hash('Demo2026!'),role=r,municipality=city,demo=True))
        for phone,name,cat,city,price,img,desc in [('3000000001','Tomate fresco','Hortalizas','Barranquilla',2000,'tomate.jpg','Tomates rojos, firmes y de tamaño variado. Información declarada de ejemplo.'),('3000000003','Papa','Tubérculos','Soledad',3500,'papa.jpg','Papa de tamaño mediano. Oferta demostrativa.')]:
            uid=c.execute(select(users.c.id).where(users.c.phone==phone)).scalar_one(); c.execute(insert(products).values(producer_id=uid,name=name,description=desc,category=cat,municipality=city,price=price,unit='kg',image='/assets/'+img,available=True,retired=False,version=1,updated_at=now()))
@asynccontextmanager
async def lifespan(app):
    md.create_all(engine)
    if os.getenv('SEED_DEMO','1')=='1': seed()
    yield
app=FastAPI(title='AgriMarket API',version='1.0.0',lifespan=lifespan)
@app.get('/api/health')
def health():
    with engine.connect() as c: c.execute(select(1))
    return {'status':'ok','database':engine.dialect.name}
@app.get('/api/options')
def options(): return {'categories':CATEGORIES,'municipalities':MUNICIPALITIES,'units':UNITS}
class Register(BaseModel):
    name:str=Field(min_length=2,max_length=100); phone:str; password:str=Field(min_length=8,max_length=128); role:str; municipality:str
    @field_validator('name')
    @classmethod
    def clean(cls,v):
        if len(v.strip())<2: raise ValueError('Nombre obligatorio')
        return v.strip()
class Login(BaseModel):
    phone:str; password:str=Field(max_length=128)
@app.post('/api/register',status_code=201)
def register(x:Register):
    if x.role not in ['productor','consumidor'] or x.municipality not in MUNICIPALITIES: fail(422,'Selecciona un rol y municipio válidos.')
    try:
        with engine.begin() as c: c.execute(insert(users).values(name=x.name,phone=phone_normalize(x.phone),password_hash=ph.hash(x.password),role=x.role,municipality=x.municipality,demo=False))
    except IntegrityError: fail(409,'El teléfono ya está registrado.')
    return {'message':'Cuenta creada. Inicia sesión.'}
@app.post('/api/login')
def login(x:Login):
    try: phone=phone_normalize(x.phone)
    except HTTPException: fail(401,'Teléfono o contraseña incorrectos.')
    with engine.begin() as c:
        u=c.execute(select(users).where(users.c.phone==phone)).mappings().first()
        try: valid=bool(u and ph.verify(u['password_hash'],x.password))
        except Exception: valid=False
        if not valid: fail(401,'Teléfono o contraseña incorrectos.')
        token=secrets.token_urlsafe(32); c.execute(insert(sessions).values(token_hash=token_hash(token),user_id=u['id'],expires=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=12)).isoformat(timespec='seconds')))
        return {'token':token,'user':safe_user(u)}
@app.get('/api/me')
def me(u=Depends(get_user)): return safe_user(u)
@app.post('/api/logout')
def logout(authorization:str=Header(...),u=Depends(get_user)):
    with engine.begin() as c: c.execute(sessions.delete().where(sessions.c.token_hash==token_hash(authorization[7:])))
    return {'message':'Sesión cerrada.'}
def public_query(): return select(products,users.c.name.label('producer_name'),users.c.demo.label('demo')).join(users,users.c.id==products.c.producer_id)
@app.get('/api/products')
def catalog(q:str='',category:str='',municipality:str=''):
    query=public_query().where(products.c.available==True,products.c.retired==False)
    if q.strip(): query=query.where(func.lower(products.c.name).contains(q.strip().lower(),autoescape=True))
    if category: query=query.where(products.c.category==category)
    if municipality: query=query.where(products.c.municipality==municipality)
    with engine.connect() as c: return [dict(x) for x in c.execute(query.order_by(products.c.id.desc())).mappings()]
@app.get('/api/products/{id}')
def detail(id:int):
    with engine.connect() as c:
        p=c.execute(public_query().where(products.c.id==id,products.c.retired==False)).mappings().first()
        if not p: fail(404,'Esta publicación fue retirada o no existe.')
        return dict(p)
@app.get('/api/my/products')
def mine(u=Depends(get_user)):
    role(u,'productor')
    with engine.connect() as c: return [dict(x) for x in c.execute(public_query().where(products.c.producer_id==u['id'],products.c.retired==False).order_by(products.c.id.desc())).mappings()]
async def product_values(name,description,category,municipality,price,unit,available,image):
    if not name.strip() or len(name)>100 or not description.strip() or len(description)>2000: fail(422,'Completa nombre y descripción (máximo 100 y 2000 caracteres).')
    if category not in CATEGORIES or municipality not in MUNICIPALITIES or unit not in UNITS: fail(422,'Selecciona categoría, municipio y unidad válidos.')
    if not price.is_finite() or price<=0 or price>Decimal('999999999999.99') or price!=price.quantize(Decimal('.01')): fail(422,'Precio positivo con máximo dos decimales.')
    out=dict(name=name.strip(),description=description.strip(),category=category,municipality=municipality,price=price,unit=unit,available=available,updated_at=now())
    if image and image.filename:
        data=await image.read(2*1024*1024+1)
        if len(data)>2*1024*1024: fail(422,'La fotografía debe pesar máximo 2 MB.')
        try:
            with Image.open(io.BytesIO(data)) as pic:
                fmt=pic.format; pic.verify()
            if fmt not in ('JPEG','PNG'): raise ValueError()
        except Exception: fail(422,'La fotografía debe ser un JPG o PNG válido.')
        out['image']='data:image/'+('jpeg' if fmt=='JPEG' else 'png')+';base64,'+base64.b64encode(data).decode()
    return out
@app.post('/api/products',status_code=201)
async def publish(name:str=Form(...),description:str=Form(...),category:str=Form(...),municipality:str=Form(...),price:Decimal=Form(...),unit:str=Form(...),available:bool=Form(True),image:UploadFile|None=File(None),u=Depends(get_user)):
    role(u,'productor'); v=await product_values(name,description,category,municipality,price,unit,available,image)
    if 'image' not in v: fail(422,'Adjunta una fotografía JPG o PNG.')
    with engine.begin() as c: id=c.execute(insert(products).values(**v,producer_id=u['id'],retired=False,version=1).returning(products.c.id)).scalar_one()
    return {'id':id,'message':'Producto publicado.'}
@app.put('/api/products/{id}')
async def edit(id:int,name:str=Form(...),description:str=Form(...),category:str=Form(...),municipality:str=Form(...),price:Decimal=Form(...),unit:str=Form(...),available:bool=Form(True),image:UploadFile|None=File(None),u=Depends(get_user)):
    role(u,'productor'); v=await product_values(name,description,category,municipality,price,unit,available,image)
    with engine.begin() as c:
        result=c.execute(update(products).where(products.c.id==id,products.c.producer_id==u['id'],products.c.retired==False).values(**v,version=products.c.version+1))
        if not result.rowcount: fail(403,'No puedes modificar esta publicación.')
    return {'message':'Cambios guardados.'}
@app.delete('/api/products/{id}')
def retire(id:int,u=Depends(get_user)):
    role(u,'productor')
    with engine.begin() as c:
        r=c.execute(update(products).where(products.c.id==id,products.c.producer_id==u['id'],products.c.retired==False).values(retired=True,available=False,version=products.c.version+1,updated_at=now()))
        if not r.rowcount: fail(403,'No puedes retirar esta publicación.')
    return {'message':'Publicación retirada; se conserva el historial.'}
class Purchase(BaseModel):
    product_id:int; quantity:Decimal=Field(gt=0,max_digits=14,decimal_places=3); note:str=Field(default='',max_length=500); version:int; request_key:uuid.UUID
@app.post('/api/requests',status_code=201)
def purchase(x:Purchase,u=Depends(get_user)):
    role(u,'consumidor'); key=str(x.request_key)
    def existing(c): return c.execute(select(requests).where(requests.c.consumer_id==u['id'],requests.c.request_key==key)).mappings().first()
    def validate_existing(old):
        if old['product_id']!=x.product_id or old['quantity']!=x.quantity or old['note']!=x.note: fail(409,'La clave de confirmación ya corresponde a otra solicitud.')
        return dict(old)
    try:
        with engine.begin() as c:
            # SQLite lacks SELECT FOR UPDATE; acquire the write reservation before reading.
            if engine.dialect.name=="sqlite": c.exec_driver_sql("BEGIN IMMEDIATE")
            old=existing(c)
            if old: return validate_existing(old)
            p=get_product(c,x.product_id,True)
            if p['retired'] or not p['available']: fail(409,'El producto ya no está disponible.')
            if p['version']!=x.version: fail(409,'La publicación cambió. Revisa los datos actualizados antes de confirmar.')
            id=str(uuid.uuid4()); v=dict(id=id,consumer_id=u['id'],producer_id=p['producer_id'],product_id=p['id'],product_name=p['name'],quantity=x.quantity,unit=p['unit'],price=p['price'],note=x.note,status='Pendiente',created_at=now(),request_key=key)
            c.execute(insert(requests).values(**v)); return v
    except IntegrityError:
        with engine.connect() as c:
            old=existing(c)
            if old: return validate_existing(old)
        fail(409,'No se pudo registrar; vuelve a intentar.')
@app.get('/api/my/requests')
def list_requests(u=Depends(get_user)):
    other=users.alias('other'); col=requests.c.consumer_id if u['role']=='consumidor' else requests.c.producer_id; opposite=requests.c.producer_id if u['role']=='consumidor' else requests.c.consumer_id
    with engine.connect() as c: return [dict(x) for x in c.execute(select(requests,other.c.name.label('other_name'),other.c.phone.label('other_phone'),other.c.demo.label('other_demo')).join(other,other.c.id==opposite).where(col==u['id']).order_by(requests.c.created_at.desc())).mappings()]
class Decision(BaseModel): status:str
@app.patch('/api/requests/{id}')
def respond(id:str,x:Decision,u=Depends(get_user)):
    role(u,'productor')
    if x.status not in ['Aceptada','Rechazada']: fail(422,'Selecciona Aceptada o Rechazada.')
    with engine.begin() as c:
        r=c.execute(update(requests).where(requests.c.id==id,requests.c.producer_id==u['id'],requests.c.status=='Pendiente').values(status=x.status,answered_at=now()))
        if not r.rowcount: fail(409,'Solicitud no disponible para responder o ya atendida.')
    return {'message':'Solicitud '+x.status.lower()+'.'}
@app.exception_handler(422)
async def validation(request,exc): return JSONResponse(status_code=422,content={'detail':'Revisa los campos obligatorios y sus formatos.'})
if (ROOT/'frontend').exists():
    app.mount('/assets',StaticFiles(directory=ROOT/'frontend/assets'),name='assets')
    app.mount('/vendor',StaticFiles(directory=ROOT/'frontend/vendor'),name='vendor')
    @app.get('/')
    def index(): return FileResponse(ROOT/'frontend/index.html')
    @app.get('/app.js')
    def js(): return FileResponse(ROOT/'frontend/app.js',media_type='application/javascript')
    @app.get('/styles.css')
    def css(): return FileResponse(ROOT/'frontend/styles.css',media_type='text/css')
