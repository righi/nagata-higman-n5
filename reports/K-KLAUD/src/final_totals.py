"""K-KLAUD addendum: wait until no K-KLAUD run_instr.py worker is running, then append final instrumented totals
(unique shapes per degree, ok, sha-equal, wraps, bad operands, ops) to logs/instr/FINAL.txt. usage: python3 src/final_totals.py"""
import glob, json, os, subprocess, time
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(K)
while subprocess.run(['pgrep', '-f', 'python -B src/run_instr.py'], capture_output=True).stdout.strip():
    time.sleep(30)
NP = {8: 22, 9: 30, 10: 42, 11: 56, 12: 77, 13: 101, 14: 135, 15: 176}
out = [f'K-KLAUD instrumented real-data totals, {time.strftime("%Y-%m-%d %H:%M %Z")} (all workers finished)']
W = B = O = 0
for d in range(8, 16):
    T = [json.loads(l) for f in sorted(glob.glob(f'logs/instr/real_{d}*.jsonl')) for l in open(f) if '"lam"' in l]
    by = {}
    for r in T: by.setdefault(r['lam'], []).append(r)
    ok = sum(all(x['ok'] for x in rs) for rs in by.values())
    eq = sum(any(x.get('Asha_equal') or x.get('Bsha_equal') for x in rs) for rs in by.values())
    d0 = sum(any(x.get('D') == 0 for x in rs) for rs in by.values())
    w = sum(x['instr']['wraps'] for x in T if x.get('instr')); b = sum(x['instr']['badop'] for x in T if x.get('instr'))
    o = sum(x['instr']['ops'] for x in T if x.get('instr')); W += w; B += b; O += o
    out.append(f'degree {d}: {len(by)}/{NP[d]} shapes evaluated, {ok} ok, {eq} sha-equal to K-LOW log' +
               (f', {d0} with D=0' if d == 15 else '') + f', wraps {w}, bad operands {b}, ops {o}')
out.append(f'TOTAL wraps {W}, bad operands {B}, checked ops {O}')
open('logs/instr/FINAL.txt', 'a').write('\n'.join(out) + '\n')
print('\n'.join(out))
