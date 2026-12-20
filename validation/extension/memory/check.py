"""Reconstruct paired response metrics and check against CLI and library counters."""
import csv,gzip,json,math,sys,hashlib
from pathlib import Path
root=Path(sys.argv[1])
issued=(root/'timed.txt').read_text().splitlines()
assert len(issued)==100000
assert all(int(s.split()[2])==i for i,s in enumerate(issued))
read=[s.split()[1]=='READ' for s in issued]
assert sum(read)==70158
result=[]
for gap in (1,8,10,12,16,32,64):
 for tier in (2,3):
    d=root/f'tier{tier}-gap{gap}'
    b=(d/'dramsim3.json').read_bytes()
    assert b==(d/'cli/dramsim3.json').read_bytes()
    stats=json.loads(b)['0']
    assert stats['num_reads_done']==sum(read) and stats['num_writes_done']==len(read)-sum(read)
    with gzip.open(d/'events.csv.gz','rt') as f:
        stream=csv.reader(f); next(stream)
        events=[tuple(map(int,s)) for s in stream]
    assert len(events)==len(read)
    assert all(a==1+gap*i and a<=t<r for i,(a,t,r) in enumerate(events))
    assert max(r for a,t,r in events)+1==stats['num_cycles']
    reads=[entry for entry,isread in zip(events,read) if isread]
    service=sum(r-t for a,t,r in reads)/len(reads)
    wait=sum(t-a for a,t,r in reads)/len(reads)
    total=sum(r-a for a,t,r in reads)/len(reads)
    assert math.isclose(service+wait,total)
    assert math.isclose(service,stats['average_read_latency'])
    assert math.isclose(service,sum(int(k)*v for k,v in stats['read_latency'].items())/len(reads))
    energy=sum((sum(v.values()) if isinstance(v,dict) else v) for k,v in stats.items() if k.endswith('_energy') and k!='total_energy')
    power=energy/stats['num_cycles']/1000
    assert math.isclose(energy,stats['total_energy']) and math.isclose(power,stats['average_power']/1000)
    print(gap,tier,stats['num_cycles'],f'{service:.2f}',f'{wait:.2f}',f'{total:.2f}',f'{power:.3f}',stats['num_write_cmds'])
    result.append([gap,tier,stats['num_cycles'],stats['num_reads_done'],stats['num_writes_done'],stats['num_read_cmds'],stats['num_write_cmds'],service,wait,total,power,hashlib.sha256(b).hexdigest()])
with (root/'sensitivity.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('gap_cycles tier elapsed_cycles read_responses write_acks read_commands write_commands mean_read_controller_cycles mean_read_preadmission_cycles mean_read_total_cycles modeled_average_W cli_and_api_json_sha256'.split())
    w.writerows(result)
print('All 14 points match in both drivers, with 100000 responses per point and full-energy checks.')