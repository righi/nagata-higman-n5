"""K-LOW: interpretation-consistency cross-check of the K-LOW C evaluator against K-AUDIT's indep_eval.py
(byte copy indep_eval_kaudit.py, sha256 in indep_eval_kaudit.sha256) on sampled stored witness rows at
degrees 9..14 (raw lifted / e_T coordinates).  Compared entry by entry.
usage: crosscheck.py DATA LOG DEG NPER SEED [maxshapes]"""
import sys, os, json, time, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klowpy as KP
import indep_eval_kaudit as IE

ddir, logf, deg, nper, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
maxsh = int(sys.argv[6]) if len(sys.argv) > 6 else 10 ** 9
lf = open(logf, 'a')
eng = KP.Engine()
data = KP.load_tower(eng, ddir, top=deg)
ev = IE.Evaluator(KP.P)
IE.load_tower(ev, ddir, top=deg + 1)
rng = random.Random(seed)
shapes = list(KP.partitions(deg))
rng.shuffle(shapes)
n = mism = 0
for lam in shapes[:maxsh]:
    D = data[lam]
    wr = [int(x) for x in D['wit_rows']]
    if not wr:
        continue
    t0 = time.time()
    pick = rng.sample(wr, min(nper, len(wr)))
    S = D['specs'][pick]
    mine = eng.rows(lam, S)
    theirs = np.array([IE.raw_row(ev, lam, sp) for sp in S], dtype=np.int64)
    m = int(np.count_nonzero(mine != theirs))
    n += len(pick); mism += m
    lf.write(json.dumps(dict(deg=deg, lam=KP.lstr(lam), kind=D['kind'], rows=pick, ncols=int(mine.shape[1]),
                             nonzero_entries=int(np.count_nonzero(mine)), mismatches=m,
                             t=round(time.time() - t0, 1))) + '\n'); lf.flush()
    ev.clear(keep_below=deg)
    if ev.size() > 4_000_000:
        ev.clear()
lf.write(json.dumps(dict(stage='done', deg=deg, rows=n, mismatches=mism)) + '\n')
