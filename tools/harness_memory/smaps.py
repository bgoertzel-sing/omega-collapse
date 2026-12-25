import re,subprocess,collections
for run in ('base200','trim200'):
    pids=[]
    for l in subprocess.run(['ps','-eo','pid=,args='],capture_output=True,text=True).stdout.splitlines():
        pid,a=l.split(None,1)
        if 'tools.harness_memory.mock_run' in a and 'sample.py' not in a and a.endswith('/'+run): pids.append(int(pid))
    for pid in pids:
        k=collections.Counter(); n=collections.Counter(); cur=None; big=[]
        for l in open(f'/proc/{pid}/smaps'):
            m=re.match(r'^([0-9a-f]+)-([0-9a-f]+) (\S+) \S+ \S+ \S+\s*(.*)$',l)
            if m:
                p=m.group(4)
                cur='heap' if p=='[heap]' else 'anon' if not p or p.startswith('[anon') else 'model file' if 'safetensors' in p or '/blobs/' in p else 'libs' if '.so' in p else 'other file'
                n[cur]+=1; name=p
            elif l.startswith('Rss:'):
                v=int(l.split()[1]); k[cur]+=v
                if v>20000: big.append((v//1024,cur,name[-60:]))
        print(run,pid,{a:b//1024 for a,b in k.items()},'maps',dict(n)); print('  big',sorted(big,reverse=True)[:14])
