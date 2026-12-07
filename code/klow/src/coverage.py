"""K-LOW coverage table from logs/lvl_*.jsonl (latest record per shape wins only if all records agree on ok)."""
import json, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klowpy as KP

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
recs = {}
for f in sorted(glob.glob(os.path.join(here, 'logs', 'lvl_*.jsonl'))):
    for l in open(f):
        r = json.loads(l)
        if 'lam' in r:
            recs.setdefault((r['deg'], r['lam']), []).append(r)
print('| deg | shapes | checked | C0-C5 ok | failures | base/lift | witness rows | max c | rows/s (agg) |')
print('|---|---|---|---|---|---|---|---|---|')
tot = [0, 0, 0]
for d in range(8, 15):
    lams = [KP.lstr(l) for l in KP.partitions(d)]
    have = [recs[(d, l)] for l in lams if (d, l) in recs]
    ok = sum(1 for rs in have if all(r['ok'] for r in rs))
    fail = [rs[0]['lam'] for rs in have if not all(r['ok'] for r in rs)]
    kinds = {}
    for rs in have:
        kinds[rs[-1]['kind']] = kinds.get(rs[-1]['kind'], 0) + 1
    nw = sum(rs[-1]['nwit'] for rs in have)
    tr = sum(rs[-1]['t_rows'] for rs in have)
    mc = max([rs[-1]['c'] for rs in have] or [0])
    print(f"| {d} | {len(lams)} | {len(have)} | {ok} | {fail if fail else 0} | {kinds.get('base',0)}/{kinds.get('lift',0)} | {nw} | {mc} | {nw/tr if tr else 0:.1f} |")
    tot[0] += len(lams); tot[1] += len(have); tot[2] += ok
print(f'| total | {tot[0]} | {tot[1]} | {tot[2]} | | | | | |')
