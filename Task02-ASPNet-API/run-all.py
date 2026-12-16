#!/usr/bin/env python3
"""Build and exercise real ASP.NET HTTP endpoints, locally only."""
import csv
import datetime as dt
import json
import os
from pathlib import Path
import socket
import subprocess
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
E = ROOT / 'Evidence'
O = ROOT / 'Output'
W = ROOT / 'Working'
for folder in (E, O, W):
    folder.mkdir(exist_ok=True)
for path in [E/'validation-results.csv', E/'http-evidence.json', E/'api-test-log.txt', O/'initial-orders.json', O/'final-orders.json']:
    if path.exists():
        path.unlink()

# Original CSV is authoritative. Task 01 output must agree, if present.
original = ROOT/'Inputs/practice-data.csv'
(W/'practice-data-working.csv').write_bytes(original.read_bytes())
with (W/'practice-data-working.csv').open(newline='') as f:
    expected = list(csv.DictReader(f))
for order in expected:
    order['total'] = int(order['total'])  # supplied fixture totals are integral
assert len(expected) == 24 and expected == json.loads((ROOT/'Inputs/mock-input.json').read_text())
prior = ROOT.parent/'Task01-OrderService/Output/validated-orders.json'
if prior.is_file():
    baseline = json.loads(prior.read_text())
    assert baseline == expected, 'Task 01 output differs from supplied Task 02 CSV; inspect before proceeding.'
    (W/'baseline-orders.json').write_bytes(prior.read_bytes())
    source = 'Actual Task 01 validated-orders.json (verified against supplied CSV and mock JSON)'
else:
    baseline = expected
    (W/'baseline-orders.json').write_text(json.dumps(baseline, indent=2)+'\n')
    source = 'Fallback: reconstructed baseline from supplied CSV, matched mock JSON'
(W/'baseline-source.txt').write_text(source+'\n')
print(source, flush=True)

build = subprocess.run(['dotnet','build','OrderService.Api.csproj','--nologo'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
(E/'build-log.txt').write_text(build.stdout)
print(build.stdout, end='', flush=True)
if build.returncode:
    raise SystemExit(build.returncode)

# Pick a free loopback port, then start the built API (no external network).
with socket.socket() as s:
    s.bind(('127.0.0.1',0))
    port = s.getsockname()[1]
base = f'http://127.0.0.1:{port}'
rows, evidence = [], []
lines = ['SWYNEX Task 02 | Actual ASP.NET HTTP validation | synthetic inputs only',
         'UTC: '+dt.datetime.now(dt.timezone.utc).isoformat(), 'Baseline: '+source, 'Local API: '+base]

def request(method, path, payload=None, raw=None, content_type='application/json'):
    data = raw if raw is not None else (json.dumps(payload).encode() if payload is not None else None)
    headers = {'Content-Type':content_type} if data is not None else {}
    req = Request(base+path, data=data, headers=headers, method=method)
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        body = response.read().decode('utf-8')
        try: parsed = json.loads(body) if body else None
        except ValueError: parsed = body
        return {'status':response.code,'body':parsed,'location':response.headers.get('Location')}

def check(tid, name, method, path, status, detail, predicate=lambda r: True, **kwargs):
    result = request(method, path, **kwargs)
    ok = result['status'] == status and bool(predicate(result))
    body = result['body']
    observed = f"HTTP {result['status']}; " + (f'{len(body)} records' if isinstance(body,list) else (json.dumps(body,ensure_ascii=False) if body is not None else 'empty body'))
    if len(observed)>260: observed=observed[:257]+'...'
    expected_text = f'HTTP {status}; {detail}'
    rows.append([tid,name,expected_text,observed,'PASS' if ok else 'FAIL',f'Evidence/http-evidence.json ({tid})'])
    evidence.append({'test_id':tid,'case':name,'request':{'method':method,'path':path,'body':kwargs.get('payload', kwargs.get('raw',b'').decode() if 'raw' in kwargs else None)},'expected':expected_text,'response':result,'passed':ok})
    line=f'{tid} | {"PASS" if ok else "FAIL"} | {name} | expected {status}, observed {result["status"]}'
    lines.append(line); print(line,flush=True)
    return result

def error_contains(r, text):
    return text in json.dumps(r['body'])

with (E/'api-server-log.txt').open('w') as serverlog:
    proc = subprocess.Popen(['dotnet',str(ROOT/'bin/Debug/net10.0/OrderService.Api.dll'),'--urls',base],cwd=ROOT,stdout=serverlog,stderr=subprocess.STDOUT, env={**os.environ,'ASPNETCORE_ENVIRONMENT':'Production'})
    try:
        for attempt in range(100):
            if proc.poll() is not None:
                raise RuntimeError('API stopped before readiness; inspect Evidence/api-server-log.txt')
            try:
                if request('GET','/health')['status']==200: break
            except (URLError,OSError): pass
            time.sleep(.2)
        else: raise RuntimeError('API did not start; inspect Evidence/api-server-log.txt')
        print('API ready: '+base,flush=True)
        lines.append('API ready; executing requests')
        route='/api/orders'
        first=baseline[0]
        sample={'order_id':'SYNTHETIC-T02-001','customer_id':'SYNTHETIC-CUSTOMER','total':125,'status':'pending','created_date':'2026-01-25'}
        target=route+'/'+sample['order_id']
        changed={**sample,'total':150,'status':'closed'}
        initial=check('T01','List original orders','GET',route,200,'24 matching orders',lambda r:r['body']==baseline)
        (O/'initial-orders.json').write_text(json.dumps(initial['body'],indent=2)+'\n')
        check('T02','Missing required customer ID','POST',route,400,'customer_id is required',lambda r:error_contains(r,'customer_id is required'),payload={k:v for k,v in sample.items() if k!='customer_id'})
        check('T03','Negative total','POST',route,400,'nonnegative total required',lambda r:error_contains(r,'nonnegative'),payload={**sample,'total':-1})
        check('T04','Retrieve existing order','GET',route+'/'+first['order_id'],200,'matching first order',lambda r:r['body']==first)
        check('T05','Unknown order','GET',route+'/MISSING',404,'not found',lambda r:error_contains(r,'Order not found'))
        check('T06','Empty JSON body','POST',route,400,'empty body rejected',lambda r:error_contains(r,'Invalid or empty JSON'),raw=b'')
        check('T07','Unsupported status','POST',route,400,'status validation error',lambda r:error_contains(r,'status must be'),payload={**sample,'status':'unknown'})
        check('T08','Invalid calendar date','POST',route,400,'invalid JSON/date error',lambda r:error_contains(r,'Invalid or empty JSON'),payload={**sample,'created_date':'2026-02-30'})
        check('T09','Create synthetic order','POST',route,201,'new order and Location header',lambda r:r['body']==sample and r['location']==target,payload=sample)
        check('T10','Duplicate order ID','POST',route,409,'duplicate rejected',lambda r:error_contains(r,'already exists'),payload=sample)
        check('T11','Update synthetic order','PUT',target,200,'updated order',lambda r:r['body']==changed,payload=changed)
        check('T12','Read updated order','GET',target,200,'updated values persisted in memory',lambda r:r['body']==changed)
        check('T13','Route/body ID mismatch','PUT',target,400,'route ID mismatch',lambda r:error_contains(r,'Route id must match'),payload={**changed,'order_id':'OTHER'})
        check('T14','Delete synthetic order','DELETE',target,204,'empty response',lambda r:r['body'] is None)
        check('T15','Read deleted order','GET',target,404,'not found',lambda r:error_contains(r,'Order not found'))
        check('T16','Unsupported media type','POST',route,415,'JSON required',lambda r:error_contains(r,'application/json'),raw=b'not json',content_type='text/plain')
        final=check('T17','Verify original dataset unchanged','GET',route,200,'24 original matching orders',lambda r:r['body']==baseline)
        (O/'final-orders.json').write_text(json.dumps(final['body'],indent=2)+'\n')
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()
        count=sum(r[4]=='PASS' for r in rows)
        lines.append(f'Summary: {count}/{len(rows)} executed HTTP tests passed. Planned: 17.')
        (E/'api-test-log.txt').write_text('\n'.join(lines)+'\n')
        with (E/'validation-results.csv').open('w',newline='') as f:
            writer=csv.writer(f);writer.writerow(['test_id','test_case','expected','observed','pass_fail','evidence']);writer.writerows(rows)
        (E/'http-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
        print(lines[-1],flush=True)
if len(rows)!=17 or count!=17: raise SystemExit(1)
print('TASK 02 API VALIDATION SUCCESSFUL',flush=True)
