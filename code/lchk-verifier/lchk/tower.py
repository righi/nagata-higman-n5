"""K-LCHK tower: direct kernels at a low base degree, lifted kernels above, and
the Theorem-L test at the top degree.  Everything written to an output dir:

  <out>/deg<d>.npz      per shape: K (kernel basis in e_T or lifted coords), row specs,
                        witness rows/cols, det                (key prefix 'lam|')
  <out>/tower.jsonl     one JSON line per shape and degree
  <out>/certs/cert_<lam>.json   top-degree certificates (see CERTS.md)

Usage: python -m lchk.tower --p 65521 --n 5 --base 8 --top 15 --out data/p65521 --seed 11
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import time

import numpy as np

from . import eng, kcore


def lamstr(l):
    return kcore.lamstr(l)


def sha(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()[:16]


def seed_for(base_seed, p, d, lam, salt=0):
    h = hashlib.sha256(f"LCHK|{base_seed}|{p}|{d}|{lamstr(lam)}|{salt}".encode()).digest()
    return int.from_bytes(h[:8], 'little')


class Tower:
    def __init__(self, p, n, base, top, out, seed, mode=0, drop_corner=False, noproj=False,
                 log_name='tower.jsonl', margin=16):
        self.p, self.n, self.base, self.top, self.out, self.seed = p, n, base, top, out, seed
        self.mode = mode
        self.drop_corner = drop_corner
        self.noproj = noproj
        self.margin = margin
        os.makedirs(out, exist_ok=True)
        os.makedirs(os.path.join(out, 'certs'), exist_ok=True)
        self.E = eng.Engine(p, n)
        self.sid = {}       # lam -> registered final shape id
        self.dimof = {}     # lam -> kernel dim
        self.logf = open(os.path.join(out, log_name), 'a')

    def log(self, rec):
        rec['utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        rec['maxrss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
        self.logf.write(json.dumps(rec) + '\n')
        self.logf.flush()

    # --------------------------------------------------------------- base
    def do_base(self):
        d = self.base
        store = {}
        for lam in eng.partitions(d):
            t0 = time.time()
            f = kcore.num_syt(lam)
            tmp = self.E.add_base(lam)
            if d < self.n:
                K = np.eye(f, dtype=np.int64)
                res = dict(d=f, rank=0, ok=True, viol=0, det=1, wit_rows=[], wit_cols=[])
                specs = np.zeros((0, d + self.n - 1), dtype=np.int32)
            else:
                nrows = max(3 * f, f + 40)
                sd = seed_for(self.seed, self.p, d, lam)
                A, specs = self.E.rows(tmp, sd, 0, nrows, self.mode, want_specs=True, d=d)
                res = eng.certified_kernel(A.astype(np.int64), self.p)
                K = res['K']
            sid = self.E.add_base(lam, K)
            self.sid[lam] = sid
            self.dimof[lam] = K.shape[1]
            key = lamstr(lam)
            store[key + '|K'] = K.astype(np.uint32)
            store[key + '|specs'] = specs
            store[key + '|wit_rows'] = np.array(res['wit_rows'], dtype=np.int32)
            store[key + '|wit_cols'] = np.array(res['wit_cols'], dtype=np.int32)
            self.log(dict(stage='base', deg=d, lam=key, f=f, rows=int(specs.shape[0]), dim=int(K.shape[1]),
                          rank=int(res['rank']), ok=bool(res['ok']), viol=int(res['viol']), det=int(res['det']),
                          Ksha=sha(K.astype(np.uint32)), t=round(time.time() - t0, 3)))
            assert res['ok'], ('base kernel check failed', lam)
        np.savez_compressed(os.path.join(self.out, f'deg{d}.npz'), **store)

    # --------------------------------------------------------------- lift levels
    def children(self, lam):
        cs = eng.corners(lam)
        if self.drop_corner and len(cs) > 1:
            cs = cs[:-1]
        return cs, [self.sid[eng.remove(lam, a)] for a in cs]

    def lift_rows_until_stable(self, tmp, D, lam, d, extra_fresh=16, max_rounds=6):
        sd = seed_for(self.seed, self.p, d, lam)
        nrows = D + self.margin
        A, specs = self.E.rows(tmp, sd, 0, nrows, self.mode, want_specs=True, d=d)
        for rnd in range(max_rounds):
            res = eng.certified_kernel(A.astype(np.int64), self.p)
            # fresh-row monitor (not needed for soundness)
            F = self.E.rows(tmp, sd, nrows, extra_fresh, self.mode)
            fv = int(np.count_nonzero(eng.matmul_mod(F.astype(np.int64), res['K'], self.p).any(axis=1))) if res['d'] else 0
            if fv == 0:
                return A, specs, res, nrows, rnd
            more = max(D // 2, 16)
            A2, s2 = self.E.rows(tmp, sd, nrows + extra_fresh, more, self.mode, want_specs=True, d=d)
            A = np.vstack([A, F, A2])
            Fs = self.E.rows(tmp, sd, nrows, extra_fresh, self.mode, want_specs=True, d=d)[1]
            specs = np.vstack([specs, Fs, s2])
            nrows = nrows + extra_fresh + more
        res = eng.certified_kernel(A.astype(np.int64), self.p)
        return A, specs, res, nrows, max_rounds

    def do_level(self, d):
        if getattr(self, 'clear_each_level', False):
            self.E.clear_memo()
        store = {}
        tot_t = time.time()
        for lam in eng.partitions(d):
            t0 = time.time()
            cs, kids = self.children(lam)
            tmp = self.E.add_lift(lam, cs, kids)          # identity G: Psi rows
            D = self.E.D(tmp)
            if D == 0:
                K = np.zeros((0, 0), dtype=np.int64)
                specs = np.zeros((0, d + self.n - 1), dtype=np.int32)
                res = dict(rank=0, ok=True, viol=0, det=1, wit_rows=[], wit_cols=[], d=0)
                nrows, rnd = 0, 0
            else:
                A, specs, res, nrows, rnd = self.lift_rows_until_stable(tmp, D, lam, d)
                K = res['K']
            sid = self.E.add_lift(lam, cs, kids, K if D else np.zeros((0, 0), dtype=np.int64))
            self.sid[lam] = sid
            self.dimof[lam] = K.shape[1]
            key = lamstr(lam)
            store[key + '|K'] = K.astype(np.uint32)
            store[key + '|specs'] = specs.astype(np.int32)
            store[key + '|wit_rows'] = np.array(res['wit_rows'], dtype=np.int32)
            store[key + '|wit_cols'] = np.array(res['wit_cols'], dtype=np.int32)
            store[key + '|corners'] = np.array(cs, dtype=np.int32)
            self.log(dict(stage='lift', deg=d, lam=key, D=int(D), dim=int(K.shape[1]), rows=int(specs.shape[0]),
                          rank=int(res['rank']), ok=bool(res['ok']), viol=int(res['viol']), det=int(res['det']),
                          rounds=rnd, Ksha=sha(K.astype(np.uint32)), arena_mw=round(self.E.arena_words() / 1e6, 1),
                          t=round(time.time() - t0, 3)))
            assert res['ok'], ('lift kernel check failed', lam)
            lim = getattr(self, 'arena_limit_mw', 0)
            if lim and self.E.arena_words() > lim * 1e6:
                self.E.clear_memo()
                self.log(dict(stage='memo_cleared', deg=d, after=key))
        np.savez_compressed(os.path.join(self.out, f'deg{d}.npz'), **store)
        self.log(dict(stage='level_done', deg=d, t=round(time.time() - tot_t, 1)))

    def load_level(self, d):
        Z = np.load(os.path.join(self.out, f'deg{d}.npz'))
        for lam in eng.partitions(d):
            key = lamstr(lam)
            K = Z[key + '|K'].astype(np.int64)
            kind = str(Z[key + '|kind']) if (key + '|kind') in Z.files else ('base' if d == self.base else 'lift')
            if kind == 'base':
                self.sid[lam] = self.E.add_base(lam, K)
            else:
                cs, kids = self.children(lam)
                assert list(Z[key + '|corners']) == cs
                self.sid[lam] = self.E.add_lift(lam, cs, kids, K if K.size or K.shape[0] else np.zeros((0, 0), dtype=np.int64))
            self.dimof[lam] = K.shape[1]
        self.log(dict(stage='loaded', deg=d))

    def do_level_part(self, d, i, m, fmax_direct):
        sdir = os.path.join(self.out, f'shapes{d}')
        os.makedirs(sdir, exist_ok=True)
        order = list(enumerate(eng.partitions(d)))
        if getattr(self, 'level_reverse', False):
            order = order[::-1]
        for li, lam in order:
            if li % m != i:
                continue
            key = lamstr(lam)
            fn = os.path.join(sdir, key + '.npz')
            if os.path.exists(fn):
                continue
            t0 = time.time()
            f = kcore.num_syt(lam)
            cs, kids = self.children(lam)
            if f <= fmax_direct:
                kind = 'base'
                tmp = self.E.add_base(lam)
                D = f
            else:
                kind = 'lift'
                tmp = self.E.add_lift(lam, cs, kids)
                D = self.E.D(tmp)
            if D == 0:
                K = np.zeros((0, 0), dtype=np.int64)
                specs = np.zeros((0, d + self.n - 1), dtype=np.int32)
                res = dict(rank=0, ok=True, viol=0, det=1, wit_rows=[], wit_cols=[], d=0)
                rnd = 0
            else:
                A, specs, res, nrows, rnd = self.lift_rows_until_stable(tmp, D, lam, d)
                K = res['K']
            np.savez_compressed(fn + '.tmp.npz', K=K.astype(np.uint32), specs=specs.astype(np.int32),
                                wit_rows=np.array(res['wit_rows'], dtype=np.int32),
                                wit_cols=np.array(res['wit_cols'], dtype=np.int32),
                                corners=np.array(cs, dtype=np.int32), kind=np.array(kind))
            os.replace(fn + '.tmp.npz', fn)
            self.log(dict(stage='lift' if kind == 'lift' else 'direct', deg=d, lam=key, D=int(D), dim=int(K.shape[1]),
                          rows=int(specs.shape[0]), rank=int(res['rank']), ok=bool(res['ok']), viol=int(res['viol']),
                          det=int(res['det']), rounds=rnd, kind=kind, Ksha=sha(K.astype(np.uint32)),
                          arena_mw=round(self.E.arena_words() / 1e6, 1), t=round(time.time() - t0, 3)))
            assert res['ok'], ('kernel check failed', lam)
            lim = getattr(self, 'arena_limit_mw', 0)
            if lim and self.E.arena_words() > lim * 1e6:
                self.E.clear_memo()

    def merge_level(self, d):
        sdir = os.path.join(self.out, f'shapes{d}')
        store = {}
        for lam in eng.partitions(d):
            key = lamstr(lam)
            Z = np.load(os.path.join(sdir, key + '.npz'))
            for k in ('K', 'specs', 'wit_rows', 'wit_cols', 'corners', 'kind'):
                store[key + '|' + k] = Z[k]
        np.savez_compressed(os.path.join(self.out, f'deg{d}.npz'), **store)
        self.log(dict(stage='level_done', deg=d, merged=True))

    # --------------------------------------------------------------- top test
    def do_top(self, only=None, extra=10):
        d = self.top
        results = []
        order = list(eng.partitions(d))
        if getattr(self, 'top_reverse', False):
            order = order[::-1]
        cdir = getattr(self, 'claim_dir', '')
        for lam in order:
            if only and lamstr(lam) not in only:
                continue
            if cdir:
                if os.path.exists(os.path.join(self.out, 'certs', f'cert_{lamstr(lam)}.json')):
                    continue
                try:
                    os.mkdir(os.path.join(cdir, lamstr(lam)))
                except FileExistsError:
                    continue
            t0 = time.time()
            cs, kids = self.children(lam)
            tmp = self.E.add_lift(lam, cs, kids)
            D = self.E.D(tmp)
            key = lamstr(lam)
            sd = seed_for(self.seed, self.p, d, lam, salt=1)
            if D == 0:
                rk, nrows, wr, detf, detn, specs = 0, 0, [], 1, 1, np.zeros((0, d + self.n - 1), dtype=np.int32)
            else:
                nrows = D + extra
                A, specs = self.E.rows(tmp, sd, 0, nrows, self.mode, want_specs=True, d=d)
                rk = eng.rank_mod(A, self.p)
                tries = 0
                while rk < D and tries < 2:
                    more = D + 20
                    A2, s2 = self.E.rows(tmp, sd, nrows, more, self.mode, want_specs=True, d=d)
                    A = np.vstack([A, A2]); specs = np.vstack([specs, s2]); nrows += more
                    rk = eng.rank_mod(A, self.p)
                    tries += 1
                wr, detf, detn = [], None, None
                if rk == D:
                    wr, wc = eng.rank_witness(A.astype(np.int64), self.p, D)
                    assert wc == list(range(D))
                    M = A[wr, :].astype(np.int64)
                    detf = eng.det_ff(M, self.p)
                    detn = eng.det_numpy(M, self.p)
            full = (rk == D) and (D == 0 or (detf != 0 and detn == detf))
            rec = dict(stage='top', deg=d, lam=key, D=int(D), rank=int(rk), rows=int(nrows), full=bool(full),
                       det=None if detf is None else int(detf), det_numpy=None if detn is None else int(detn),
                       children={lamstr(eng.remove(lam, a)): self.dimof[eng.remove(lam, a)] for a in cs},
                       t=round(time.time() - t0, 3), arena_mw=round(self.E.arena_words() / 1e6, 1))
            self.log(rec)
            results.append(rec)
            lim = getattr(self, 'arena_limit_mw', 0)
            if lim and self.E.arena_words() > lim * 1e6:
                self.E.clear_memo()
                self.log(dict(stage='memo_cleared', deg=d, after=key))
            if full:
                cert = dict(format='KLCHK-cert-1', lam=key, p=self.p, n=self.n, deg=d, corners=cs,
                            children=[lamstr(eng.remove(lam, a)) for a in cs],
                            child_dims=[self.dimof[eng.remove(lam, a)] for a in cs], D=int(D),
                            rows=[[int(x) for x in specs[i]] for i in wr],
                            det_mod_p=int(detf) if detf is not None else 1,
                            tower_dir=os.path.abspath(self.out), base=self.base)
                with open(os.path.join(self.out, 'certs', f'cert_{key}.json'), 'w') as fh:
                    json.dump(cert, fh)
        return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--p', type=int, required=True)
    ap.add_argument('--n', type=int, default=5)
    ap.add_argument('--base', type=int, required=True)
    ap.add_argument('--top', type=int, required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed', type=int, default=11)
    ap.add_argument('--mode', type=int, default=0)
    ap.add_argument('--margin', type=int, default=16)
    ap.add_argument('--clear_each_level', action='store_true')
    ap.add_argument('--top_part', default='', help='i/m: do only the top-degree partitions with index = i mod m')
    ap.add_argument('--log_name', default='tower.jsonl')
    ap.add_argument('--level_part', default='', help='i/m: compute only degree --resume_from shapes i mod m (checkpointed), then exit')
    ap.add_argument('--fmax_direct', type=int, default=0)
    ap.add_argument('--level_reverse', action='store_true')
    ap.add_argument('--top_reverse', action='store_true')
    ap.add_argument('--claim_dir', default='')
    ap.add_argument('--merge_level', type=int, default=0)
    ap.add_argument('--arena_limit_mw', type=float, default=0, help='clear memo between shapes above this many M words')
    ap.add_argument('--resume_from', type=int, default=0, help='load stored degrees < this from --out and continue')
    a = ap.parse_args()
    T = Tower(a.p, a.n, a.base, a.top, a.out, a.seed, mode=a.mode, margin=a.margin, log_name=a.log_name)
    T.clear_each_level = a.clear_each_level
    T.level_reverse = a.level_reverse
    T.top_reverse = a.top_reverse
    T.claim_dir = a.claim_dir
    if a.claim_dir:
        os.makedirs(a.claim_dir, exist_ok=True)
    T.arena_limit_mw = a.arena_limit_mw
    T.log(dict(stage='start', p=a.p, n=a.n, base=a.base, top=a.top, seed=a.seed))
    if a.merge_level:
        T.merge_level(a.merge_level)
        return
    if a.resume_from:
        for d in range(a.base, a.resume_from):
            T.load_level(d)
        start = a.resume_from
        if a.level_part:
            i, m = map(int, a.level_part.split('/'))
            T.do_level_part(a.resume_from, i, m, a.fmax_direct)
            T.log(dict(stage='part_done', deg=a.resume_from, part=a.level_part))
            return
    else:
        T.do_base()
        start = a.base + 1
    for d in range(start, a.top):
        T.do_level(d)
    only = None
    if a.top_part:
        i, m = map(int, a.top_part.split('/'))
        only = set(lamstr(l) for k, l in enumerate(eng.partitions(a.top)) if k % m == i)
    res = T.do_top(only=only)
    nfull = sum(r['full'] for r in res)
    T.log(dict(stage='done', top=a.top, n_lam=len(res), n_full=nfull))
    print(json.dumps(dict(n_lam=len(res), n_full=nfull)))


if __name__ == '__main__':
    main()
