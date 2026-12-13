"""Launch a disposable API and run a real browser; no demo/pilot DB is touched."""
import os,pathlib,subprocess,sys,tempfile,time,httpx
root=pathlib.Path(__file__).resolve().parent.parent
browser=sys.argv[1] if len(sys.argv)>1 else 'chromium'
assert browser in ('chromium','firefox')
with tempfile.TemporaryDirectory() as d:
    env={**os.environ,'DATABASE_URL':'sqlite:///'+str(pathlib.Path(d)/'test.db'),'SEED_DEMO':'1','TEST_BROWSER':browser,'TEST_URL':'http://127.0.0.1:8765'}
    with open(pathlib.Path(d)/'server.log','w') as log:
        p=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8765'],cwd=root,env=env,stdout=log,stderr=log)
        try:
            for i in range(80):
                try:
                    if httpx.get(env['TEST_URL']+'/api/health',timeout=2).status_code==200: break
                except httpx.HTTPError: pass
                time.sleep(.2)
            else: raise RuntimeError('No inició la API')
            subprocess.run([sys.executable,'tests/browser_test.py'],cwd=root,env=env,check=True)
        finally:
            p.terminate();p.wait(timeout=15)
