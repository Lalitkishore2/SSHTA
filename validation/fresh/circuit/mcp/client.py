import sys,json,subprocess
from pathlib import Path
import re
Path('45nm_HP_rdss.lib').write_text(re.sub(r'^(\.model\s+)(nmos|pmos)\b',lambda m:m[1]+'RDSS_'+m[2].upper(),Path('45nm_HP.pm').read_text(),flags=re.I|re.M))
proc=subprocess.Popen([sys.executable,'-m','ltspice_mcp'],stdin=-1,stdout=-1,text=True,encoding='utf8')
def call(name,args={},i=1):
 obj=dict(jsonrpc="2.0",method=name,params=args)
 if i:obj['id']=i
 proc.stdin.write(json.dumps(obj)+'\n');proc.stdin.flush()
 if i:
  while True:
   row=json.loads(proc.stdout.readline())
   if row.get('id')==i:return row.get('result',row)
print(call('initialize',dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="PaperQA",version="1.0"))).get('serverInfo'))
call('notifications/initialized',{},0)
tools={t['name']:t for t in call('tools/list',{},2)['tools']}
Path('tools.json').write_text(json.dumps(tools))
for i,(name,args) in enumerate([('verify_circuit',dict(path='14t_rdss_active.asc',render=True)),('run_experiments',dict(circuits=[dict(path='14t_rdss_active.asc'),dict(path='14t_rdss_retention.cir')]))],3):
 out=call('tools/call',dict(name=name,arguments=args),i)
 result=out.get('structuredContent',out.get('content',out))
 Path(name+'.json').write_text(json.dumps(result,indent=2))
 print(name,str(result)[:370])
proc.stdin.close();proc.wait(timeout=30)
