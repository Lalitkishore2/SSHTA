import ramulator as r
import math,json,pathlib
out=pathlib.Path('configs')
out.mkdir(exist_ok=True)
for name,rate,rank,variation in [('lp7466',7466,2,0),('lp7500',7500,2,0),('lp7500slow',7500,2,1),('lp9600',9600,1,0),('lp9600slow',9600,1,1)]:
 if rank:
    base=r.dram.LPDDR5
    params=base.timing_presets['LPDDR5_6400'].copy()
    t=round(8000000/rate)
    # Keep minimum timing intervals for the 6400 model when no target table value is available.
    for k in ('nRAS','nWR','nRTP','nWTRS','nWTRL'):
        params[k]=math.ceil(params[k]*1250/t)
    params.update(rate=rate,tCK_ps=t,nCL=25 if rate==9600 else 20,nCWL=24 if rate==9600 else 19,nRCD=math.ceil(18000/t),nRP=math.ceil(18000/t),nRPab=math.ceil(21000/t))
    if variation:
        for k in ('nRAS','nWR','nRTP','nWTRS','nWTRL'):
            params[k]=math.ceil(params[k]*1.2)
    params['nRC']=params['nRAS']+params['nRP']
    base.timing_presets[name]=params
    density={}
    dram=base(org_preset='LPDDR5_16Gb_x16',timing_preset=name,rank=rank,**density)
    Controller=r.controller.LPDDR5
 else:
    dram=r.dram.HBM4(org_preset='HBM4_32Gb_4Hi',timing_preset='HBM4_8000Mbps'+('_folded_banks_baseline' if variation else ''))
    Controller=r.controller.HBM34
 ctrl=Controller(dram=dram,scheduler=r.scheduler.FRFCFS(),refresh_manager=r.refresh_manager.AllBank(),row_policy=r.row_policy.Open(),addr_mapper=r.addr_mapper.RoBaRaCoCh())
 mem=r.memory_system.GenericDRAM(clock_ratio=1,controllers=[ctrl]*(8 if rank else 32),channel_mapper=r.channel_mapper.CacheLineInterleave())
 data={'frontend':r.frontend.External(clock_ratio=1).to_config(),'memory_system':mem.to_config()}
 (out/(name+'.json')).write_text(json.dumps(data))
 (out/(name+'.parameters.json')).write_text(json.dumps(dram.resolve(),indent=2))
 print(name,dram.resolve()[1]['tCK_ps'],len(data['memory_system']['controllers']))
