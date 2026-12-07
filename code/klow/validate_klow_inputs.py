#!/usr/bin/env python3
"""K-KLAUD: independent input-validation stage for the klow pathway (K-LOW check_level.py / recon15.py).

Written from the paper (writeup/N5-v3, Lemma 8.2 'lem:suff', certificate format §9.2) and K-LOW/SUFFICIENCY.md §1.
It imports NOTHING from K-LOW, K-LCHK, K-AUDIT or K-HARD (own partitions, corners, hook formula, SYT enumeration,
Miller-Rabin).  It does not evaluate any row; it validates the stored data that the klow pathway consumes, and
(optionally) the K-LOW run logs that certify them.

usage: validate_klow_inputs.py DATADIR [--p 65521] [--klow-logs DIR] [--manifest FILE] [--engine-so SO] [--json OUT]
  DATADIR       directory p<p>/ with deg8..deg14.npz and certs/cert_<lam>.json
  --klow-logs   K-LOW/logs: check lvl_*/recon15 logs cover every partition exactly as required, all ok, and that the
                archive sha256 recorded by the runs equals the sha256 of DATADIR's files
  --manifest    sha256 manifest (K-LOW/logs/inputs_klchk.sha256) to compare every data file against
  --engine-so   a klow build exporting klow_syt_codes (K-KLAUD instrumented build): compare the engine's SYT list
                for every base-kind shape with this script's own enumeration
Exit status 0 iff every check passes ("VALIDATION OK"), 2 otherwise; each failure is printed as
"FAIL [Vn] message" where Vn is the item number of the K-KLAUD task list (C.1-C.13).
"""
import argparse, glob, hashlib, json, os, re, sys, zipfile
from math import factorial
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('datadir')
ap.add_argument('--p', type=int, default=65521)
ap.add_argument('--klow-logs', default='')
ap.add_argument('--manifest', default='')
ap.add_argument('--engine-so', default='')
ap.add_argument('--json', default='')
ap.add_argument('--maxfail', type=int, default=50)
A = ap.parse_args()
P = A.p
BASE, TOP, TOPC, NBLK = 8, 14, 15, 5
FAILS = []
COUNT = {f'V{i}': 0 for i in range(1, 14)}      # number of atomic checks performed per item


def fail(code, msg):
    FAILS.append((code, msg))


def chk(code, cond, msg):
    COUNT[code] += 1
    if not cond:
        fail(code, msg)
    return bool(cond)


# ---------------- own combinatorics ----------------
def parts(n, mx=None):
    mx = n if mx is None else mx
    if n == 0:
        return [()]
    out = []
    for k in range(min(n, mx), 0, -1):
        out += [(k,) + r for r in parts(n - k, k)]
    return out


def name(lam):
    return '-'.join(str(x) for x in lam)


def corners(lam):
    return [i for i in range(len(lam)) if i == len(lam) - 1 or lam[i] > lam[i + 1]]


def remove(lam, a):
    nu = list(lam); nu[a] -= 1
    return tuple(x for x in nu if x > 0)


def hook(lam):
    conj = [sum(1 for x in lam if x > j) for j in range(lam[0])]
    h = 1
    for i, r in enumerate(lam):
        for j in range(r):
            h *= (r - j) + (conj[j] - i) - 1
    return factorial(sum(lam)) // h


def syt_codes(lam):
    """SYT enumerated by removing the LARGEST entry from an outer corner (different from the engine, which adds the
    smallest entry), returned as base-16 row-word codes (entry 1 most significant)"""
    d = sum(lam)
    out = []
    def rec(shape, suffix):
        if sum(shape) == 0:
            code = 0
            for r in suffix:
                code = code * 16 + r
            out.append(code); return
        for a in corners(shape):
            s = list(shape); s[a] -= 1
            while s and s[-1] == 0:
                s.pop()
            rec(tuple(s), [a] + suffix)
    rec(tuple(lam), [])
    return out


def is_prime(n):
    if n < 2:
        return False
    for q in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % q == 0:
            return n == q
    dd, s = n - 1, 0
    while dd % 2 == 0:
        dd //= 2; s += 1
    for b in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(b, dd, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def is_int_dtype(arr):
    return arr.dtype.kind in 'iu'


def check_spec_rows(code_prefix, where, lam, rows, width):
    """rows: 2-D integer array; letters, weight, cut points"""
    d = sum(lam)
    ok = True
    for i, sp in enumerate(rows):
        sp = [int(x) for x in sp]
        w, cu = sp[:d], sp[d:]
        ok &= chk('V7', len(sp) == width, f'{where} row {i}: width {len(sp)} != {width}')
        if len(sp) != width:
            continue
        letters_ok = all(0 <= x < len(lam) for x in w)
        ok &= chk('V8', letters_ok and tuple(w.count(t) for t in range(len(lam))) == tuple(lam),
                  f'{where} row {i}: word {w} is not of weight {name(lam)}')
        bnd = [0] + cu + [d]
        ok &= chk('V9', len(cu) == NBLK - 1 and all(bnd[t] < bnd[t + 1] for t in range(NBLK)),
                  f'{where} row {i}: cut points {cu} do not define {NBLK} nonempty blocks of a length-{d} word')
        if not ok and len(FAILS) > A.maxfail:
            return ok
    return ok


# ---------------- V12: prime and directory ----------------
dd = os.path.abspath(A.datadir)
chk('V12', is_prime(P), f'p={P} is not prime')
chk('V12', TOPC < P < 2 ** 16, f'p={P} outside (15, 2^16): the klow arithmetic bounds need p < 2^16 and p > 15')
chk('V12', os.path.basename(dd) == f'p{P}', f'directory name {os.path.basename(dd)} != p{P}')

# ---------------- V6: own SYT enumeration vs hook formula (all shapes of degree 8..15) ----------------
SYT = {}
for d in range(BASE, TOPC + 1):
    for lam in parts(d):
        f = hook(lam)
        if f <= 5000:                 # base kind is only admissible with c <= 4096 in klow; enumerate those
            cs = syt_codes(lam)
            chk('V6', len(cs) == f and len(set(cs)) == f, f'own SYT enumeration of {name(lam)}: {len(cs)} codes, '
                f'{len(set(cs))} distinct, hook formula {f}')
            SYT[lam] = sorted(cs)

# ---------------- kernel files ----------------
ST = {}        # lam -> dict(kind, K shape, ...)
for d in range(BASE, TOP + 1):
    fn = os.path.join(dd, f'deg{d}.npz')
    if not chk('V1', os.path.isfile(fn), f'missing {fn}'):
        continue
    try:
        zf = zipfile.ZipFile(fn)
        members = zf.namelist()
        Z = np.load(fn, allow_pickle=False)
    except Exception as e:
        chk('V1', False, f'{fn}: unreadable ({type(e).__name__}: {e})'); continue
    chk('V1', len(members) == len(set(members)), f'{fn}: duplicate zip members {len(members) - len(set(members))}')
    lams = parts(d)
    names = {name(l): l for l in lams}
    keys = list(Z.files)
    byshape = {}
    for k in keys:
        if not chk('V1', k.count('|') == 1, f'deg{d}: malformed key {k!r}'):
            continue
        s, fld = k.split('|')
        byshape.setdefault(s, set()).add(fld)
    chk('V1', set(byshape) == set(names), f'deg{d}: shape set differs: missing {sorted(set(names) - set(byshape))[:5]}, '
        f'extra {sorted(set(byshape) - set(names))[:5]}')
    for s in sorted(set(byshape) & set(names)):
        lam = names[s]
        req = {'K', 'specs', 'wit_rows', 'wit_cols'} | ({'corners'} if d > BASE else set())
        flds = byshape[s]
        chk('V13', flds - req <= {'kind'}, f'deg{d} {s}: unexpected fields {sorted(flds - req - {"kind"})}')
        if not chk('V1', req <= flds, f'deg{d} {s}: missing fields {sorted(req - flds)}'):
            continue
        # V3 / V2 kind
        if 'kind' in flds:
            kd = Z[s + '|kind']
            okk = chk('V3', kd.dtype.kind == 'U' and kd.shape == () and str(kd) in ('base', 'lift'),
                      f'deg{d} {s}: kind {kd!r} not a scalar string in {{base, lift}}')
            kind = str(kd) if okk else None
        else:
            kind = 'base' if d == BASE else 'lift'          # the klowpy.load_tower default
        if d == BASE:
            chk('V2', kind == 'base', f'deg8 {s}: kind {kind} (every shape of the base degree must be direct)')
        if kind is None:
            continue
        # V10 / V7 K
        K = Z[s + '|K']
        if not chk('V10', is_int_dtype(K), f'deg{d} {s}: K dtype {K.dtype} is not an integer dtype'):
            continue
        if not chk('V7', K.ndim == 2, f'deg{d} {s}: K has ndim {K.ndim}'):
            continue
        c, dim = K.shape
        if K.size:
            chk('V10', int(K.min()) >= 0 and int(K.max()) < P, f'deg{d} {s}: K entries outside [0,{P}) '
                f'(min {int(K.min())}, max {int(K.max())})')
        chk('V7', 0 <= dim <= c <= 4096, f'deg{d} {s}: K shape {K.shape} violates 0<=dim<=c<=4096')
        # V4 corners
        if d > BASE:
            cs = Z[s + '|corners']
            chk('V4', is_int_dtype(cs) and cs.ndim == 1 and [int(x) for x in cs] == corners(lam),
                f'deg{d} {s}: stored corners {cs.tolist() if cs.ndim else cs} != removable corners {corners(lam)}')
        # V6 base: c = f
        if kind == 'base':
            chk('V6', c == hook(lam), f'deg{d} {s}: base kind with c={c} != f={hook(lam)} (|SYT|)')
        # V5 lift: c = sum of stored child dims
        if kind == 'lift':
            if chk('V2', d > BASE, f'deg{d} {s}: lift kind at the base degree'):
                ch = [remove(lam, a) for a in corners(lam)]
                miss = [name(x) for x in ch if x not in ST]
                if chk('V5', not miss, f'deg{d} {s}: children {miss} not available'):
                    tot = sum(ST[x]['dim'] for x in ch)
                    chk('V5', c == tot, f'deg{d} {s}: c={c} != sum of stored child dims {tot} '
                        f'({[ST[x]["dim"] for x in ch]})')
        # specs
        S = Z[s + '|specs']
        okS = chk('V10', is_int_dtype(S), f'deg{d} {s}: specs dtype {S.dtype}') and \
            chk('V7', S.ndim == 2 and S.shape[1] == d + NBLK - 1, f'deg{d} {s}: specs shape {S.shape}, want (n,{d + 4})')
        if okS:
            check_spec_rows('V', f'deg{d} {s} specs', lam, S, d + NBLK - 1)
        # V11 witnesses
        wr, wc = Z[s + '|wit_rows'], Z[s + '|wit_cols']
        okw = chk('V10', is_int_dtype(wr) and is_int_dtype(wc), f'deg{d} {s}: witness dtype {wr.dtype}/{wc.dtype}') and \
            chk('V7', wr.ndim == 1 and wc.ndim == 1 and len(wr) == c - dim and len(wc) == c - dim,
                f'deg{d} {s}: witness lengths {wr.shape}/{wc.shape}, want c-dim={c - dim}')
        if okw:
            nS = S.shape[0] if S.ndim == 2 else 0
            chk('V11', all(0 <= int(x) < nS for x in wr) and len(set(wr.tolist())) == len(wr),
                f'deg{d} {s}: witness rows out of range [0,{nS}) or repeated')
            chk('V11', all(0 <= int(x) < c for x in wc) and len(set(wc.tolist())) == len(wc),
                f'deg{d} {s}: witness cols out of range [0,{c}) or repeated')
        ST[lam] = dict(kind=kind, c=c, dim=dim, d=d)

# ---------------- certificates ----------------
cdir = os.path.join(dd, 'certs')
lam15 = parts(TOPC)
want = {f'cert_{name(l)}.json': l for l in lam15}
have = set(os.listdir(cdir)) if os.path.isdir(cdir) else set()
chk('V1', have == set(want), f'certs/: missing {sorted(set(want) - have)[:5]}, extra {sorted(have - set(want))[:5]}')
CKEYS = {'format', 'lam', 'p', 'n', 'deg', 'base', 'tower_dir', 'corners', 'children', 'child_dims', 'D', 'rows', 'det_mod_p'}


def strict_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def no_float(o):
    raise ValueError('float in JSON')


for fn in sorted(set(want) & have):
    lam = want[fn]
    path = os.path.join(cdir, fn)
    try:
        c = json.loads(open(path).read(), parse_float=no_float, parse_constant=no_float)
    except Exception as e:
        chk('V10', False, f'{fn}: not strict-integer JSON ({e})'); continue
    if not chk('V13', isinstance(c, dict) and set(c) == CKEYS, f'{fn}: key set {sorted(c) if isinstance(c, dict) else type(c)} != {sorted(CKEYS)}'):
        continue
    chk('V1', c['lam'] == name(lam), f'{fn}: lam field {c["lam"]!r} != file name')
    chk('V12', strict_int(c['p']) and c['p'] == P, f'{fn}: p={c["p"]!r} != {P}')
    chk('V12', c['n'] == NBLK and c['deg'] == TOPC and c['format'] == 'KLCHK-cert-1', f'{fn}: n/deg/format mismatch')
    chk('V12', c['base'] == BASE, f'{fn}: base degree {c["base"]!r} != {BASE}')
    # tower_dir is producer metadata; recon15.py never reads it (it takes the data dir from argv). Require that it
    # names a directory for the same prime, so a certificate cannot claim a different archive.
    chk('V12', isinstance(c['tower_dir'], str) and os.path.basename(c['tower_dir'].rstrip('/')) == f'p{P}',
        f'{fn}: tower_dir {c["tower_dir"]!r} does not name a p{P} archive')
    chk('V4', c['corners'] == corners(lam), f'{fn}: corners {c["corners"]} != removable corners {corners(lam)}')
    ch = [remove(lam, a) for a in corners(lam)]
    chk('V13', c['children'] == [name(x) for x in ch], f'{fn}: children {c["children"]} != lam - e_a {[name(x) for x in ch]}')
    if all(x in ST for x in ch):
        dims = [ST[x]['dim'] for x in ch]
        chk('V5', c['child_dims'] == dims, f'{fn}: child_dims {c["child_dims"]} != stored deg14 dims {dims}')
        chk('V5', strict_int(c['D']) and c['D'] == sum(dims), f'{fn}: D={c["D"]} != sum of stored child dims {sum(dims)}')
    rows = c['rows']
    okr = chk('V7', isinstance(rows, list) and len(rows) == c['D'] and all(isinstance(r, list) and len(r) == TOPC + 4 for r in rows),
              f'{fn}: rows must be D={c["D"]} lists of length {TOPC + 4}')
    if okr:
        chk('V10', all(strict_int(x) for r in rows for x in r), f'{fn}: non-integer entry in rows')
        if all(strict_int(x) for r in rows for x in r):
            check_spec_rows('V', fn, lam, rows, TOPC + 4)
    chk('V10', strict_int(c['det_mod_p']) and 0 <= c['det_mod_p'] < P, f'{fn}: det_mod_p {c["det_mod_p"]!r} not in [0,p)')

# ---------------- V12: archive identity (manifest and K-LOW run logs) ----------------
files = {f'deg{d}.npz': os.path.join(dd, f'deg{d}.npz') for d in range(BASE, TOP + 1)}
files.update({f'certs/{f}': os.path.join(cdir, f) for f in sorted(have)})
cur = {k: sha(v) for k, v in files.items() if os.path.isfile(v)}
if A.manifest:
    man = {}
    for l in open(A.manifest):
        h, f = l.split()
        man[f] = h
    for k, h in cur.items():
        key = k if k in man else os.path.basename(k)
        chk('V12', man.get(key) == h, f'{k}: sha256 {h[:16]} != manifest {str(man.get(key))[:16]}')
if A.klow_logs:
    L = A.klow_logs
    loaded = []
    for f in sorted(glob.glob(os.path.join(L, 'lvl_*.jsonl'))):
        for l in open(f):
            r = json.loads(l)
            if r.get('stage') == 'loaded':
                loaded.append((os.path.basename(f), r['sha256']))
    chk('V12', bool(loaded), 'no lvl_* "loaded" records in K-LOW logs')
    for f, shas in loaded:
        for k, h in shas.items():
            chk('V12', cur.get(k) == h, f'K-LOW {f}: recorded sha256 of {k} {h[:16]} != current {str(cur.get(k))[:16]}')
    # coverage of the K-LOW level checks: every partition of 8..14 checked, every record ok, nothing else
    recs = {}
    for f in sorted(glob.glob(os.path.join(L, 'lvl_*.jsonl'))):
        for l in open(f):
            r = json.loads(l)
            if 'lam' in r:
                recs.setdefault((r['deg'], r['lam']), []).append(r)
    expect = {(d, name(l)) for d in range(BASE, TOP + 1) for l in parts(d)}
    chk('V1', set(recs) == expect, f'K-LOW lvl logs: missing {sorted(expect - set(recs))[:5]}, extra {sorted(set(recs) - expect)[:5]}')
    for key, rs in recs.items():
        chk('V1', all(r.get('ok') is True and r.get('bad') == [] for r in rs), f'K-LOW lvl log {key}: a record is not ok')
        chk('V1', len({r.get('Asha') for r in rs}) == 1, f'K-LOW lvl log {key}: records disagree on A')
        lam = tuple(int(x) for x in key[1].split('-'))
        if lam in ST:
            r = rs[-1]
            chk('V7', (r['c'], r['dim'], r['kind']) == (ST[lam]['c'], ST[lam]['dim'], ST[lam]['kind']),
                f'K-LOW lvl log {key}: (c,dim,kind) {(r["c"], r["dim"], r["kind"])} != data {(ST[lam]["c"], ST[lam]["dim"], ST[lam]["kind"])}')
    r15 = {}
    for l in open(os.path.join(L, 'recon15_c23a.jsonl')):
        r = json.loads(l)
        if 'lam' in r:
            r15.setdefault(r['lam'], []).append(r)
    chk('V1', set(r15) == {name(l) for l in lam15}, f'K-LOW recon15 log: covers {len(r15)} of 176 partitions')
    for k, rs in r15.items():
        chk('V1', len(rs) == 1 and rs[0]['ok'] is True and rs[0]['bad'] == [], f'K-LOW recon15 log {k}: {len(rs)} records / not ok')
        lam = tuple(int(x) for x in k.split('-'))
        ch = [remove(lam, a) for a in corners(lam)]
        if all(x in ST for x in ch):
            chk('V5', rs[0]['D'] == sum(ST[x]['dim'] for x in ch), f'K-LOW recon15 log {k}: D differs from data')
            chk('V11', rs[0]['D'] == 0 or rs[0]['det'] not in (0, None), f'K-LOW recon15 log {k}: det zero')

# ---------------- V6: engine SYT list vs own enumeration (optional) ----------------
if A.engine_so:
    import ctypes
    lib = ctypes.CDLL(A.engine_so)
    lib.klow_init.argtypes = [ctypes.c_longlong]
    lib.klow_add_shape.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    lib.klow_syt_codes.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    lib.klow_init(P)
    nb = 0
    for lam, info in ST.items():
        if info['kind'] != 'base':
            continue
        f = hook(lam)
        part = np.array(lam, dtype=np.int32)
        K = np.zeros((f, 0), dtype=np.uint32)
        sid = lib.klow_add_shape(len(lam), part.ctypes.data, 0, f, 0, K.ctypes.data, 1)
        if not chk('V6', sid >= 0, f'engine refused base shape {name(lam)}: {sid}'):
            continue
        out = np.zeros(f, dtype=np.uint64)
        n = lib.klow_syt_codes(sid, out.ctypes.data, f)
        chk('V6', n == f and [int(x) for x in out] == SYT[lam], f'engine SYT list of {name(lam)} differs from own enumeration')
        nb += 1
    COUNT['engine_base_shapes_compared'] = nb

res = dict(datadir=dd, p=P, checks=COUNT, failures=len(FAILS), fail_codes=sorted({c for c, _ in FAILS}),
           shapes=len(ST), certs=len(set(want) & have))
for code, msg in FAILS[:A.maxfail]:
    print(f'FAIL [{code}] {msg}')
print(json.dumps(res))
if A.json:
    json.dump(dict(res, fail_list=FAILS[:500]), open(A.json, 'w'), indent=1)
print('VALIDATION OK' if not FAILS else f'VALIDATION FAILED ({len(FAILS)} failures)')
sys.exit(0 if not FAILS else 2)
