"""Independent Python data preflight; not proof of C# execution."""
import csv, json, re, sys
from pathlib import Path
from datetime import date
from decimal import Decimal, InvalidOperation

ROOT = Path(__file__).resolve().parent
fields = ['order_id', 'customer_id', 'total', 'status', 'created_date']
max_decimal = Decimal('79228162514264337593543950335')

def validate(row):
    errors = []
    for key in fields:
        if not row.get(key, '').strip():
            errors.append(f'{key} is required.')
    total = row.get('total', '')
    if total.strip():
        try:
            if not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)', total, re.ASCII):
                raise InvalidOperation
            amount = Decimal(total)
            if amount < 0 or amount > max_decimal:
                errors.append('total must be nonnegative and within decimal range.')
        except InvalidOperation:
            errors.append('total is not a valid decimal.')
    status = row.get('status', '')
    if status.strip() and status not in ('open', 'pending', 'closed'):
        errors.append('status must be open, pending or closed.')
    dt = row.get('created_date', '')
    if dt.strip():
        try:
            if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', dt):
                raise ValueError
            date.fromisoformat(dt)
        except ValueError:
            errors.append('created_date is not a valid ISO date (yyyy-MM-dd).')
    return errors

with (ROOT/'Working/practice-data-working.csv').open(newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    assert reader.fieldnames == fields
    rows = list(reader)
assert (ROOT/'Inputs/practice-data.csv').read_bytes() == (ROOT/'Working/practice-data-working.csv').read_bytes()
valid = [r for r in rows if not validate(r)]
results = []
def record(id, name, expected, observed, ok):
    results.append([id, name, expected, observed, 'PASS' if ok else 'FAIL', f'Evidence/python-preflight-log.txt#{id}'])
record('T01', 'Normal input: supplied CSV', '24 accepted; 0 rejected', f'{len(valid)} accepted; {len(rows)-len(valid)} rejected', len(rows)==len(valid)==24)
for id, name, key, value, expected in [
    ('T02','Missing customer_id','customer_id','','customer_id is required.'),
    ('T03','Negative total','total','-1','total must be nonnegative and within decimal range.'),
    ('T04','Unsupported status','status','cancelled','status must be open, pending or closed.'),
    ('T05','Missing total','total','','total is required.'),
    ('T06','Invalid calendar date','created_date','2026-02-30','created_date is not a valid ISO date (yyyy-MM-dd).'),
    ('T07','Zero total','total','0',None),
    ('T08','Missing date','created_date','','created_date is required.'),
    ('T09','Non-numeric total','total','abc','total is not a valid decimal.')]:
    row = dict(rows[0]); row[key] = value
    errors = validate(row)
    record(id,name,expected or 'Accepted','; '.join(errors) or 'Accepted',expected in errors if expected else not errors)
# The provided totals are integers; preserve their numeric value without converting to floats.
converted = [dict(r, total=int(r['total'])) for r in valid]
mock = json.loads((ROOT/'Inputs/mock-input.json').read_text())
record('T10','Supplied mock JSON cross-check','24 matching valid records',f'{len(mock)} JSON records; match={mock==converted}',len(mock)==24 and mock==converted)
header = ['test_id','test_case','expected','observed','pass_fail','evidence']
with (ROOT/'Evidence/python-preflight-results.csv').open('w',newline='',encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(header); w.writerows(results)
passed = sum(r[4]=='PASS' for r in results)
lines = ['INDEPENDENT PYTHON PREFLIGHT ONLY - NOT C# EXECUTION', f'Python {sys.version.split()[0]}', 'Original and working CSV files match byte-for-byte.']
lines += [f'{r[0]} | {r[4]} | {r[1]} | Expected: {r[2]} | Observed: {r[3]}' for r in results]
lines += [f'Summary: {passed}/{len(results)} Python checks passed.', 'C# runtime verification still required.']
(ROOT/'Evidence/python-preflight-log.txt').write_text('\n'.join(lines)+'\n')
if passed == len(results):
    (ROOT/'Output/preview-orders-python.json').write_text(json.dumps(converted,indent=2)+'\n')
print('\n'.join(lines))
# Create pending C# results only if an actual C# runner has not already written them.
pending = ROOT/'Evidence/validation-results.csv'
if not pending.exists():
    with pending.open('w',newline='',encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(header)
        w.writerows([[r[0],r[1],r[2],'Not executed in C#','NOT RUN','Run dotnet run --project OrderService.csproj'] for r in results])
sys.exit(0 if passed == len(results) else 1)
