"""Pruebas de integración con BD temporal; no alteran los datos del piloto."""
import os,sys,tempfile,pathlib,uuid,json
from fastapi.testclient import TestClient
ROOT=pathlib.Path(__file__).resolve().parent.parent
checks=[]
def check(label,cond):
    assert cond,label
    checks.append(label);print('PASS',label)
with tempfile.TemporaryDirectory() as tmp:
    os.environ['DATABASE_URL']=os.environ.get('TEST_DATABASE_URL') or 'sqlite:///'+tmp+'/test.db';os.environ['SEED_DEMO']='1';sys.path.insert(0,str(ROOT/'backend'))
    import main
    if os.getenv('TEST_DATABASE_URL'):
        # Only a disposable database may be used: never drop application data.
        assert os.getenv('ALLOW_DISPOSABLE_DB')=='1' and main.engine.url.database=='agrimarket_test'
        main.md.drop_all(main.engine)
    with TestClient(main.app) as c:
        def auth(phone):
            r=c.post('/api/login',json={'phone':phone,'password':'Demo2026!'});assert r.status_code==200,r.text;return {'Authorization':'Bearer '+r.json()['token']}
        a,b,d=map(auth,['3000000001','3000000002','3000000003'])
        check('RF04 visitante no puede consultar recursos privados',c.get('/api/my/requests').status_code==401)
        check('RF04 credenciales incorrectas',c.post('/api/login',json={'phone':'3000000002','password':'incorrecta'}).status_code==401)
        new={'name':'Prueba de registro','phone':'+57 300 000 0010','password':'Demo2026!','role':'consumidor','municipality':'Neiva'}
        check('RF01 registro real',c.post('/api/register',json=new).status_code==201)
        check('RF01 duplicado normalizado',c.post('/api/register',json={**new,'phone':'3000000010'}).status_code==409)
        with main.engine.connect() as db:
            u=db.execute(main.select(main.users).where(main.users.c.phone=='3000000010')).mappings().first()
            check('RNF03 hash Argon2 con sal',u['password_hash'].startswith('$argon2') and u['password_hash']!=new['password'])
        p=c.get('/api/products?q=Tomate&category=Hortalizas&municipality=Barranquilla').json()[0];pid=p['id']
        check('RF03 RF06 filtro combinado',p['name']=='Tomate fresco' and len(c.get('/api/products?q=Tomate&category=Tubérculos').json())==0)
        check('RF07 ficha pública',c.get('/api/products/'+str(pid)).json()['unit']=='kg')
        data={'name':'Plátano prueba','description':'Producto de prueba técnica','category':'Frutas','municipality':'Neiva','price':'1500','unit':'kg','available':'true'}
        photo=(ROOT/'frontend/assets/tomate.jpg').read_bytes()
        def publish(h,data=data,photo=photo):return c.post('/api/products',headers=h,data=data,files={'image':('photo.jpg',photo,'image/jpeg')})
        check('RF02 consumidor no publica',publish(b).status_code==403)
        check('RF05 rechaza formato inválido',publish(a,photo=b'not an image').status_code==422)
        check('RF05 rechaza foto mayor a 2MB',publish(a,photo=b'x'*(2*1024*1024+1)).status_code==422)
        check('RF05 rechaza precio negativo',publish(a,{**data,'price':'-1'}).status_code==422)
        r=publish(a);check('RF02 RF05 publica con foto válida',r.status_code==201);newid=r.json()['id']
        check('RN01 tercero no modifica',c.put('/api/products/'+str(newid),headers=d,data=data).status_code==403)
        check('RN01 tercero no retira',c.delete('/api/products/'+str(newid),headers=d).status_code==403)
        key=str(uuid.uuid4());x={'product_id':pid,'quantity':'2','note':'Integración','version':p['version'],'request_key':key}
        check('RF08 rechaza cantidad cero',c.post('/api/requests',headers=b,json={**x,'quantity':0}).status_code==422)
        check('RF08 productor no solicita',c.post('/api/requests',headers=a,json=x).status_code==403)
        first=c.post('/api/requests',headers=b,json=x);check('RF08 solicitud pendiente',first.status_code==201 and first.json()['status']=='Pendiente');ref=first.json()['id']
        duplicate=c.post('/api/requests',headers=b,json=x);check('RNF06 idempotencia',duplicate.json()['id']==ref and len(c.get('/api/my/requests',headers=b).json())==1)
        check('RNF06 clave no reutilizable para otra cantidad',c.post('/api/requests',headers=b,json={**x,'quantity':3}).status_code==409)
        check('RF09 otro productor no visualiza solicitud',not c.get('/api/my/requests',headers=d).json())
        check('RF09 tercero no responde',c.patch('/api/requests/'+ref,headers=d,json={'status':'Aceptada'}).status_code==409)
        check('RF09 productor acepta',c.patch('/api/requests/'+ref,headers=a,json={'status':'Aceptada'}).status_code==200)
        check('RN04 segunda respuesta bloqueada',c.patch('/api/requests/'+ref,headers=a,json={'status':'Rechazada'}).status_code==409)
        check('RF10 consumidor ve aceptación',c.get('/api/my/requests',headers=b).json()[0]['status']=='Aceptada')
        c.put('/api/products/'+str(pid),headers=a,data={**data,'name':'Tomate modificado','price':'5000'})
        check('HU08 cambio de versión exige revisión',c.post('/api/requests',headers=b,json={**x,'request_key':str(uuid.uuid4())}).status_code==409)
        check('RN05 conserva precio y nombre históricos',c.get('/api/my/requests',headers=b).json()[0]['product_name']=='Tomate fresco' and float(c.get('/api/my/requests',headers=b).json()[0]['price'])==2000)
        check('RN06 retiro permitido',c.delete('/api/products/'+str(pid),headers=a).status_code==200)
        check('RN03 retirada bloquea solicitud',c.post('/api/requests',headers=b,json={**x,'request_key':str(uuid.uuid4())}).status_code==409)
        check('RN06 historial tras retiro',len(c.get('/api/my/requests',headers=b).json())==1)
        other=auth('3000000010');check('RF10 consumidor ajeno no consulta solicitudes',not c.get('/api/my/requests',headers=other).json())
        # rechazo sobre otra solicitud
        np=c.get('/api/products/'+str(newid)).json();rr=c.post('/api/requests',headers=b,json={**x,'product_id':newid,'version':np['version'],'request_key':str(uuid.uuid4())}).json()
        check('RF09 rechazo válido',c.patch('/api/requests/'+rr['id'],headers=a,json={'status':'Rechazada'}).status_code==200)
        check('RF11 datos de contacto y demo',all('other_phone' in v and 'other_demo' in v for v in c.get('/api/my/requests',headers=b).json()))
        check('RF04 cierre revoca token',c.post('/api/logout',headers=b).status_code==200 and c.get('/api/me',headers=b).status_code==401)
    with TestClient(main.app) as c:
        b=auth('3000000002');check('Persistencia tras reinicio del ciclo de aplicación',len(c.get('/api/my/requests',headers=b).json())==2)
    main.engine.dispose()  # Windows: libera el archivo SQLite antes de borrar la carpeta temporal.
(ROOT/'docs/evidencias/api-results.json').write_text(json.dumps({'database':main.engine.dialect.name+' (BD desechable)','checks':checks,'count':len(checks)},ensure_ascii=False,indent=2))
