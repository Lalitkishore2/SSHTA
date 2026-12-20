"""Audit callback events independently of Ramulator's aggregated counters. Python 3.10+."""
import csv,gzip,math,statistics,re,json,hashlib
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
lines=[s.split() for s in Path('timed.txt').read_text().splitlines()]
assert len(lines)==100000 and all(int(i)==j and int(a,16)%64==0 and op in ('READ','WRITE') for j,(a,op,i) in enumerate(lines))
def check(entry):
    name,gap=entry
    prefix=Path('out',name+'-'+str(gap))
    cfg=json.loads(Path('configs',name+'.parameters.json').read_text())
    hbm=name.startswith('hbm')
    channels=32 if hbm else 8
    lanes=2 if hbm else cfg[0]['rank']
    tick,last,sent,done=map(int,prefix.with_suffix('.log').read_text().strip().splitlines()[-1].split())
    assert sent==done==200000 and tick==cfg[1]['tCK_ps']//(2 if hbm else 1)
    yaml=prefix.with_suffix('.yaml').read_text()
    def counters(field):
        return list(map(int,re.findall(r'(?m)^ +'+field+r': (\d+)$',yaml)))
    assert counters('cycles')==[last]*channels
    assert counters('total_num_read_requests')==[140316] and counters('total_num_write_requests')==[59684]
    lengths=Counter()
    reads,wait,elapsed,events=[],[],[],0
    previous=0
    with gzip.open(prefix.with_suffix('.csv.gz'),'rt') as f:
        next(f)
        while events<len(lines):
            addr,op,i=lines[events]
            a0=int(addr,16)
            arr=events*gap
            admissions=[];returns=[]
            for offset in (0,32):
                start,end,ch,pc=map(int,next(f).split(','))
                assert ch==((a0+offset)//32)%channels and 0<=pc<lanes
                assert previous<=start<=end<=last and arr<=start*tick
                previous=start
                lengths[ch,pc,op]+=1
                admissions.append(start); returns.append(end)
            if op=='READ':
                reads.append((max(returns)-min(admissions))*tick)
                wait.append(min(admissions)*tick-arr)
                elapsed.append(max(returns)*tick-arr)
            events+=1
        assert not f.read()
    assert len(lengths)==channels*lanes*2
    assert sum(reads)+sum(wait)==sum(elapsed)
    for k,op,extra in [('read','READ','forwarded'),('write','WRITE','coalesced')]:
        expected=[sum(lengths[ch,pc,op] for pc in range(lanes)) for ch in range(channels)]
        assert counters('num_'+k+'_reqs')==expected
        assert [a+b for a,b in zip(counters('num_'+k+'_reqs_served'),counters('num_'+k+'_reqs_'+extra))]==expected
    assert len(reads)==70158
    bw=6400000*1000/(last*tick)
    assert bw<=cfg[1]['rate']*(2048 if hbm else 128)/8000
    return [name,gap,tick,last,channels,lanes,len(reads),events-len(reads),bw,statistics.mean(reads)/1000,statistics.mean(wait)/1000,statistics.mean(elapsed)/1000,sorted(elapsed)[math.ceil(len(reads)*.95)-1]/1000,sum(counters('num_maintenance_reqs_served'))]
if __name__=='__main__':
    names=['lp7466','lp7500','lp7500slow','lp9600','lp9600slow']
    jobs=[(n,g) for n in names for g in ((0,500) if n.startswith('hbm') else (0,500,4000))]
    with ProcessPoolExecutor(3) as pool:
        rows=list(pool.map(check,jobs))
    with open('results.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('model gap_ps tick_ps elapsed_ticks channels ranks_or_pc_per_channel read_lines write_lines logical_GB_s mean_first_admission_to_last_read_callback_ns mean_read_preadmission_ns mean_read_end_to_end_ns p95_read_end_to_end_ns maintenance_served'.split())
        w.writerows(rows)
    for r in rows:print(r[0],r[1],*(round(x,3) for x in r[8:]))
    print('PASS',len(rows),'runs, 200000 matched callbacks per run, every channel and rank or pseudochannel active')
