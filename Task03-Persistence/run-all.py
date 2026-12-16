#!/usr/bin/env python3
"""Build and exercise real ASP.NET HTTP endpoints, locally only."""
import csv
import datetime as dt
import json
import os
from pathlib import Path
import socket
import sqlite3
import shutil
import tempfile
from contextlib import contextmanager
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
for path in [E/'validation-results.csv', E/'http-evidence.json', E/'api-test-log.txt', O/'initial-orders.json', O/'final-orders.json', E/'database-evidence.json', E/'database-test-log.txt']:
    if path.exists():
        path.unlink()

# Original CSV is authoritative. Task 02 output must agree, if present.
original = ROOT/'Inputs/practice-data.csv'
(W/'practice-data-working.csv').write_bytes(original.read_bytes())
with (W/'practice-data-working.csv').open(newline='') as f:
    expected = list(csv.DictReader(f))
for order in expected:
    order['total'] = int(order['total'])  # supplied fixture totals are integral
assert len(expected) == 24 and expected == json.loads((ROOT/'Inputs/mock-input.json').read_text())
prior = ROOT.parent/'Task02-ASPNet-API/Output/final-orders.json'
if prior.is_file():
    baseline = json.loads(prior.read_text())
    assert baseline == expected, 'Task 02 output differs from supplied Task 03 CSV; inspect before proceeding.'
    (W/'baseline-orders.json').write_bytes(prior.read_bytes())
    source = 'Actual Task 02 final-orders.json (verified against supplied CSV and mock JSON)'
else:
    baseline = expected
    (W/'baseline-orders.json').write_text(json.dumps(baseline, indent=2)+'\n')
    source = 'Fallback: reconstructed baseline from supplied CSV, matched mock JSON'
(W/'baseline-source.txt').write_text(source+'\n')
print(source, flush=True)

# Every run uses a new isolated test database. Existing output is not overwritten until success.
temp = tempfile.TemporaryDirectory(prefix='test-run-', dir=W)
dbpath = Path(temp.name)/'orders.db'
env = {**os.environ,'ORDER_DB_PATH':str(dbpath),'ASPNETCORE_ENVIRONMENT':'Production'}
project = 'OrderService.Persistence.csproj'
log = E/'migration-log.txt'
log.write_text('Controlled EF Core migration; local temporary database only.\n')
def run(args, logfile=log):
    print('$ '+' '.join(args), flush=True)
    result = subprocess.run(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with logfile.open('a') as f: f.write('$ '+' '.join(args)+'\n'+result.stdout+'\n')
    print(result.stdout, end='', flush=True)
    if result.returncode: raise SystemExit(result.returncode)
run(['dotnet','tool','restore'])
run(['dotnet','restore',project])
# Scaffold exactly once. Commit the generated migration and snapshot to GitHub.
if not list((ROOT/'Migrations').glob('*_InitialCreate.cs')):
    if (ROOT/'Migrations').exists() and list((ROOT/'Migrations').glob('*.cs')):
        raise RuntimeError('Unexpected existing migrations: inspect manually.')
    run(['dotnet','ef','migrations','add','InitialCreate','--project',project,'--output-dir','Migrations'])
run(['dotnet','ef','migrations','script','0','InitialCreate','--project',project,'--output',str(E/'initial-migration.sql')])
sql=(E/'initial-migration.sql').read_text()
assert 'CREATE TABLE "Orders"' in sql and 'DROP TABLE' not in sql.upper(), 'Unexpected initial migration SQL; inspect it.'
run(['dotnet','ef','database','update','InitialCreate','--project',project])
# Reapply the same target: EF migration history should prevent a second application.
run(['dotnet','ef','database','update','InitialCreate','--project',project])
(E/'build-log.txt').write_text('')
run(['dotnet','build',project,'--nologo'],E/'build-log.txt')
dll=ROOT/'bin/Debug/net10.0/OrderService.Persistence.dll'
run(['dotnet',str(dll),'--seed'],E/'seed-log.txt')
# Pick a free loopback port, then start the built API (no external network).
with socket.socket() as s:
    s.bind(('127.0.0.1',0))
    port = s.getsockname()[1]
base = f'http://127.0.0.1:{port}'
rows, evidence, db_evidence = [], [], []
lines = ['SWYNEX Task 03 | EF Core SQLite persistence validation | synthetic inputs only',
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

@contextmanager
def server():
    with (E/'api-server-log.txt').open('a') as serverlog:
        proc = subprocess.Popen(['dotnet',str(dll),'--urls',base],cwd=ROOT,stdout=serverlog,stderr=subprocess.STDOUT,env=env)
        try:
            for attempt in range(150):
                if proc.poll() is not None: raise RuntimeError('API exited; see api-server-log.txt')
                try:
                    if request('GET','/health')['status']==200: break
                except (URLError,OSError): pass
                time.sleep(.2)
            else: raise RuntimeError('API not ready; see api-server-log.txt')
            print('API ready: '+base+' | PID '+str(proc.pid),flush=True)
            lines.append('API started | PID '+str(proc.pid))
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            lines.append('API stopped | PID '+str(proc.pid))

def dbcheck(tid,name,expected_text,observed,ok):
    rows.append([tid,name,expected_text,str(observed),'PASS' if ok else 'FAIL',f'Evidence/database-evidence.json ({tid})'])
    db_evidence.append({'test_id':tid,'case':name,'expected':expected_text,'observed':observed,'passed':bool(ok)})
    line=f'{tid} | {"PASS" if ok else "FAIL"} | {name} | {observed}'
    lines.append(line);print(line,flush=True)

def snapshot():
    with sqlite3.connect(dbpath) as conn:
        conn.row_factory=sqlite3.Row
        records=[dict(r) for r in conn.execute('SELECT * FROM Orders ORDER BY order_id')]
        for r in records: r['total']=float(r['total']) # fixture integral, JSON numeric equality
        return records

def history():
    with sqlite3.connect(dbpath) as conn:
        return [r[0] for r in conn.execute('SELECT MigrationId FROM __EFMigrationsHistory ORDER BY MigrationId')]

(E/'api-server-log.txt').write_text('')
route='/api/orders'
first=baseline[0]
sample={'order_id':'SYNTHETIC-T03-001','customer_id':'SYNTHETIC-CUSTOMER','total':125,'status':'pending','created_date':'2026-01-25'}
target=route+'/'+sample['order_id']
changed={**sample,'total':150,'status':'closed'}
try:
    with server():
        initial=check('T01','List seeded orders','GET',route,200,'24 matching orders',lambda r:r['body']==baseline)
        (O/'initial-orders.json').write_text(json.dumps(initial['body'],indent=2)+'\n')
        check('T02','Missing customer ID','POST',route,400,'customer_id is required',lambda r:error_contains(r,'customer_id is required'),payload={k:v for k,v in sample.items() if k!='customer_id'})
        check('T03','Negative total','POST',route,400,'nonnegative total required',lambda r:error_contains(r,'nonnegative'),payload={**sample,'total':-1})
        check('T04','Read existing order','GET',route+'/'+first['order_id'],200,'matching first order',lambda r:r['body']==first)
        check('T05','Unknown order','GET',route+'/MISSING',404,'not found')
        check('T06','Empty JSON body','POST',route,400,'empty body rejected',raw=b'')
        check('T07','Unsupported status','POST',route,400,'invalid status',lambda r:error_contains(r,'status must be'),payload={**sample,'status':'unknown'})
        check('T08','Invalid date','POST',route,400,'invalid calendar date',raw=json.dumps({**sample,'created_date':'2026-02-30'}).encode())
        check('T09','Create synthetic order','POST',route,201,'created and Location returned',lambda r:r['body']==sample and r['location']==target,payload=sample)
        check('T10','Duplicate ID','POST',route,409,'duplicate rejected',lambda r:error_contains(r,'already exists'),payload=sample)
    # Process stopped: inspect actual SQLite rows before a new process starts.
    records=snapshot()
    dbcheck('T11','Created row on disk','25 rows including new order',{'rows':len(records),'created':sample in records},len(records)==25 and sample in records)
    with server():
        check('T12','Read after restart','GET',target,200,'created order survives restart',lambda r:r['body']==sample)
        check('T13','Update order','PUT',target,200,'updated order',lambda r:r['body']==changed,payload=changed)
        check('T14','Route ID mismatch','PUT',target,400,'mismatch rejected',lambda r:error_contains(r,'Route id must match'),payload={**changed,'order_id':'OTHER'})
    with server():
        check('T15','Update survives restart','GET',target,200,'updated values survive restart',lambda r:r['body']==changed)
        check('T16','Delete synthetic order','DELETE',target,204,'empty response',lambda r:r['body'] is None)
    with server():
        check('T17','Deletion survives restart','GET',target,404,'deleted order not found')
        final=check('T18','Verify original dataset','GET',route,200,'24 original matching orders',lambda r:r['body']==baseline)
        (O/'final-orders.json').write_text(json.dumps(final['body'],indent=2)+'\n')
        check('T19','Unsupported media type','POST',route,415,'JSON required',raw=b'not json',content_type='text/plain')
    h=history()
    dbcheck('T20','Migration history','one InitialCreate migration after two updates',h,len(h)==1 and h[0].endswith('_InitialCreate'))
    with sqlite3.connect(dbpath) as conn:
        integrity=conn.execute('PRAGMA integrity_check').fetchone()[0]
        schema=conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='Orders'").fetchone()[0]
        (E/'database-schema.sql').write_text(schema+';\n')
        rejected=False
        try:
            conn.execute('INSERT INTO Orders(order_id,customer_id,total,status,created_date) VALUES (?,?,?,?,?)',('SYNTHETIC-BAD','SYNTHETIC-CUSTOMER','1','unknown','2026-01-25'))
        except sqlite3.IntegrityError as ex: rejected='CK_Orders_Status' in str(ex); error=str(ex)
        else: error='Invalid status accepted (rolled back)'
        finally: conn.rollback()
    dbcheck('T21','Database status constraint','invalid status rejected',error,rejected)
    dbcheck('T22','Database integrity','PRAGMA integrity_check = ok',integrity,integrity=='ok')
    records=snapshot()
    dbcheck('T23','Final persisted rows','24 unchanged original orders',{'rows':len(records),'match':records==baseline},records==baseline)
finally:
    count=sum(r[4]=='PASS' for r in rows)
    lines.append(f'Summary: {count}/{len(rows)} executed tests passed. Planned: 23.')
    (E/'database-test-log.txt').write_text('\n'.join(lines)+'\n')
    with (E/'validation-results.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['test_id','test_case','expected','observed','pass_fail','evidence']);writer.writerows(rows)
    (E/'http-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    (E/'database-evidence.json').write_text(json.dumps(db_evidence,indent=2)+'\n')
    print(lines[-1],flush=True)
if len(rows)!=23 or count!=23: raise SystemExit(1)
# SQLite backup API creates a consistent standalone artifact, even if journal mode changes.
with sqlite3.connect(dbpath) as src, sqlite3.connect(Path(temp.name)/'export.db') as dst:
    src.backup(dst)
shutil.copyfile(Path(temp.name)/'export.db',O/'orders.db')
temp.cleanup()
print('TASK 03 PERSISTENCE VALIDATION SUCCESSFUL | 23/23 tests | 24 original orders',flush=True)
