"""Prueba reproducible RNF02 y RNF06. BD desechable, servidor HTTP real.
No ejecutar contra la base de datos del piloto. Por defecto 20 clientes, 500 ofertas, 300 s.
"""
import argparse, concurrent.futures, json, os, pathlib, platform, statistics, subprocess, sys, tempfile, threading, time, uuid
import httpx
ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'docs/evidencias'; OUT.mkdir(parents=True,exist_ok=True)
p=argparse.ArgumentParser();p.add_argument('--seconds',type=int,default=300);p.add_argument('--clients',type=int,default=20);p.add_argument('--products',type=int,default=500);p.add_argument('--port',type=int,default=8772);p.add_argument('--out');args=p.parse_args()
if args.seconds<1 or args.clients<2 or args.products<2: p.error('Parámetros inválidos')
with tempfile.TemporaryDirectory() as tmp:
    os.environ['DATABASE_URL']=os.getenv('TEST_DATABASE_URL') or 'sqlite:///'+tmp+'/load.db';os.environ['SEED_DEMO']='1'
    sys.path.insert(0,str(ROOT));from backend import main as m
    if os.getenv('TEST_DATABASE_URL'):
        assert os.getenv('ALLOW_DISPOSABLE_DB')=='1' and m.engine.url.database=='agrimarket_test', 'Usa exclusivamente la BD desechable agrimarket_test.'
        m.md.drop_all(m.engine)
    m.md.create_all(m.engine);m.seed()
    with m.engine.begin() as db:
        owner=db.execute(m.select(m.users.c.id).where(m.users.c.phone=='3000000001')).scalar_one()
        db.execute(m.insert(m.products),[dict(producer_id=owner,name=f'Producto técnico {i:04}',description='Dato sintético para rendimiento',category='Hortalizas',municipality='Barranquilla',price=2000,unit='kg',image='/assets/tomate.jpg',available=True,retired=False,version=1,updated_at=m.now()) for i in range(args.products-2)])
    url=f'http://127.0.0.1:{args.port}';log=pathlib.Path(tmp)/'server.log'
    with log.open('w') as logs:
        server=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port',str(args.port),'--no-access-log'],cwd=ROOT,env=os.environ.copy(),stdout=logs,stderr=logs)
        try:
            with httpx.Client(base_url=url,timeout=15,trust_env=False) as c:
                for _ in range(100):
                    try:
                        if c.get('/api/health').status_code==200: break
                    except httpx.HTTPError: pass
                    time.sleep(.1)
                else: raise RuntimeError(log.read_text())
                def login(phone):
                    r=c.post('/api/login',json={'phone':phone,'password':'Demo2026!'});r.raise_for_status();return {'Authorization':'Bearer '+r.json()['token']}
                consumer=login('3000000002');producer=login('3000000001');products=c.get('/api/products').json();assert len(products)==args.products
                tomato=next(v for v in products if v['name']=='Tomate fresco');body={'product_id':tomato['id'],'version':tomato['version'],'quantity':2,'note':'Concurrencia técnica','request_key':str(uuid.uuid4())}
            barrier=threading.Barrier(args.clients)
            def confirm(_):
                with httpx.Client(base_url=url,timeout=20,trust_env=False) as c:
                    barrier.wait();r=c.post('/api/requests',headers=consumer,json=body);return (r.status_code,r.json().get('id'))
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.clients) as ex: confirmations=list(ex.map(confirm,range(args.clients)))
            ids={x[1] for x in confirmations}; assert len(ids)==1 and None not in ids and all(x[0]==201 for x in confirmations),confirmations
            rid=next(iter(ids)); barrier=threading.Barrier(args.clients)
            def respond(i):
                with httpx.Client(base_url=url,timeout=20,trust_env=False) as c:
                    barrier.wait();r=c.patch('/api/requests/'+rid,headers=producer,json={'status':'Aceptada' if i%2 else 'Rechazada'});return r.status_code
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.clients) as ex: decisions=list(ex.map(respond,range(args.clients)))
            assert decisions.count(200)==1 and decisions.count(409)==args.clients-1,decisions
            with httpx.Client(base_url=url,timeout=15,trust_env=False) as c:
                req=c.get('/api/my/requests',headers=consumer).json();assert len(req)==1 and req[0]['id']==rid
            print('PASS confirmación concurrente única y transición única',flush=True)
            # A workload with independent clients/tokens; 50% catálogo público, 50% lectura de solicitudes privadas.
            with httpx.Client(base_url=url,timeout=20,trust_env=False) as c:
                tokens=[]
                for i in range(args.clients):
                    phone=f'399000{i:04}'
                    r=c.post('/api/register',json={'phone':phone,'name':f'Usuario de carga {i:02}','password':'Carga2026!','role':'consumidor','municipality':'Neiva'});r.raise_for_status()
                    r=c.post('/api/login',json={'phone':phone,'password':'Carga2026!'});r.raise_for_status();tokens.append({'Authorization':'Bearer '+r.json()['token']})
            barrier=threading.Barrier(args.clients);start=time.monotonic()+.3;end=start+args.seconds
            def worker(i):
                stats={'catalogo':[],'solicitudes':[]};errors=[]
                with httpx.Client(base_url=url,timeout=10,trust_env=False) as c:
                    barrier.wait();time.sleep(max(0,start-time.monotonic()));n=i
                    while time.monotonic()<end:
                        kind='catalogo' if n%2==0 else 'solicitudes';path='/api/products' if kind=='catalogo' else '/api/my/requests';t=time.monotonic()
                        try:
                            r=c.get(path,headers=tokens[i]);r.raise_for_status();r.json();stats[kind].append((time.monotonic()-t)*1000)
                        except Exception as e: errors.append(f'{kind}: {str(e)[:160]}')
                        n+=1
                return stats,errors
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.clients) as ex: result=list(ex.map(worker,range(args.clients)))
            def summarize(vals):
                vals=sorted(vals);return {'count':len(vals),'p95_ms':round(vals[max(0,__import__('math').ceil(len(vals)*.95)-1)],2),'median_ms':round(statistics.median(vals),2),'max_ms':round(vals[-1],2)} if vals else {'count':0,'p95_ms':None}
            summary={kind:summarize([v for s,_ in result for v in s[kind]]) for kind in ('catalogo','solicitudes')};errors=[e for _,es in result for e in es]
            data={'database':m.engine.dialect.name,'python':platform.python_version(),'machine':platform.machine(),'clients':args.clients,'products':args.products,'seconds_requested':args.seconds,'seconds_elapsed':round(time.monotonic()-start,2),'workload':'20 sesiones independientes; GET catálogo completo y GET solicitudes propias (lectura), sin uploads/WhatsApp; HTTP real en localhost, 1 worker; incluye decodificación JSON','integrity':{'parallel_confirmations':len(confirmations),'unique_request_ids':len(ids),'parallel_responses':len(decisions),'accepted_responses':decisions.count(200),'blocked_responses':decisions.count(409)},'metrics':summary,'error_count':len(errors),'errors':errors[:20],'p95_target_ms':2000,'target_pass':not errors and all(v['count']>0 and v['p95_ms']<=2000 for v in summary.values()),'rnf02_full_duration':args.seconds>=300 and args.clients==20 and args.products==500}
            out=pathlib.Path(args.out) if args.out else OUT/f'load-{m.engine.dialect.name}-results.json';out.write_text(json.dumps(data,ensure_ascii=False,indent=2));print(json.dumps(data,ensure_ascii=False,indent=2),flush=True)
            assert data['target_pass'],'La meta no fue cumplida; revisar resultados.'
        finally:
            server.terminate();server.wait(timeout=15)
