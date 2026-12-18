import sys,json
sys.path.insert(0,'.')
from tools.health import reader as R, table as T
for d in sys.argv[1:]:
    r=R.load_run(d); rd=R.sensor_readings(r)
    row=T.row_no_pegged_need(rd)
    per=row['value']['per_stream'] if row.get('value') else {}
    print(d.split('/')[-1], row['status'], row['detail'], {k:v for k,v in per.items() if 'closure' in k})
