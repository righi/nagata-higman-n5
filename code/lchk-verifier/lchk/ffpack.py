"""ctypes binding to FFLAS-FFPACK's C interface (libffpack_c), exact mod p
over doubles (FFPACK requires p small enough for exact double arithmetic;
we use p < 2^16).  Matrices are row-major numpy float64, overwritten."""
from __future__ import annotations

import ctypes
import ctypes.util
import os
import sys

import numpy as np


def _load():
    cands = []
    env = os.environ.get('KCHK_FFPACK_LIB')
    if env:
        cands.append(env)
    pref = os.environ.get('CONDA_PREFIX') or os.path.dirname(os.path.dirname(sys.executable))
    cands.append(os.path.join(pref, 'lib', 'libffpack_c.so'))
    found = ctypes.util.find_library('ffpack_c')
    if found:
        cands.append(found)
    for c in cands:
        try:
            return ctypes.CDLL(c), c
        except OSError:
            pass
    raise OSError('libffpack_c not found; set KCHK_FFPACK_LIB')


_lib, LIBPATH = _load()
_lib.Rank_modular_double.restype = ctypes.c_size_t
_lib.Rank_modular_double.argtypes = [ctypes.c_double, ctypes.c_size_t, ctypes.c_size_t,
                                     ctypes.c_void_p, ctypes.c_size_t, ctypes.c_bool]
_lib.Det_modular_double.restype = ctypes.c_double
_lib.Det_modular_double.argtypes = [ctypes.c_double, ctypes.c_size_t,
                                    ctypes.c_void_p, ctypes.c_size_t, ctypes.c_bool]
_lib.RowRankProfile_modular_double.restype = ctypes.c_size_t
_lib.RowRankProfile_modular_double.argtypes = [ctypes.c_double, ctypes.c_size_t, ctypes.c_size_t,
                                               ctypes.c_void_p, ctypes.c_size_t,
                                               ctypes.POINTER(ctypes.POINTER(ctypes.c_size_t)),
                                               ctypes.c_int, ctypes.c_bool]
_libc = ctypes.CDLL(ctypes.util.find_library('c'))


def _check(A, p):
    assert A.dtype == np.float64 and A.flags['C_CONTIGUOUS']
    assert p < 2 ** 16
    assert A.min() >= 0 and A.max() < p, 'entries must be reduced to [0,p)'


def rank(A, p):
    """Rank mod p of A (destroyed)."""
    _check(A, p)
    m, n = A.shape
    return int(_lib.Rank_modular_double(float(p), m, n, A.ctypes.data, n, True))


def det(A, p):
    _check(A, p)
    m, n = A.shape
    assert m == n
    return int(_lib.Det_modular_double(float(p), n, A.ctypes.data, n, True))


def row_rank_profile(A, p):
    """(rank, list of row indices of a maximal independent row set)."""
    _check(A, p)
    m, n = A.shape
    ptr = ctypes.POINTER(ctypes.c_size_t)()
    r = int(_lib.RowRankProfile_modular_double(float(p), m, n, A.ctypes.data, n,
                                               ctypes.byref(ptr), 1, True))
    prof = [int(ptr[i]) for i in range(r)]
    _libc.free(ptr)
    return r, prof


_lib.RowEchelonForm_modular_float.restype = ctypes.c_size_t
_lib.RowEchelonForm_modular_float.argtypes = [ctypes.c_float, ctypes.c_size_t, ctypes.c_size_t,
                                              ctypes.c_void_p, ctypes.c_size_t,
                                              ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool,
                                              ctypes.c_int, ctypes.c_bool]


def rank_float32(A, p):
    """Rank mod p of a float32 row-major matrix (destroyed), via FFPACK
    RowEchelonForm over Modular<float>.  Exact for p < 2^12 (p^2 < 2^24)."""
    assert A.dtype == np.float32 and A.flags['C_CONTIGUOUS']
    assert p < 2 ** 12
    assert A.min() >= 0 and A.max() < p
    m, n = A.shape
    P = np.zeros(m, dtype=np.uintp)
    Q = np.zeros(n, dtype=np.uintp)
    return int(_lib.RowEchelonForm_modular_float(float(p), m, n, A.ctypes.data, n,
                                                 P.ctypes.data, Q.ctypes.data, False, 2, True))


_lib.RowEchelonForm_modular_double.restype = ctypes.c_size_t
_lib.RowEchelonForm_modular_double.argtypes = [ctypes.c_double, ctypes.c_size_t, ctypes.c_size_t,
                                               ctypes.c_void_p, ctypes.c_size_t,
                                               ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool,
                                               ctypes.c_int, ctypes.c_bool]


def rank_slab(A, p):
    """Rank mod p via FFPACK RowEchelonForm (slab-recursive LU), which needs
    less workspace (~0.5x the matrix) than Rank (~0.85x)."""
    _check(A, p)
    m, n = A.shape
    P = np.zeros(m, dtype=np.uintp)
    Q = np.zeros(n, dtype=np.uintp)
    return int(_lib.RowEchelonForm_modular_double(float(p), m, n, A.ctypes.data, n,
                                                  P.ctypes.data, Q.ctypes.data, False, 1, True))
