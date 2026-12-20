"""Independent checks of the fresh DRAMsim3 and gem5 counters. Python 3 standard library."""
from pathlib import Path
import json, math, collections, csv, sys, zipfile
root=Path(__file__).resolve().parent
baseline=zipfile.ZipFile(sys.argv[1]) if len(sys.argv)>1 else None
def read(path):
    return (root/path).read_text()
if baseline:
    for name in ('random.txt','LPDDR5X_tier2_SSHTA.ini','LPCAMM2_tier3_SSHTA.ini','commit.txt'):
        assert (root/'inputs'/name).read_bytes()==baseline.read('validation/archived_reproduction/dram-inputs/'+name),name
    assert read('gem5out/commit.txt').strip()==baseline.read('validation/archived_reproduction/gem5out/commit.txt').decode().strip()
    print('Baseline input checks and simulator commit identities passed.')
raw=read('inputs/random.txt').splitlines()
timed=read('inputs/timed.txt').splitlines()
assert len(raw)==len(timed)==100000
assert all(t==f'{s} {i}' and len(s.split())==2 for i,(s,t) in enumerate(zip(raw,timed)))
print('Offered records:',dict(collections.Counter(s.split()[1] for s in raw)))
assert all(int(s.split()[0],16)%64==0 for s in raw)
rows=[]
for tier in (2,3):
    for mode in ('legacy','timed'):
        name=f'dram{tier}-{mode}'
        m=json.loads(read(name+'/dramsim3.json'))['0']
        if baseline and mode=='legacy':
            assert m==json.loads(baseline.read(f'validation/archived_reproduction/dram{tier}trace/dramsim3.json'))['0']
        n=m['num_cycles']
        r,w=m['num_reads_done'],m['num_writes_done']
        assert n==100000 and (w==0)==(mode=='legacy')
        assert sum(m['read_latency'].values())==r
        latency=sum(int(k)*v for k,v in m['read_latency'].items())/r
        energy=sum((sum(v.values()) if isinstance(v,dict) else v) for k,v in m.items() if k.endswith('_energy') and k!='total_energy')
        assert math.isclose(energy,m['total_energy'])
        power=energy/n
        assert math.isclose(latency,m['average_read_latency']) and math.isclose(power,m['average_power'])
        bw=(r+w)*256/(n*0.83)
        assert math.isclose(bw,m['average_bandwidth'])
        print(name, f'{latency:.2f} cycles, {power/1000:.2f} W, {r} read and {w} write responses.')
        rows.append((name,n,r,w,m['num_read_cmds'],m['num_write_cmds'],latency,power/1000,bw))
with (root/'proxy.csv').open('w',newline='') as f:
    out=csv.writer(f)
    out.writerow(('run','cycles','reads_done','writes_done','read_cmds','write_cmds','read_latency_cycles','average_W','request_accounting_GB_s'))
    out.writerows(rows)
stats={s.split()[0]:s.split()[1] for s in read('gem5out/stats.txt').splitlines() if len(s.split())>1}
for k,v in [('simTicks',382007277),('simInsts',5701),('system.mem_ctrl_tier2.dram.bytesRead::total',65455),('system.mem_ctrl_tier2.dram.bytesWritten::total',7160),('system.membus.pktSize::total',72615)]:
    assert int(stats[k])==v
    print(k,v)
assert sum(int(v) for k,v in stats.items() if k.startswith('system.membus.pktSize_') and k.endswith('::system.mem_ctrl_tier2.port'))==72615
assert int(stats.get('system.mem_ctrl_tier3.dram.bytesRead::total',0))==int(stats.get('system.mem_ctrl_tier3.dram.bytesWritten::total',0))==0
assert 'mem_ranges=0:536870912 536870912:2684354560' in read('gem5out/config.ini')
assert 'gem5 version 25.1.0.1' in read('gem5out/run.log')
print('Range 2 byte counters suppressed. All crossbar bytes independently accounted for by Range 1.')

