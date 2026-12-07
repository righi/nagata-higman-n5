"""K-KLAUD corruption suite for validate_klow_inputs.py.
Each case builds tests/tmp/<case>/p65521/ (symlinks to the real p65521 files, except the one file that is replaced
by a corrupted copy), runs the validator with the real K-LOW logs and manifest, and checks that it exits 2 and reports
the expected item code.  Case 'control' is an unmodified symlink copy and must pass (exit 0).
usage: python -B tests/run_corrupt.py
"""
import json, os, shutil, subprocess, sys, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KK = os.path.dirname(HERE)
R2 = os.path.dirname(KK)
SRC = os.path.join(R2, 'K-LCHK', 'data', 'p65521')
TMP = os.path.join(HERE, 'tmp')
VAL = os.path.join(KK, 'validate_klow_inputs.py')
LOGS = os.path.join(R2, 'K-LOW', 'logs')
MAN = os.path.join(LOGS, 'inputs_klchk.sha256')
P = 65521


def setup(case, dirname='p65521'):
    root = os.path.join(TMP, case)
    if os.path.exists(root):
        shutil.rmtree(root)
    dd = os.path.join(root, dirname)
    os.makedirs(os.path.join(dd, 'certs'))
    for d in range(8, 15):
        os.symlink(os.path.join(SRC, f'deg{d}.npz'), os.path.join(dd, f'deg{d}.npz'))
    for f in os.listdir(os.path.join(SRC, 'certs')):
        os.symlink(os.path.join(SRC, 'certs', f), os.path.join(dd, 'certs', f))
    return dd


def npz_edit(dd, d, fn):
    path = os.path.join(dd, f'deg{d}.npz')
    Z = np.load(path, allow_pickle=False)
    arr = {k: Z[k] for k in Z.files}
    fn(arr)
    os.unlink(path)
    np.savez_compressed(path, **arr)


def cert_edit(dd, lam, fn, raw=None):
    path = os.path.join(dd, 'certs', f'cert_{lam}.json')
    c = json.load(open(path))
    os.unlink(path)
    if fn is None:
        return
    fn(c)
    txt = json.dumps(c) if raw is None else raw(json.dumps(c))
    open(path, 'w').write(txt)


def setk(arr, k, v):
    arr[k] = v


CASES = []
def case(name, item, expect, desc):
    def deco(f):
        CASES.append((name, item, expect, desc, f)); return f
    return deco


@case('control', '-', None, 'unmodified symlink copy')
def _(dd): pass

# ---- V1 partitions / coverage
@case('v1_drop_shape', 1, 'V1', 'deg12: all arrays of shape 5-4-2-1 removed')
def _(dd): npz_edit(dd, 12, lambda a: [a.pop(k) for k in list(a) if k.startswith('5-4-2-1|')])
@case('v1_extra_shape', 1, 'V1', 'deg11: arrays for a non-partition key 3-4-4 added')
def _(dd): npz_edit(dd, 11, lambda a: [setk(a, '3-4-4|' + f, a['4-4-3|' + f]) for f in ('K', 'specs', 'wit_rows', 'wit_cols', 'corners')])
@case('v1_dup_member', 1, 'V1', 'deg9: a second zip member with the same name 4-3-1-1|K.npy appended')
def _(dd):
    path = os.path.join(dd, 'deg9.npz'); data = open(path, 'rb').read(); os.unlink(path); open(path, 'wb').write(data)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        with zipfile.ZipFile(path, 'a') as z:
            z.writestr('4-3-1-1|K.npy', zipfile.ZipFile(os.path.join(SRC, 'deg9.npz')).read('4-2-2-1|K.npy'))
@case('v1_missing_cert', 1, 'V1', 'certs: cert_5-4-3-2-1.json removed')
def _(dd): cert_edit(dd, '5-4-3-2-1', None)
@case('v1_cert_lam_field', 1, 'V1', 'cert_9-3-3.json: lam field says 9-3-2-1')
def _(dd): cert_edit(dd, '9-3-3', lambda c: setk(c, 'lam', '9-3-2-1'))

# ---- V2 base degree direct
@case('v2_deg8_lift', 2, 'V2', 'deg8: shape 5-3 given kind=lift (+corners)')
def _(dd): npz_edit(dd, 8, lambda a: (setk(a, '5-3|kind', np.array('lift')), setk(a, '5-3|corners', np.array([0, 1], np.int32))))

# ---- V3 kinds
@case('v3_bad_kind', 3, 'V3', "deg14: kind of 10-2-1-1 = 'direct'")
def _(dd): npz_edit(dd, 14, lambda a: setk(a, '10-2-1-1|kind', np.array('direct')))
@case('v3_kind_array', 3, 'V3', "deg14: kind of 5-4-3-2 stored as 1-element array ['lift']")
def _(dd): npz_edit(dd, 14, lambda a: setk(a, '5-4-3-2|kind', np.array(['lift'])))

# ---- V4 corners
@case('v4_corners_reversed', 4, 'V4', 'deg11: corners of 4-3-2-1-1 reversed')
def _(dd): npz_edit(dd, 11, lambda a: setk(a, '4-3-2-1-1|corners', a['4-3-2-1-1|corners'][::-1].copy()))
@case('v4_cert_corner_missing', 4, 'V4', 'cert_5-4-3-2-1.json: last corner dropped')
def _(dd): cert_edit(dd, '5-4-3-2-1', lambda c: setk(c, 'corners', c['corners'][:-1]))

# ---- V5 child dims
@case('v5_child_dim', 5, 'V5', 'deg12: one column dropped from K of 4-3-2-1-1-1 (its parents at deg13 no longer match)')
def _(dd): npz_edit(dd, 12, lambda a: setk(a, '4-3-2-1-1-1|K', a['4-3-2-1-1-1|K'][:, :-1].copy()))
@case('v5_cert_child_dims', 5, 'V5', 'cert_6-3-3-2-1.json: child_dims[0] += 1')
def _(dd): cert_edit(dd, '6-3-3-2-1', lambda c: c['child_dims'].__setitem__(0, c['child_dims'][0] + 1))
@case('v5_cert_D', 5, 'V5', 'cert_7-4-2-2.json: D += 1')
def _(dd): cert_edit(dd, '7-4-2-2', lambda c: setk(c, 'D', c['D'] + 1))

# ---- V6 SYT / base coordinates
@case('v6_base_rows', 6, 'V6', 'deg14: base shape 10-2-1-1 K with one row removed (c = f-1)')
def _(dd): npz_edit(dd, 14, lambda a: setk(a, '10-2-1-1|K', a['10-2-1-1|K'][:-1].copy()))
@case('v6_deg8_rows', 6, 'V6', 'deg8: base shape 4-2-1-1 K with a duplicated row (c = f+1)')
def _(dd): npz_edit(dd, 8, lambda a: setk(a, '4-2-1-1|K', np.vstack([a['4-2-1-1|K'], a['4-2-1-1|K'][:1]])))

# ---- V7 matrix shapes
@case('v7_spec_width', 7, 'V7', 'deg10: specs of 4-3-2-1 get an extra column')
def _(dd): npz_edit(dd, 10, lambda a: setk(a, '4-3-2-1|specs', np.hstack([a['4-3-2-1|specs'], a['4-3-2-1|specs'][:, -1:]])))
@case('v7_K_1d', 7, 'V7', 'deg13: K of 4-3-2-2-1-1 flattened to 1-D')
def _(dd): npz_edit(dd, 13, lambda a: setk(a, '4-3-2-2-1-1|K', a['4-3-2-2-1-1|K'].ravel().copy()))
@case('v7_witcols_len', 7, 'V7', 'deg12: wit_cols of 3-3-2-2-1-1 truncated by one')
def _(dd): npz_edit(dd, 12, lambda a: setk(a, '3-3-2-2-1-1|wit_cols', a['3-3-2-2-1-1|wit_cols'][:-1].copy()))
@case('v7_cert_rowlen', 7, 'V7', 'cert_8-4-2-1.json: one row shortened to 18 entries')
def _(dd): cert_edit(dd, '8-4-2-1', lambda c: c['rows'].__setitem__(0, c['rows'][0][:18]))

# ---- V8 multidegree
@case('v8_weight', 8, 'V8', 'deg13: one letter of a witness spec of 5-3-2-1-1-1 changed (weight broken)')
def _(dd):
    def f(a):
        S = a['5-3-2-1-1-1|specs'].copy(); i = int(a['5-3-2-1-1-1|wit_rows'][0]); S[i, 0] = (S[i, 0] + 1) % 6; a['5-3-2-1-1-1|specs'] = S
    npz_edit(dd, 13, f)
@case('v8_cert_letter', 8, 'V8', 'cert_11-4.json: a letter set to 2 (>= l(lambda)=2)')
def _(dd): cert_edit(dd, '11-4', lambda c: c['rows'][0].__setitem__(0, 2))

# ---- V9 cut points
@case('v9_equal_cuts', 9, 'V9', 'deg11: witness spec of 3-3-2-2-1 with c1 = c2')
def _(dd):
    def f(a):
        S = a['3-3-2-2-1|specs'].copy(); i = int(a['3-3-2-2-1|wit_rows'][0]); S[i, 12] = S[i, 11]; a['3-3-2-2-1|specs'] = S
    npz_edit(dd, 11, f)
@case('v9_cert_cut_end', 9, 'V9', 'cert_9-3-3.json: c4 = 15 (empty last block)')
def _(dd): cert_edit(dd, '9-3-3', lambda c: c['rows'][0].__setitem__(18, 15))

# ---- V10 entries in [0,p)
@case('v10_K_eq_p', 10, 'V10', 'deg12: one K entry of 4-3-2-1-1-1 set to p')
def _(dd):
    def f(a):
        K = a['4-3-2-1-1-1|K'].copy(); K[0, 0] = P; a['4-3-2-1-1-1|K'] = K
    npz_edit(dd, 12, f)
@case('v10_K_float', 10, 'V10', 'deg9: K of 4-3-1-1 stored as float64')
def _(dd): npz_edit(dd, 9, lambda a: setk(a, '4-3-1-1|K', a['4-3-1-1|K'].astype(np.float64)))
@case('v10_K_negative', 10, 'V10', 'deg10: K of 3-3-2-1-1 as int64 with one entry -1')
def _(dd):
    def f(a):
        K = a['3-3-2-1-1|K'].astype(np.int64); K[1, 0] = -1; a['3-3-2-1-1|K'] = K
    npz_edit(dd, 10, f)
@case('v10_cert_det', 10, 'V10', 'cert_6-3-3-2-1.json: det_mod_p = p')
def _(dd): cert_edit(dd, '6-3-3-2-1', lambda c: setk(c, 'det_mod_p', P))
@case('v10_cert_float', 10, 'V10', 'cert_7-4-2-2.json: a row entry written as 1.0')
def _(dd):
    import re
    cert_edit(dd, '7-4-2-2', lambda c: None, raw=lambda s: re.sub(r'"rows": \[\[(\d+)', r'"rows": [[\1.0', s, count=1))

# ---- V11 witness indices
@case('v11_witrow_range', 11, 'V11', 'deg12: a witness row index of 4-4-2-1-1 set to #specs')
def _(dd):
    def f(a):
        w = a['4-4-2-1-1|wit_rows'].copy(); w[0] = a['4-4-2-1-1|specs'].shape[0]; a['4-4-2-1-1|wit_rows'] = w
    npz_edit(dd, 12, f)
@case('v11_witcol_dup', 11, 'V11', 'deg13: wit_cols of 4-3-3-2-1 with a repeated index')
def _(dd):
    def f(a):
        w = a['4-3-3-2-1|wit_cols'].copy(); w[1] = w[0]; a['4-3-3-2-1|wit_cols'] = w
    npz_edit(dd, 13, f)

# ---- V12 prime / archive identity
@case('v12_cert_prime', 12, 'V12', 'cert_5-4-3-2-1.json: p = 65519')
def _(dd): cert_edit(dd, '5-4-3-2-1', lambda c: setk(c, 'p', 65519))
@case('v12_archive_changed', 12, 'V12', 'deg9.npz: a valid extra (non-witness) spec row appended to 4-3-1-1; data still well-formed, but the archive is not the one K-LOW checked')
def _(dd): npz_edit(dd, 9, lambda a: setk(a, '4-3-1-1|specs', np.vstack([a['4-3-1-1|specs'], a['4-3-1-1|specs'][-1:]])))
# (note: re-saving deg9.npz with identical arrays reproduces the original bytes exactly -- np.savez_compressed is
#  deterministic -- so an unchanged re-save is NOT a different archive.)
@case('v12_dirname', 12, 'V12', 'unmodified data in a directory named p65519', )
def _(dd): pass
@case('v12_tower_dir', 12, 'V12', 'cert_9-3-3.json: tower_dir names .../p65519')
def _(dd): cert_edit(dd, '9-3-3', lambda c: setk(c, 'tower_dir', c['tower_dir'][:-5] + '65519'))

# ---- V13 redirection
@case('v13_cert_children', 13, 'V13', 'cert_6-3-3-2-1.json: children[0] replaced by another partition of 14 with the same dim slot')
def _(dd): cert_edit(dd, '6-3-3-2-1', lambda c: c['children'].__setitem__(0, '6-3-3-1-1'))
@case('v13_cert_extra_key', 13, 'V13', "cert_8-4-2-1.json: extra key 'K' (an embedded basis)")
def _(dd): cert_edit(dd, '8-4-2-1', lambda c: setk(c, 'K', [[1]]))
@case('v13_npz_extra_field', 13, 'V13', "deg14: extra array '5-4-3-2|basis'")
def _(dd): npz_edit(dd, 14, lambda a: setk(a, '5-4-3-2|basis', a['5-4-3-2|K']))


if __name__ == '__main__':
    os.makedirs(TMP, exist_ok=True)
    out = open(os.path.join(HERE, 'results.jsonl'), 'w')
    os.makedirs(os.path.join(HERE, 'logs'), exist_ok=True)
    npass = 0
    for name, item, expect, desc, f in CASES:
        dd = setup(name, 'p65519' if name == 'v12_dirname' else 'p65521')
        f(dd)
        r = subprocess.run([sys.executable, '-B', VAL, dd, '--p', str(P), '--klow-logs', LOGS, '--manifest', MAN],
                           capture_output=True, text=True)
        open(os.path.join(HERE, 'logs', f'{name}.log'), 'w').write(r.stdout + r.stderr)
        last = [l for l in r.stdout.splitlines() if l.startswith('{')]
        codes = json.loads(last[-1])['fail_codes'] if last else None
        if expect is None:
            good = r.returncode == 0
        else:
            good = r.returncode == 2 and codes is not None and expect in codes
        npass += good
        rec = dict(case=name, item=item, desc=desc, expected=('pass' if expect is None else f'reject with {expect}'),
                   rc=r.returncode, fail_codes=codes, as_expected=good)
        out.write(json.dumps(rec) + '\n'); out.flush()
        print(json.dumps(rec))
    print(f'SUITE: {npass}/{len(CASES)} as expected')
