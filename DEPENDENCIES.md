# Pinned dependencies (as actually used)

All versions below were queried on 2026-12-06 on the machine that produced and re-checked the data. They are exactly
the versions used for the clean-room reproduction recorded in `REPRODUCTION.md`. Everything is free software.

| Component | Version | Used by |
|---|---|---|
| OS | Linux 7.0.0-44-generic x86_64 | all |
| glibc | (Ubuntu GLIBC 2.43-2ubuntu2.7) 2.43 | all |
| CPU | AMD Ryzen Threadripper 3960X 24-Core Processor | all |
| Python | 3.12.16 (conda-forge `python-3.12.16-h5f976f7_0_cpython`) | all scripts |
| numpy | 2.5.5 (conda-forge `numpy-2.5.5-py312he827f4e_1`, OpenBLAS 0.3.34) | all scripts |
| gcc | gcc (conda-forge gcc 16.2.0-7) 16.2.0 | compiling `lift.c` and `klow_v1.c` (`-O2 -shared -fPIC`) |
| SageMath | 10.10 (`sagelib-10.10-np2py312h051105f_1`) | second eliminator `sage_det.py` |
| FLINT | libflint 3.5.0 | via Sage |
| LinBox / FFLAS-FFPACK / Givaro | 1.7.1 / 2.5.0 / 4.2.1 | via Sage; FFPACK also by the original verifier (`libffpack_c`) |
| PARI/GP | 2.17.4 | via Sage (not used directly) |
| GMP | 6.3.0 | via Sage |
| pdfTeX / latexmk | pdfTeX 3.141592653-2.6-1.40.28 (TeX Live 2025/Debian) / Version 4.87 | building the manuscript |
| Macaulay2 + PieriMaps | 1.25.11 (PieriMaps v1.0); used for the PieriMaps comparison only (`reports/K-NOV2/PIERIMAPS.md`); not archived | control only |

The full conda package list of the environment is in `env/conda-packages.txt` (`conda list --export`).
To recreate the environment: `conda create -n kuzmin5 --file env/conda-packages.txt -c conda-forge`. This was not
tested from scratch; the clean room used the existing environment.

**Notes**
- The C sources are compiled from source by `scripts/01_build.sh`. The shipped binaries `*.so.original` are the
  binaries used in the original runs. They are kept for reference only and are not used by the scripts.
- Only Python standard library modules, numpy and (for `sage_det.py`) Sage are imported. FFPACK is needed only by the
  original verifier. The hardened verifier imports `lchk/ffpack.py`, which looks up `libffpack_c` in the active
  environment.
