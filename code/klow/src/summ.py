import json,sys
for f in sys.argv[1:]:
    R=[json.loads(l) for l in open(f)]
    S=[r for r in R if 'lam' in r]
    tr=sum(r['t_rows'] for r in S); nw=sum(r['nwit'] for r in S)
    print(f,len(S),'ok',sum(r['ok'] for r in S),'bad',[(r['lam'],r['bad']) for r in S if not r['ok']][:5],'trows',round(tr,1),'tdet',round(sum(r['t_det'] for r in S),1),'witrows',nw,'rows/s',round(nw/tr,2) if tr else None,'maxrss',max(r['maxrss_mb'] for r in R),'done' if R[-1].get('stage')=='done' else '')
