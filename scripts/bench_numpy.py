#!/usr/bin/env python3
"""NumPy baseline benchmark matching Helios physics_grid matrix generation + matmul."""
import sys
import time
import numpy as np


def build_coupling_matrix(n: int, phase_shift: float) -> np.ndarray:
    dx = 0.025
    dt = 0.5
    base_k = 22.5 + 273.15
    temp_norm = base_k / 300.0
    fo = 0.00012 * dt / (dx * dx)
    i = np.arange(1, n + 1, dtype=np.float64)[:, None]
    j = np.arange(1, n + 1, dtype=np.float64)[None, :]
    angle = i * 0.13 + j * 0.07 + phase_shift
    return (np.sin(angle) * 0.5 + temp_norm) * (1.0 + fo * 0.01)


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    a = build_coupling_matrix(n, 0.0)
    b = build_coupling_matrix(n, 1.25)

    _ = a @ b  # warmup
    t0 = time.perf_counter()
    c = a
    for _ in range(iters):
        c = a @ b
    t1 = time.perf_counter()
    total_ms = (t1 - t0) * 1000.0
    per_iter_ms = total_ms / iters
    tr = float(np.trace(c))
    print(f"N={n} iters={iters} total_ms={total_ms:.6f} per_iter_ms={per_iter_ms:.6f} trace={tr:.6f}")


if __name__ == "__main__":
    main()
