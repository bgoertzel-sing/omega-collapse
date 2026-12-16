
import sys, os, json, time, gc, ctypes
sys.path.insert(0, os.path.expanduser("~/research-agent/projects/omega-collapse/wt/gc-spike"))
# server-side experiment: runs inside the v2 env
from goal_chainer.motivation import run_motivation_request
from goal_chainer.requests import run_request
from goal_chainer.runtime.budget import RunBudget
import tracemalloc
mode = sys.argv[1]; n = int(sys.argv[2]); out = sys.argv[3]
dpath = sys.argv[4]; store = sys.argv[5]
from tools.gc_spike import world as W
from tools.gc_spike.driver import Clock, observation, readings
libc = ctypes.CDLL("libc.so.6")
def rss():
    for l in open("/proc/self/status"):
        if l.startswith("VmRSS:"): return int(l.split()[1])/1024
if "trace" in mode: tracemalloc.start()
dom={"path":dpath}; sel={"store":store,"stream":"mem"}; clock=Clock()
B=lambda: RunBudget(inference_budget=50_000_000, timeout_seconds=120.0)
at=clock.tick(); run_motivation_request({"domain":dom,"operation":"observe","motivation":sel,"observations":[observation(k,0.5,at) for k in W.NEEDS]}, budget=B())
rows=[]
for i in range(n):
    at=clock.tick()
    rid = "fixed" if "fixedid" in mode else "m%d"%i
    run_request({"domain":dom,"operation":"review","motivation":sel,"context":{"review_id":rid,"subject":"m","trigger":"mem","as_of":at,"authority":"advisory","readings":readings(at,False)}}, budget=B())
    if "gc" in mode: gc.collect()
    if "trim" in mode: libc.malloc_trim(0)
    if i%25==0 or i==n-1:
        r={"i":i,"rss":round(rss(),1),"gc_objs":len(gc.get_objects())}
        if "trace" in mode: r["py_mb"]=round(tracemalloc.get_traced_memory()[0]/2**20,2)
        rows.append(r)
json.dump({"mode":mode,"rows":rows}, open(out,"w"), indent=1)
print(mode, rows[0], rows[-1])
