<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/hero-static.png">
  <img src="assets/hero.webp" alt="helios-vulkan-grid: Multi-Device Vulkan Compute via dlopen">
</picture>

# helios-vulkan-grid

Standalone showcase demonstrating **Helios v4.13.1** executing real multi-device Vulkan GPU compute via runtime `dlopen` (`libvulkan.so.1`) — with **zero CUDA toolkits**, **zero C++ dependencies**, **compile-time SI unit validation**, **bit-exact CPU/linalg verification**, and **native SVG chart generation**.

---

## The Idea in 30 Seconds

![The Idea in 30 Seconds](assets/explainer-30s.svg)

A single `.hl` program compiles to a **607 KB** native ELF binary (`ldd` links only `libc.so.6`, `libm.so.6`, and `libgcc_s.so.1`). At runtime:

- With `HELIOS_GPU_BACKEND=vulkan`, Helios dynamically loads `libvulkan.so.1` via `dlopen` and dispatches SPIR-V compute shaders across heterogeneous GPUs (e.g., **NVIDIA GeForce RTX 4060 Ti** at 65% + **AMD Radeon RX 6700 XT** at 35%).
- Without Vulkan hardware (or with `HELIOS_GPU_BACKEND=wgsl_simd`), it falls back deterministically to `wgsl_simd` (`f64` CPU SIMD with `0.0` error against the CPU oracle).

---

## Core Pipeline (`src/`)

- [`src/physics_grid.hl`](src/physics_grid.hl): Compile-time SI unit validation (`Real<meter>`, `Real<second>`, `Real<celsius>`, `Real<kelvin>`, `Real<radian>`) for physical coupling matrices. Mixing incompatible units fails at compile time.
- [`src/gpu_grid.hl`](src/gpu_grid.hl): Weighted multi-device dispatch via `std::gpu::matmul_multi_device` with deterministic fallback to `std::gpu::matmul` (`wgsl_simd`), plus a CPU oracle and `max_abs_diff` verifier.
- [`src/main.hl`](src/main.hl): End-to-end driver, `std::linalg::trace` parity verification, native `std::chart::subplots` SVG generation (`assets/device-throughput.svg`), and unit tests (`helios test src/main.hl`).
- [`bench/bench.hl`](bench/bench.hl) & [`bench/bench_numpy.py`](bench/bench_numpy.py): Benchmark harnesses used by `./scripts/verify_all.sh`.

```rust
// Compile-time SI unit validation: mixing meter and second is a compile error.
let dx: Real<meter> = 0.025meter;
let dt: Real<second> = 0.5second;
let temp_c: Real<celsius> = 22.5celsius;

let a: List<List<Real>> = physics_grid::build_coupling_matrix(n, dx, dt, temp_c, 0.0);
let b: List<List<Real>> = physics_grid::build_coupling_matrix(n, dx, dt, temp_c, 1.25);

// Weighted multi-GPU dispatch: 65% Device 0 (RTX 4060 Ti), 35% Device 1 (RX 6700 XT).
let c_multi: List<List<Real>> = gpu_grid::run_multi_device_or_fallback(a, b, [0, 1], [65.0, 35.0]);
let trace_gpu: Real = std::linalg::trace(c_multi);
```

---

## Native Device Throughput & Partition Balance

Generated directly by Helios (`std::chart::subplots` + `std::chart::to_svg_bar`):

![Device Throughput and Partition Balance](assets/device-throughput.svg)

---

## Empirical Host Benchmark (`N = 512x512`, 5 iterations + 1 warmup)

All measurements below were captured on the same `Linux x86_64` host (NVIDIA GeForce RTX 4060 Ti + AMD Radeon RX 6700 XT):

![Host Benchmark Comparison](assets/bench-comparison.svg)

| Runtime | Compute / Iter | Process Wall Time | Max RSS | Binary Size | External Runtime Footprint |
| --- | --- | --- | --- | --- | --- |
| **Helios Vulkan GPU** (`dlopen`, `[0,1]` 65/35) | `18.22 ms` | `0.29 s` | `182.2 MB` | `607 KB` | `0 MB` (`dlopen` system `libvulkan.so.1`) |
| **Helios CPU** (`wgsl_simd` `f64`) | `24.18 ms` | `0.17 s` | `40.6 MB` | `607 KB` | `0 MB` |
| **Python 3.13 / NumPy 2.5.5** (OpenBLAS) | `11.05 ms` | `0.18 s` | `44.7 MB` | N/A (script) | `33.0 MB` (`numpy` wheel + Python) |

> **Notes on real host behavior:**
> - At `256x256`, Helios Multi-GPU Vulkan runs in `4.57 ms` vs `745.00 ms` for the scalar Helios CPU oracle (~163x faster), with `max |C_gpu - C_cpu| = 0.000239` (`f32` SPIR-V) and `0.0` under `wgsl_simd` (`f64`).
> - At `512x512`, per-call `List<List<Real>>` host-device marshaling dominates Vulkan dispatch (`18.22 ms/iter`), while still outperforming `wgsl_simd` (`24.18 ms/iter`) and shipping as a single `607 KB` binary with zero external runtime dependencies.

---

## Reproducibility

Run the full verification suite — type/effect checks, unit tests, `ldd` audit, Vulkan & `wgsl_simd` runs, 3-way host benchmarks, and asset/chart regeneration:

```bash
./scripts/verify_all.sh
```

Or run the binary directly:

```bash
helios build src/main.hl -o target/helios-vulkan-grid
HELIOS_GPU_BACKEND=vulkan ./target/helios-vulkan-grid 256
HELIOS_GPU_BACKEND=wgsl_simd ./target/helios-vulkan-grid 256
```
