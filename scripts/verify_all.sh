#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=== 1. Toolchain & Static Checks ==="
helios --version
helios check src/main.hl
helios test src/main.hl

echo "=== 2. Build Native Binaries ==="
mkdir -p target assets
helios build src/main.hl -o target/helios-vulkan-grid
helios build bench/bench.hl -o target/helios-bench

echo "=== 3. Dynamic Link Audit (ldd) ==="
ldd target/helios-vulkan-grid
if ldd target/helios-vulkan-grid | grep -qiE 'vulkan|cuda|stdc\+\+'; then
  echo "ERROR: Unexpected link-time GPU or C++ dependency detected!"
  exit 1
fi
echo "OK: Zero link-time Vulkan, CUDA, or C++ dependencies."

echo "=== 4. Run Core Demo (wgsl_simd fallback + Vulkan GPU) ==="
HELIOS_GPU_BACKEND=wgsl_simd ./target/helios-vulkan-grid 256
if HELIOS_GPU_BACKEND=vulkan ./target/helios-vulkan-grid 256; then
  echo "Vulkan hardware run succeeded."
else
  echo "Vulkan hardware unavailable; wgsl_simd fallback verified."
fi

echo "=== 5. Run Host Benchmarks (N=512, 5 iters) ==="
N=512
ITERS=5

run_and_measure() {
  local label="$1"
  shift
  local tmp_out
  tmp_out="$(mktemp)"
  /usr/bin/time -v "$@" >"$tmp_out" 2>&1 || true
  cat "$tmp_out" >&2
  local per_iter_ms wall_raw max_rss_kb
  per_iter_ms="$(grep -oE 'per_iter_ms=[0-9.]+' "$tmp_out" | head -n1 | cut -d= -f2 || echo "0")"
  wall_raw="$(grep 'Elapsed (wall clock) time' "$tmp_out" | awk '{print $NF}' | head -n1 || echo "0:00.00")"
  max_rss_kb="$(grep 'Maximum resident set size' "$tmp_out" | awk '{print $NF}' | head -n1 || echo "0")"
  rm -f "$tmp_out"
  echo "${per_iter_ms}|${wall_raw}|${max_rss_kb}"
}

VULKAN_STATS="$(run_and_measure "Helios Vulkan" env HELIOS_GPU_BACKEND=vulkan ./target/helios-bench "$N" "$ITERS")"
CPU_STATS="$(run_and_measure "Helios CPU" env HELIOS_GPU_BACKEND=wgsl_simd ./target/helios-bench "$N" "$ITERS")"
NUMPY_STATS="$(run_and_measure "Python NumPy" uv run --with numpy python3 bench/bench_numpy.py "$N" "$ITERS")"

BIN_BYTES="$(stat -c%s target/helios-bench)"
NUMPY_PKG_DIR="$(uv run --with numpy python3 -c 'import numpy, os; print(os.path.dirname(numpy.__file__))')"
NUMPY_MB="$(du -sm "$NUMPY_PKG_DIR" | awk '{print $1}')"
HOST_LABEL="$(uname -s) $(uname -m)"

python3 - "$VULKAN_STATS" "$CPU_STATS" "$NUMPY_STATS" "$BIN_BYTES" "$NUMPY_MB" "$N" "$ITERS" "$HOST_LABEL" <<'PYEOF'
import json
import sys
from pathlib import Path

def parse_stats(raw: str):
    per_iter_ms, wall_str, rss_kb = raw.split("|")
    # wall_str format m:ss.ss or h:mm:ss
    parts = wall_str.split(":")
    wall_s = float(parts[-1]) + (int(parts[-2]) * 60 if len(parts) >= 2 else 0)
    return {
        "per_iter_ms": float(per_iter_ms),
        "wall_time_s": wall_s,
        "max_rss_mb": int(rss_kb) / 1024.0,
    }

vulkan = parse_stats(sys.argv[1])
cpu = parse_stats(sys.argv[2])
numpy_res = parse_stats(sys.argv[3])
bin_bytes = int(sys.argv[4])
bin_mb = bin_bytes / (1024.0 * 1024.0)
numpy_mb = float(sys.argv[5])

vulkan["footprint_mb"] = bin_mb
cpu["footprint_mb"] = bin_mb
numpy_res["footprint_mb"] = numpy_mb

out = {
    "matrix_size": int(sys.argv[6]),
    "iterations": int(sys.argv[7]),
    "host_label": sys.argv[8],
    "binary_kb": round(bin_bytes / 1024.0, 1),
    "helios_vulkan": vulkan,
    "helios_cpu": cpu,
    "python_numpy": numpy_res,
}
Path("assets/bench-results.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
print("Wrote assets/bench-results.json")
PYEOF

echo "=== 6. Regenerate Visual Assets & Charts ==="
python3 scripts/generate_assets.py

echo "=== All checks, benchmarks, and asset generation completed ==="
