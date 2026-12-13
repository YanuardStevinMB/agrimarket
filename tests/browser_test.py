"""E2E Chromium: start server first, use a fresh demo database."""
import os, pathlib, json, time, base64, httpx, mimetypes, shutil
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'docs/evidencias'; OUT.mkdir(parents=True,exist_ok=True)
URL=os.getenv('TEST_URL','http://127.0.0.1:8765')
checks=[]
def passed(name): checks.append(name); print('PASS',name,flush=True)
with sync_playwright() as w:
    engine=os.getenv('TEST_BROWSER','chromium')
    browser=(w.firefox.launch(headless=True) if engine=='firefox' else w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox']))
    p=browser.new_page(viewport={'width':1366,'height':900},device_scale_factor=1)
    errors=[];p.on('pageerror',lambda e:(errors.append(str(e)),print('JS ERROR',e,flush=True)));p.set_default_timeout(6000)
    if os.getenv('IN_PROCESS')=='1':
        # Browser harness: the container disallows direct localhost navigation.
        # The browser executes the unmodified UI; Python bridges fetch to the real HTTP API.
        def bridge(source, path, method, headers, body):
            kwargs={'headers':headers}
            if body and body.get('kind')=='form':
                kwargs['data']={x['key']:x['value'] for x in body['items'] if not x.get('file')}
                kwargs['files']={x['key']:(x['name'],base64.b64decode(x['value']),x['type']) for x in body['items'] if x.get('file') and x['name']}
                kwargs['headers'].pop('Content-Type',None)
            elif body: kwargs['content']=body['value']
            r=httpx.request(method,URL+path,timeout=30,**kwargs)
            data=r.json()
            def assets(x):
                if isinstance(x,list): return [assets(y) for y in x]
                if isinstance(x,dict):
                    for k,v in x.items():
                        if k=='image' and isinstance(v,str) and v.startswith('/assets/'):
                            f=ROOT/'frontend'/v.lstrip('/');x[k]='data:'+str(mimetypes.guess_type(f)[0])+';base64,'+base64.b64encode(f.read_bytes()).decode()
                        else:x[k]=assets(v)
                return x
            return {'status':r.status_code,'data':assets(data)}
        p.expose_binding('apiBridge',bridge)
        p.set_content('<html lang="es"><head><meta name="viewport" content="width=device-width, initial-scale=1"></head><body><div id="root"></div></body></html>')
        p.add_style_tag(path=str(ROOT/'frontend/styles.css'))
        p.evaluate("""() => {const m=new Map();Object.defineProperty(window,'sessionStorage',{value:{getItem:k=>m.get(k)||null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)}});window.fetch=async(path,o={})=>{let body=null;if(o.body instanceof FormData){let items=[];for(const [key,value] of o.body.entries()){if(value instanceof File){const a=new Uint8Array(await value.arrayBuffer());let b='';for(let i=0;i<a.length;i+=8192)b+=String.fromCharCode(...a.slice(i,i+8192));items.push({key,file:true,name:value.name,type:value.type,value:btoa(b)})}else items.push({key,value});}body={kind:'form',items}}else if(o.body)body={kind:'raw',value:o.body};const r=await window.apiBridge(path,o.method||'GET',o.headers||{},body);return {ok:r.status>=200&&r.status<300,status:r.status,json:async()=>r.data}}; }""")
        p.add_script_tag(path=str(ROOT/'frontend/vendor/react.js'));p.add_script_tag(path=str(ROOT/'frontend/vendor/react-dom.js'));p.add_script_tag(path=str(ROOT/'frontend/app.js'))
        # Home hero references a local static asset; embed its unchanged bytes in the harness.
        p.evaluate("""data=>{const o=new MutationObserver(()=>{document.querySelectorAll('img[src="/assets/tomate.jpg"]').forEach(i=>i.src=data)});o.observe(document.body,{childList:true,subtree:true});document.querySelectorAll('img[src="/assets/tomate.jpg"]').forEach(i=>i.src=data)}""",'data:image/jpeg;base64,'+base64.b64encode((ROOT/'frontend/assets/tomate.jpg').read_bytes()).decode())
    else: p.goto(URL)
    def responsive(name):
        for width in (360,768,1366):
            p.set_viewport_size({'width':width,'height':900});p.wait_for_timeout(60)
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(name,width)
            passed(f'{name}: sin desbordamiento a {width}px')
    p.get_by_role('heading',name='Productos agrícolas locales, más cerca de ti.').wait_for();responsive('Inicio');p.screenshot(path=str(OUT/'01-inicio.png'),full_page=True)
    p.get_by_role('button',name='Explorar catálogo →').click();p.get_by_text('Tomate fresco',exact=True).wait_for();p.screenshot(path=str(OUT/'02-catalogo.png'),full_page=True)
    for width in [360,768,1366]:
        p.set_viewport_size({'width':width,'height':900});p.wait_for_timeout(100);assert p.evaluate('document.documentElement.scrollWidth <= innerWidth');passed(f'Catálogo sin desbordamiento a {width}px')
        if width==360:p.screenshot(path=str(OUT/'03-catalogo-movil.png'),full_page=True)
    p.get_by_label('Nombre del producto').fill('Tomate');p.get_by_label('Categoría').select_option('Hortalizas');p.get_by_label('Municipio').select_option('Barranquilla');p.get_by_role('button',name='Buscar',exact=True).click();p.get_by_text('1 producto disponible').wait_for();passed('Filtros combinados')
    p.get_by_role('button',name='Ver producto →').click();p.get_by_role('heading',name='Tomate fresco').wait_for();responsive('Detalle');p.screenshot(path=str(OUT/'04-detalle.png'),full_page=True)
    p.get_by_role('button',name='Solicitar producto →').click();p.get_by_label('Teléfono celular').wait_for();responsive('Login contextual');p.get_by_label('Teléfono celular').fill('3000000002');p.get_by_label('Contraseña').fill('Demo2026!');p.get_by_role('button',name='Ingresar',exact=True).click();p.get_by_role('heading',name='Solicitar producto').wait_for();passed('Login contextual y retorno al producto');responsive('Solicitud')
    p.get_by_label('Cantidad (kg)').fill('3');p.get_by_label('Nota opcional').fill('Prueba técnica E2E');p.get_by_role('button',name='Revisar resumen →').click();p.get_by_role('heading',name='Resumen de solicitud').wait_for();responsive('Resumen');p.screenshot(path=str(OUT/'05-resumen.png'),full_page=True)
    p.get_by_role('button',name='Confirmar solicitud').click();p.get_by_text('Solicitud enviada. Referencia:',exact=False).wait_for();p.get_by_text('Prueba técnica E2E').first.wait_for();ref=p.locator('.notice[role=status]').inner_text().split('Referencia: ')[1];passed('Solicitud persistida y referencia emitida');responsive('Seguimiento');p.screenshot(path=str(OUT/'06-seguimiento.png'),full_page=True)
    p.get_by_role('button',name='Cerrar sesión').click();p.get_by_text('Sesión cerrada.',exact=True).wait_for();p.get_by_role('button',name='Iniciar sesión',exact=True).click();p.get_by_label('Teléfono celular').fill('3000000001');p.get_by_label('Contraseña').fill('Demo2026!');p.get_by_role('button',name='Ingresar',exact=True).click();p.get_by_role('heading',name='Panel del productor').wait_for();responsive('Panel productor');p.screenshot(path=str(OUT/'07-panel.png'),full_page=True)
    p.get_by_role('button',name='Solicitudes recibidas',exact=True).click();card=p.locator('article.request').filter(has_text=ref);card.wait_for();responsive('Solicitudes recibidas');p.screenshot(path=str(OUT/'08-solicitudes-recibidas.png'),full_page=True);card.get_by_role('button',name='Aceptar',exact=True).click();p.get_by_role('dialog').wait_for();assert p.locator('#modal-cancel').evaluate('(el)=>el===document.activeElement');p.keyboard.press('Escape');assert card.get_by_role('button',name='Aceptar',exact=True).evaluate('(el)=>el===document.activeElement');passed('Diálogo: foco inicial, Escape y retorno del foco');card.get_by_role('button',name='Aceptar',exact=True).click();p.get_by_role('dialog').get_by_role('button',name='Confirmar',exact=True).click();card.get_by_text('Aceptada',exact=True).wait_for();assert card.get_by_role('button',name='Aceptar',exact=True).count()==0;passed('Productor acepta; respuesta definitiva')
    p.get_by_role('button',name='Mis productos',exact=True).click();p.get_by_role('button',name='＋ Publicar producto').click();p.get_by_label('Fotografía del producto',exact=False).set_input_files(str(ROOT/'frontend/assets/tomate.jpg'));p.get_by_label('Nombre del producto').fill('Tomate E2E');p.get_by_label('Categoría').select_option('Hortalizas');p.get_by_label('Precio en pesos (COP)').fill('2500');p.get_by_label('Unidad de venta').select_option('kg');p.get_by_label('Descripción y estado aparente').fill('Prueba técnica de publicación.');responsive('Publicación');p.screenshot(path=str(OUT/'09-publicar.png'),full_page=True);p.get_by_role('button',name='Publicar producto',exact=True).click();p.get_by_role('heading',name='Tomate E2E').wait_for();passed('Publicación real con imagen');product=p.locator('article.card').filter(has_text='Tomate E2E');product.get_by_role('button',name='Editar').click();p.get_by_label('Precio en pesos (COP)').fill('2700');p.get_by_role('button',name='Guardar cambios').click();p.get_by_role('heading',name='Tomate E2E').wait_for();passed('Edición de publicación');p.locator('article.card').filter(has_text='Tomate E2E').get_by_role('button',name='Retirar').click();p.get_by_role('dialog').get_by_role('button',name='Confirmar',exact=True).click();p.get_by_text('Publicación retirada.',exact=True).wait_for();assert p.get_by_role('heading',name='Tomate E2E').count()==0;passed('Retiro de publicación')
    p.get_by_role('button',name='Cerrar sesión').click();p.get_by_text('Sesión cerrada.',exact=True).wait_for();p.get_by_role('button',name='Iniciar sesión',exact=True).click();p.get_by_label('Teléfono celular').fill('3000000002');p.get_by_label('Contraseña').fill('Demo2026!');p.get_by_role('button',name='Ingresar',exact=True).click();p.get_by_role('button',name='Mis solicitudes',exact=True).click();p.locator('article.request').filter(has_text=ref).get_by_text('Aceptada',exact=True).wait_for();p.screenshot(path=str(OUT/'10-aceptada.png'),full_page=True);passed('Consumidor consulta estado aceptado tras nueva sesión');assert not errors,errors;passed('Sin excepciones JavaScript en el recorrido')
    version=browser.version;browser.close()
(OUT/('browser-'+engine+'-results.json')).write_text(json.dumps({'browser':engine+' '+version,'transport':'Puente de pruebas HTTP local' if os.getenv('IN_PROCESS')=='1' else 'Navegación directa','checks':checks,'count':len(checks),'note':'Pruebas automatizadas; no son sesiones con usuarios.'},ensure_ascii=False,indent=2))
