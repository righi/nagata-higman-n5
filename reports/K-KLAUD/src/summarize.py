"""K-KLAUD: summarise instrumented / sanitizer / adversarial logs into logs/summary.json (+ printed tables)."""
import glob, json, os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(K)
SITE = {0: 'base raw acc', 1: 'base phi acc (p-row)', 2: 'base phi acc (row)', 3: 'chain product coef*v',
        4: 'chain accumulator', 5: 'coef*negDinv', 6: 'Kmul product raw*row', 7: 'Kmul accumulator', 8: 'rows mult*acc',
        9: 'rows tot', 10: 'powmod / inverse check', 11: 'leaves per raw evaluation', 12: 'SYT code', 13: 'pack key'}
NAME2 = {'base raw acc (+1/p-1)': 0, 'base phi acc (+p-row)': 1, 'base phi acc (+row)': 2, 'chain mul coef*v': 3,
         'chain acc out+=': 4, 'chain coef*negDinv': 5, 'Kmul raw*row': 6, 'Kmul acc out+=': 7, 'rows mult*acc': 8,
         'rows tot+': 9, 'powmod / inv check': 10, 'leafcount max per raw eval': 11, 'SYT code': 12, 'pack key': 13}
S = {}


def real(pattern):
    T = []
    for f in sorted(glob.glob(pattern)):
        T += [json.loads(l) for l in open(f) if '"lam"' in l]
    mx = {}
    for r in T:
        if r.get('instr'):
            for k, v in r['instr']['max'].items():
                i = NAME2.get(k, k)
                mx[i] = max(mx.get(i, 0), v)
    return dict(records=len(T), shapes=len({r['lam'] for r in T}), ok=sum(r['ok'] for r in T),
                not_ok=[r['lam'] for r in T if not r['ok']],
                Asha_equal=sum(1 for r in T if r.get('Asha_equal') is True),
                Asha_cmp_none=sum(1 for r in T if 'Asha_equal' in r and r['Asha_equal'] is None),
                Bsha_equal=sum(1 for r in T if r.get('Bsha_equal') is True),
                det_eq_stored=sum(1 for r in T if 'det' in r and r['det'] == r.get('det_stored') and r['det'] != 0),
                AK_viol=sum(r.get('AK_viol', 0) for r in T), rows=sum(r.get('rows', 0) for r in T),
                wraps=sum(r['instr']['wraps'] for r in T if r.get('instr')),
                badop=sum(r['instr']['badop'] for r in T if r.get('instr')),
                ops=sum(r['instr']['ops'] for r in T if r.get('instr')),
                err=[r['lam'] for r in T if r.get('err_flag')], max={SITE.get(k, k): v for k, v in sorted(mx.items(), key=lambda kv: str(kv[0]).zfill(3))})


for d in range(8, 16):
    S[f'instr_real_{d}'] = real(f'logs/instr/real_{d}*.jsonl')
S['instr_fmemo_10_11'] = real('logs/instr/fmemo_*.jsonl')
for d in range(8, 16):
    if glob.glob(f'logs/san/real_{d}.jsonl'):
        S[f'san_real_{d}'] = real(f'logs/san/real_{d}.jsonl')


def adv(pattern):
    T = []
    for f in sorted(glob.glob(pattern)):
        T += [json.loads(l) for l in open(f) if '"target"' in l]
    mx = [0] * 24
    for r in T:
        if r.get('instr'):
            mx = [max(a, b) for a, b in zip(mx, r['instr']['max'])]
    return dict(targets=len(T), with_ref=sum(1 for r in T if 'ref_equal' in r), ref_equal=sum(1 for r in T if r.get('ref_equal')),
                wraps=sum(r['instr']['wraps'] for r in T if r.get('instr')), badop=sum(r['instr']['badop'] for r in T if r.get('instr')),
                err=[r['target'] for r in T if r.get('err')], max={SITE[i]: mx[i] for i in SITE if mx[i]})


for f in sorted(glob.glob('logs/adv/*.jsonl')):
    S['adv_' + os.path.basename(f)[:-6]] = adv(f)
for f in sorted(glob.glob('logs/san/adv_*.jsonl')):
    S['san_' + os.path.basename(f)[:-6]] = adv(f)
# overall maxima over every instrumented run (real + adversarial)
allmax = {}
for k, v in S.items():
    if k.startswith('instr_') or k.startswith('adv_'):
        for s, m in v['max'].items():
            allmax[s] = max(allmax.get(s, 0), m)
S['overall_max_instrumented'] = allmax
S['overall_wraps'] = sum(v.get('wraps', 0) for k, v in S.items() if isinstance(v, dict) and 'wraps' in v)
S['overall_badop'] = sum(v.get('badop', 0) for k, v in S.items() if isinstance(v, dict) and 'badop' in v)
json.dump(S, open('logs/summary.json', 'w'), indent=1)
for k, v in S.items():
    if isinstance(v, dict) and 'max' in v:
        print(k, {kk: vv for kk, vv in v.items() if kk != 'max'})
print('overall max', json.dumps(allmax, indent=0))
print('wraps', S['overall_wraps'], 'badop', S['overall_badop'])
