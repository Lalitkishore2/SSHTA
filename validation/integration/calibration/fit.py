"""Fit piecewise linear mean read response by offered load, with held-out order."""
from pathlib import Path
import os,sys,csv,shutil,tempfile,random,statistics
here=Path(__file__).resolve().parent
mem=here.parent/'memory'
sys.path.insert(0,str(mem))
os.chdir(mem)
import verify
prior=list(csv.DictReader(open('results.csv')))
ref=Path('timed.txt').read_text().splitlines()
assert ref==(here/'train/timed.txt').read_text().splitlines()
random.Random(1729).shuffle(ref)
assert [' '.join(r.split()[:2]+[str(i)]) for i,r in enumerate(ref)]==(here/'test/timed.txt').read_text().splitlines()
out=[]
with tempfile.TemporaryDirectory() as td:
 os.chdir(td)
 shutil.copytree(mem/'configs','configs')
 for n in ('lp7500','lp9600'):
  scale=8 if n=='hbm4' else 1
  def point(group,g):
   gap=g//scale
   src=here/group
   verify.lines=[s.split() for s in (src/'timed.txt').read_text().splitlines()]
   Path('out').mkdir(exist_ok=True)
   for f in (src/'out').glob(f'{n}-{gap}.*'):shutil.copy(f,'out')
   return verify.check((n,gap))[11]
  x=[4*scale,10*scale,16*scale]
  y=[point('train',16000),point('train',6400),float(next(r['mean_read_end_to_end_ns'] for r in prior if r['model']==n and int(r['gap_ps'])==4000//scale))]
  for g in (8000,5000,4000):
   rate=64000*scale/g
   i=int(rate>x[1])
   pred=y[i]+(rate-x[i])*(y[i+1]-y[i])/(x[i+1]-x[i])
   obs=point('test',g)
   out.append([n,*y,rate,pred,obs,100*abs(pred-obs)/obs])
   print(n,rate,round(pred,3),round(obs,3),round(out[-1][-1],3))
 os.chdir(here)
with open('fit.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow('model low_ns medium_ns high_ns offered_GB_s fitted_ns held_out_ns abs_error_pct'.split())
 w.writerows(out)
print('Mean absolute percentage error by scenario group')
for names in [('lp7500','lp9600')]:
 v=[r[-1] for r in out if r[0] in names]
 print(names,statistics.mean(v),max(v))
