"""Run from the extracted evidence root or pass the path to reproducibility.zip."""
from pathlib import Path
import numpy as np
import sys,zipfile,csv,io,json,re,statistics
z=zipfile.ZipFile(sys.argv[1]) if len(sys.argv)>1 else None
def read(f):return (z.read(f) if z else Path(f).read_bytes()).decode('utf-8-sig')
def rows(f):return list(csv.DictReader(io.StringIO(read(f))))
p='validation/fresh/circuit/deck/'
a=rows(p+'rdss_active_w71v7s2_/active_read.csv')
s=rows(p+'rdss_snm_dvydv1_2/snm.csv')
r=rows(p+'rdss_standby_bykdu0za/retention.csv')
b=rows(p+'rdss_standby_bykdu0za/standby_leakage.csv')
assert list(map(len,[a,s,r,b]))==[5,24,20,12]
delays=[round(float(t['read_delay_ps']),2) for t in a]
assert delays==[59.02,64.09,69.82,73.57,78.90]
for t in a:
 for key in ['q_written','q_read']:
  assert float(t[key+'_zero'])<.1 and float(t[key+'_one'])>.9
 assert float(t['rbl_read_zero'])>.9 and float(t['rbl_read_one'])<.1
print('Read and write polarity checks passed. Delay (ps)',delays)
assert all(float(t['snm_mv'])==min(float(t['lobe_a_mv']),float(t['lobe_b_mv'])) for t in s)
for mode in ['hold','read']:
 v=[float(t['snm_mv']) for t in s if t['mode']==mode and t['cell']=='14T']
 assert v==[138,213,259,342]
print('24 SNM minima verified. 14T both modes (mV)',v)
assert all(t['zero_readback_pass']==t['one_readback_pass']=='True' and float(t['hold_us'])==1 for t in r)
print('Restored readback at both polarities, 20 conditions. Minimum differential (V)',min(float(t[k]) for t in r for k in ['restored_zero','restored_one']))
for t in r:
 if t['temperature_c']=='110' and t['sleep_enabled']=='1' and t['hold_v'] in ('0.3','1.0'):print('Pre-restore at',t['hold_v'],'V',t['hold_zero'],t['hold_one'])
for t in b: assert abs(float(t['supply_a'])*1e12-float(t['standby_pa']))<.001
print('12 standby unit conversions. 14T (nA)',[round(float(t['standby_pa'])/1000,2) for t in b if t['cell']=='14T'])
base='validation/fresh/'
m=rows(base+'system/source/validation/baseline_reproduction/most/results/most_reproduction_results.csv')
for t in m:
 if t['Seed']=='42':print('MOST seed 42',t['Mode'],t['Promotions'],t['Serviced_Latency_ns'],t['Effective_Latency_ns'])
assert round(48.91+543*5000/10000,2)==320.41
stats=read(base+'memory/gem5out/stats.txt')
for key,n in [('simTicks',382007277),('simInsts',5701),('system.mem_ctrl_tier2.dram.bytesRead::total',65455),('system.mem_ctrl_tier2.dram.bytesWritten::total',7160)]:
 assert int(re.search('^'+re.escape(key)+r'\s+(\d+)',stats,re.M)[1])==n
 print(key,n)
for rate,width in [(5600,128),(8533,128),(8000,256),(9600,128),(7500,128),(8000,2048)]:
 print(rate,width,rate*width/8000,'GB/s theoretical')


root='validation/fresh/'
a=rows(p+'rdss_active_w71v7s2_/active_read.csv')
sc=rows(root+'circuit/schematic/rdss_active_4skmirb7/active_read.csv')
assert len(sc)==5
for u,v in zip(a,sc):
 assert all(abs(float(u[k])-float(v[k]))<1e-6 for k in u)
print('Schematic vs deck, 5 temperatures, all exported fields within 1e-6 in CSV units.')
mp=root+'circuit/mcp/'
checks=json.loads(read(mp+'verify_circuit.json'))
exp=json.loads(read(mp+'run_experiments.json'))
assert checks['outcome']=='complete' and exp['outcome']=='complete' and exp['completeness']['produced']==2 and exp['completeness']['reused']==0
for run,row in [('active',a[0]),('retention',next(t for t in r if t['temperature_c']=='25' and t['sleep_enabled']=='1' and t['hold_v']=='0.3'))]:
 log=read(mp+'14t_rdss_'+run+'.log')
 n=0
 for line in log.splitlines():
  key=line.split(':')[0]
  if key in row:
   val=float(line.split('=')[-1].split()[0]); assert abs(val-float(row[key]))<1e-7,(key,val)
   n+=1
 assert n>=8,n
 if run=='active':assert abs(float(re.search('read_delay=([^ ]+)',log)[1])*1e12-float(row['read_delay_ps']))<1e-6
 print('LTspice MCP',run,n,'voltage checks matched, no cache reuse')
for t in m:
 hits=int(t['Tier2_Hits'])
 assert abs((hits*40+(10000-hits)*80)/10000-float(t['Serviced_Latency_ns']))<.005
 charge=0 if 'Unpenalized' in t['Mode'] else (int(t['Promotions'])+int(t['Demotions']))*.5
 assert abs(float(t['Serviced_Latency_ns'])+charge-float(t['Effective_Latency_ns']))<.005
print('MOST all 7 rows agree with hit counts and charges')
proxy=rows(root+'memory/proxy.csv')
for tier,delay,power,nr,nw in [(2,1030.13,2.86,6056,2656),(3,1191.28,5.15,8183,3552)]:
 t=next(t for t in proxy if t['run']==f'dram{tier}-timed')
 assert (round(float(t['read_latency_cycles']),2),round(float(t['average_W']),2),int(t['reads_done']),int(t['writes_done']))==(delay,power,nr,nw)
 print('Timed LPDDR4 proxy',tier,delay,power,nr,nw)
assert all(int(t['writes_done'])==0 for t in proxy if 'legacy' in t['run'])
