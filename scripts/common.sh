# Common settings for the reproduction scripts.  Source from a script in scripts/.
# All paths are relative to the archive root (ROOT); nothing outside the archive is read.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
PY=${PY:-python3}
# CPUS: space-separated list of CPU ids, one per worker (default: 4 workers, no pinning).
# MEMMAX: per-process memory limit via systemd-run (e.g. 14G); empty = no limit.
# NICE: nice level (default 12).
NICE=${NICE:-12}
launch() {  # launch <cpu-or-empty> <memmax-or-empty> cmd...
  local cpu=$1 mem=$2; shift 2
  local pre=()
  if [ -n "$mem" ] && command -v systemd-run >/dev/null 2>&1; then pre+=(systemd-run --user --scope -q -p MemoryMax=$mem); fi
  if [ -n "$cpu" ]; then pre+=(taskset -c "$cpu"); fi
  "${pre[@]}" nice -n "$NICE" "$@"
}
stamp() { date -u +%FT%TZ; }
cpu_list() {  # sets array CPU from $CPUS, or NW (default 4) unpinned workers
  if [ -n "$CPUS" ]; then CPU=($CPUS); else CPU=(); for ((i=0; i<${NW:-4}; i++)); do CPU+=(""); done; fi
}
