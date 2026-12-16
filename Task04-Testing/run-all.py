#!/usr/bin/env python3
"""Task 04: real regression and negative HTTP tests in disposable local copies."""
import csv
import datetime
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import time
from contextlib import contextmanager
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
E, O, W = (ROOT / name for name in ('Evidence', 'Output', 'Working'))
FIELDS = ['test_id','test_case','expected','observed','pass_fail','evidence']
STAGES = [('Task01-OrderService',10,['dotnet','run','--project','OrderService.csproj']),
          ('Task02-ASPNet-API',17,['python3','run-all.py']),
          ('Task03-Persistence',23,['python3','run-all.py'])]
PLANNED = 24
rows, requests, regression, logs = [], [], [], []

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n')

def clean(text, temp):
    return text.replace(str(temp), '<isolated-workspace>').replace(str(ROOT.parent), '<repository>').replace(str(Path.home()), '<home>')

def log(s):
    print(s, flush=True); logs.append(s)

def require(condition, message):
    if not condition: raise RuntimeError(message)

def read_csv(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))

def write_csv(path, items):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS); writer.writeheader(); writer.writerows(items)

def source_data():
    shutil.copyfile(ROOT/'Inputs/practice-data.csv', W/'practice-data-working.csv')
    data=read_csv(W/'practice-data-working.csv')
    for item in data: item['total']=int(item['total'])
    require(len(data)==24 and len({x['order_id'] for x in data})==24,'Expected 24 unique supplied orders')
    require(data==json.loads((ROOT/'Inputs/mock-input.json').read_text()),'CSV and JSON differ')
    prior=ROOT.parent/'Task03-Persistence/Output/final-orders.json'
    if prior.is_file():
        baseline=json.loads(prior.read_text()); require(baseline==data,'Task 03 output differs from Task 04 inputs')
        source='Actual Task 03 final-orders.json, matched Task 04 CSV and JSON.'
    else:
        baseline=data; source='Task 03 output unavailable; baseline reconstructed from supplied CSV and cross-checked with JSON.'
    dump(W/'baseline-orders.json',baseline); (W/'baseline-source.txt').write_text(source+'\n'); log(source)
    return baseline

def regression_run(temp, baseline):
    for name,count,cmd in STAGES:
        src=ROOT.parent/name; target=temp/name
        require(src.is_dir(),f'Missing prerequisite folder: {name}')
        shutil.copytree(src,target,ignore=shutil.ignore_patterns('bin','obj','.git','.DS_Store','__pycache__','Evidence','Output','test-run-*'))
        for folder in ('Evidence','Output'): (target/folder).mkdir(exist_ok=True)
        # Do not inherit stale database paths or force a different binding address.
        env={k:v for k,v in os.environ.items() if k not in ('ORDER_DB_PATH','ASPNETCORE_URLS')}
        env['ASPNETCORE_ENVIRONMENT']='Production'
        log(f'Rerunning {name} ({count} planned checks) ...')
        result=subprocess.run(cmd,cwd=target,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900)
        (E/f'{name}-regression-log.txt').write_text(clean(result.stdout,temp))
        path=target/'Evidence/validation-results.csv'
        require(path.is_file(),f'{name} produced no validation CSV; see regression log')
        tests=read_csv(path)
        for item in tests:
            original_id=item['test_id']; item['test_id']=name[:6]+'-'+original_id
            item['evidence']=f'Evidence/{name}-regression-log.txt ({original_id})'
            regression.append(item)
        write_csv(E/'regression-results.csv',regression)
        passed=sum(item['pass_fail']=='PASS' for item in tests)
        log(f'{name}: {passed}/{count} passed; exit {result.returncode}')
        require(result.returncode==0 and len(tests)==count and passed==count,f'{name} regression failed')
        output=target/'Output'/('validated-orders.json' if count==10 else 'final-orders.json')
        require(json.loads(output.read_text())==baseline,f'{name} output differs from Task 04 baseline')
    return temp/'Task03-Persistence'

@contextmanager
def server(project, database):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    env={**os.environ,'ORDER_DB_PATH':str(database),'ASPNETCORE_ENVIRONMENT':'Production'}
    dll=project/'bin/Debug/net10.0/OrderService.Persistence.dll'
    require(dll.is_file(),'Task 03 API build output missing')
    with (E/'api-server-log.txt').open('w') as stream:
        proc=subprocess.Popen(['dotnet',str(dll),'--urls',base],cwd=project,env=env,stdout=stream,stderr=subprocess.STDOUT)
        try:
            for _ in range(150):
                if proc.poll() is not None: raise RuntimeError('API stopped before readiness; see server log')
                try:
                    if request(base,'GET','/health')['status']==200: break
                except (URLError,OSError): pass
                time.sleep(.2)
            else: raise RuntimeError('API readiness timed out')
            yield base
        finally:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired: proc.kill(); proc.wait()

def request(base, method, path, payload=None, raw=None, content_type='application/json'):
    data=raw if raw is not None else (json.dumps(payload).encode() if payload is not None else None)
    req=Request(base+path,data=data,method=method,headers={'Content-Type':content_type} if data is not None else {})
    try: response=urlopen(req,timeout=10)
    except HTTPError as exc: response=exc
    with response:
        raw_response=response.read().decode(); parsed=None
        if raw_response:
            try: parsed=json.loads(raw_response)
            except ValueError: parsed=raw_response
        return {'status':response.code,'body':parsed,'location':response.headers.get('Location')}

def record(tid,name,expected,observed,ok,source):
    rows.append(dict(zip(FIELDS,[tid,name,expected,str(observed),'PASS' if ok else 'FAIL',source])))
    log(f'{tid} | {"PASS" if ok else "FAIL"} | {name} | {observed}')

def check(base,tid,name,method,path,status,detail,predicate=lambda r: True,**kwargs):
    r=request(base,method,path,**kwargs)
    ok=r['status']==status and bool(predicate(r)); expected=f'HTTP {status}; {detail}'
    body=r['body']; observed=f'HTTP {r["status"]}; '+(f'{len(body)} records' if isinstance(body,list) else 'empty body' if body is None else json.dumps(body))
    requests.append({'test_id':tid,'case':name,'request':{'method':method,'path':path,'body':kwargs.get('payload',kwargs.get('raw',b'').decode() if 'raw' in kwargs else None),'content_type':kwargs.get('content_type','application/json')},'expected':expected,'response':r,'passed':ok})
    record(tid,name,expected,observed,ok,f'Evidence/http-evidence.json ({tid})')
    return r

def contains(text): return lambda r: text in json.dumps(r['body'])

def snapshot(path):
    with sqlite3.connect(f'file:{path}?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        records=[dict(r) for r in db.execute('SELECT order_id, customer_id, total, status, created_date FROM Orders ORDER BY order_id')]
        for r in records: r['total']=float(r['total'])
        integrity=db.execute('PRAGMA integrity_check').fetchone()[0]
        migrations=[r[0] for r in db.execute('SELECT MigrationId FROM __EFMigrationsHistory')]
    return records,integrity,migrations

def negative_tests(project,baseline):
    database=project/'Output/orders.db'
    require(database.is_file(),'Regression SQLite database missing')
    route='/api/orders'; original=baseline[0]; first=route+'/'+original['order_id']
    sample={'order_id':'SYNTHETIC-T04-001','customer_id':'SYNTHETIC-CUSTOMER','total':125,'status':'pending','created_date':'2026-01-25'}
    target=route+'/'+sample['order_id']
    with server(project,database) as base:
        initial=check(base,'T01','Normal input: list original orders','GET',route,200,'24 matching records',lambda r:r['body']==baseline)
        dump(O/'initial-orders.json',initial['body'])
        check(base,'T02','Missing customer ID','POST',route,400,'required field',contains('customer_id is required'),payload={k:v for k,v in sample.items() if k!='customer_id'})
        check(base,'T03','Negative total','POST',route,400,'nonnegative total',contains('nonnegative'),payload={**sample,'total':-1})
        check(base,'T04','Duplicate supplied order','POST',route,409,'duplicate rejected',contains('already exists'),payload=original)
        check(base,'T05','Duplicate ID with changed data','POST',route,409,'duplicate cannot overwrite',contains('already exists'),payload={**original,'total':999})
        check(base,'T06','Original order unchanged','GET',first,200,'original values intact',lambda r:r['body']==original)
        check(base,'T07','Blank order ID','POST',route,400,'required ID',contains('order_id is required'),payload={**sample,'order_id':' '})
        check(base,'T08','Blank customer ID','POST',route,400,'required customer',contains('customer_id is required'),payload={**sample,'customer_id':' '})
        check(base,'T09','Missing total','POST',route,400,'required total',contains('total is required'),payload={k:v for k,v in sample.items() if k!='total'})
        check(base,'T10','Unsupported status','POST',route,400,'invalid status',contains('status must be'),payload={**sample,'status':'unknown'})
        check(base,'T11','Invalid calendar date','POST',route,400,'invalid date rejected',contains('Invalid or empty JSON'),payload={**sample,'created_date':'2026-02-30'})
        check(base,'T12','Malformed JSON','POST',route,400,'invalid JSON rejected',contains('Invalid or empty JSON'),raw=b'{broken')
        check(base,'T13','Empty request body','POST',route,400,'empty JSON rejected',contains('Invalid or empty JSON'),raw=b'')
        check(base,'T14','Null JSON body','POST',route,400,'object required',contains('order object is required'),raw=b'null')
        check(base,'T15','Non-numeric total','POST',route,400,'decimal parsing fails',contains('Invalid or empty JSON'),payload={**sample,'total':'abc'})
        check(base,'T16','Unsupported media type','POST',route,415,'JSON required',contains('Use application/json'),raw=b'text',content_type='text/plain')
        check(base,'T17','Create valid synthetic order','POST',route,201,'created and Location header',lambda r:r['body']==sample and r['location']==target,payload=sample)
        check(base,'T18','Duplicate synthetic order','POST',route,409,'duplicate rejected',contains('already exists'),payload=sample)
        check(base,'T19','Invalid update','PUT',target,400,'negative total rejected',contains('nonnegative'),payload={**sample,'total':-50})
        check(base,'T20','Rejected update leaves order intact','GET',target,200,'original synthetic values intact',lambda r:r['body']==sample)
        check(base,'T21','Delete synthetic order','DELETE',target,204,'empty response',lambda r:r['body'] is None)
        check(base,'T22','Deleted order absent','GET',target,404,'not found',contains('Order not found'))
        final=check(base,'T23','Final original dataset','GET',route,200,'24 matching records',lambda r:r['body']==baseline)
        dump(O/'final-orders.json',final['body'])
    records,integrity,migrations=snapshot(database)
    db_result={'row_count':len(records),'records_match':records==baseline,'integrity_check':integrity,'migrations':migrations}
    dump(E/'database-evidence.json',db_result)
    record('T24','SQLite integrity and data preservation','24 matching records, integrity ok, one InitialCreate',db_result,len(records)==24 and records==baseline and integrity=='ok' and len(migrations)==1 and migrations[0].endswith('_InitialCreate'),'Evidence/database-evidence.json')
    if all(r['pass_fail']=='PASS' for r in rows) and len(rows)==PLANNED:
        shutil.copyfile(database,O/'verified-orders.db')


def main():
    for folder in (E,O,W): folder.mkdir(exist_ok=True)
    for name in ('initial-orders.json','final-orders.json','verified-orders.db','test-summary.json','test-report.md'):
        (O/name).unlink(missing_ok=True)
    for pattern in ('*-regression-log.txt','validation-results.csv','regression-results.csv','http-evidence.json','database-evidence.json','api-server-log.txt','test-log.txt'):
        for file in E.glob(pattern): file.unlink()
    log('SWYNEX Task 04 | Test and Document | synthetic data only')
    log('UTC: '+datetime.datetime.now(datetime.timezone.utc).isoformat())
    error=None
    with tempfile.TemporaryDirectory(prefix='swynex-t04-') as folder:
        temp=Path(folder)
        try:
            baseline=source_data()
            log('SDK: '+subprocess.check_output(['dotnet','--version'],text=True).strip())
            project=regression_run(temp,baseline)
            negative_tests(project,baseline)
        except Exception as exc:
            error=clean(f'{type(exc).__name__}: {exc}',temp); log('ERROR: '+error)
        finally:
            for f in E.glob('*.txt'):
                if f.name!='input-preflight.txt': f.write_text(clean(f.read_text(),temp))
    passed=sum(r['pass_fail']=='PASS' for r in rows); reg_passed=sum(r['pass_fail']=='PASS' for r in regression)
    success=not error and len(rows)==PLANNED and passed==PLANNED and len(regression)==50 and reg_passed==50
    write_csv(E/'validation-results.csv',rows); write_csv(E/'regression-results.csv',regression); dump(E/'http-evidence.json',requests)
    summary={'status':'PASS' if success else 'FAIL','task04_planned':PLANNED,'task04_executed':len(rows),'task04_passed':passed,'regression_planned':50,'regression_executed':len(regression),'regression_passed':reg_passed,'error':error}
    dump(O/'test-summary.json',summary)
    log(f'Task 04: {passed}/{PLANNED} planned tests passed ({len(rows)} executed)')
    log(f'Regression: {reg_passed}/50 planned tests passed ({len(regression)} executed)')
    log(f'Total: {passed+reg_passed}/74 planned checks passed | {summary["status"]}')
    (E/'test-log.txt').write_text('\n'.join(logs)+'\n')
    report=['# Task 04 — Executed test report','',f'Overall result: **{summary["status"]}**','',f'- Task 04: {passed}/{PLANNED} planned checks passed ({len(rows)} executed).',f'- Fresh regression: {reg_passed}/50 planned checks passed ({len(regression)} executed).','- See `../Evidence/validation-results.csv` and `../Evidence/regression-results.csv` for detailed expected/observed results.','']
    if error: report += ['Execution error: '+error,'']
    report += ['| Test | Case | Result |','|---|---|---|']+[f'| {r["test_id"]} | {r["test_case"]} | {r["pass_fail"]} |' for r in rows]
    (O/'test-report.md').write_text('\n'.join(report)+'\n')
    if success: log('TASK 04 VALIDATION SUCCESSFUL')
    return 0 if success else 1

if __name__=='__main__': raise SystemExit(main())
