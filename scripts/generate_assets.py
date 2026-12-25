#!/usr/bin/env python3
"""Generate README visual assets (hero.webp, hero-static.png, explainer-30s.svg, bench-comparison.svg)."""
import json
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_hero_frame(frame_idx: int, total_frames: int) -> Image.Image:
    w, h = 1200, 420
    img = Image.new("RGB", (w, h), (13, 17, 23))
    draw = ImageDraw.Draw(img)

    # Subtle background grid
    for x in range(0, w, 40):
        draw.line([(x, 0), (x, h)], fill=(22, 27, 34), width=1)
    for y in range(0, h, 40):
        draw.line([(0, y), (w, y)], fill=(22, 27, 34), width=1)

    # Border
    draw.rounded_rectangle([(12, 12), (w - 12, h - 12)], radius=16, outline=(48, 54, 61), width=2)

    f_title = load_font(38, bold=True)
    f_sub = load_font(19, bold=False)
    f_card_title = load_font(18, bold=True)
    f_card_body = load_font(15, bold=False)
    f_badge = load_font(14, bold=True)

    # Header
    draw.text((44, 34), "helios-vulkan-grid", fill=(240, 246, 252), font=f_title)
    draw.text((44, 84), "Multi-Device Vulkan Compute via dlopen  |  Helios v4.13.1  |  Zero CUDA / Zero C++", fill=(139, 148, 158), font=f_sub)

    # Top-right badge
    draw.rounded_rectangle([(930, 38), (1156, 74)], radius=8, fill=(31, 111, 235))
    draw.text((952, 47), "608 KB Native Binary", fill=(255, 255, 255), font=f_badge)

    # Three pipeline cards
    cards = [
        (44, 145, 340, 365, "1. SI-Validated Grid", ["dx: Real<meter> = 0.025m", "dt: Real<second> = 0.5s", "T:  Real<celsius> = 22.5C", "Compile-time unit safety"], (56, 139, 253)),
        (430, 145, 760, 365, "2. dlopen Multi-GPU", ["Dev 0: RTX 4060 Ti (65%)", "Dev 1: RX 6700 XT  (35%)", "Fallback: wgsl_simd f64", "Zero libvulkan link dep"], (163, 113, 247)),
        (850, 145, 1156, 365, "3. Verified Output", ["std::linalg::trace parity", "max |C_gpu - C_cpu| < 1e-3", "Native std::chart SVG", "Deterministic & reproducible"], (63, 185, 80)),
    ]

    for x0, y0, x1, y1, title, lines, accent in cards:
        draw.rounded_rectangle([(x0, y0), (x1, y1)], radius=12, fill=(22, 27, 34), outline=accent, width=2)
        draw.rectangle([(x0 + 1, y0 + 12), (x0 + 6, y1 - 12)], fill=accent)
        draw.text((x0 + 20, y0 + 18), title, fill=(240, 246, 252), font=f_card_title)
        for idx, line in enumerate(lines):
            draw.text((x0 + 20, y0 + 58 + idx * 32), line, fill=(180, 190, 200), font=f_card_body)

    # Animated pulse dots between cards
    t = frame_idx / max(total_frames, 1)
    for ax0, ax1 in [(340, 430), (760, 850)]:
        cy = 255
        draw.line([(ax0 + 6, cy), (ax1 - 6, cy)], fill=(68, 76, 86), width=3)
        px = int(ax0 + 10 + (ax1 - ax0 - 20) * ((t + 0.0) % 1.0))
        draw.ellipse([(px - 6, cy - 6), (px + 6, cy + 6)], fill=(88, 166, 255))

    # Animated progress bar inside card 2 showing 65% / 35% split
    bar_x0, bar_y0, bar_x1, bar_y1 = 450, 336, 740, 350
    draw.rounded_rectangle([(bar_x0, bar_y0), (bar_x1, bar_y1)], radius=5, fill=(33, 38, 45))
    split_x = bar_x0 + int((bar_x1 - bar_x0) * 0.65)
    pulse = int(25 * math.sin(2 * math.pi * t))
    c0 = (min(255, max(0, 56 + pulse)), min(255, max(0, 139 + pulse)), 253)
    c1 = (min(255, max(0, 163 - pulse)), 113, 247)
    draw.rounded_rectangle([(bar_x0, bar_y0), (split_x - 2, bar_y1)], radius=5, fill=c0)
    draw.rounded_rectangle([(split_x + 2, bar_y0), (bar_x1, bar_y1)], radius=5, fill=c1)

    return img


def generate_hero() -> None:
    total = 24
    frames = [render_hero_frame(i, total) for i in range(total)]
    frames[0].save(ASSETS / "hero-static.png", format="PNG")
    frames[0].save(
        ASSETS / "hero.webp",
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=80,
        loop=0,
        quality=85,
    )
    print(f"Generated {ASSETS / 'hero-static.png'} and {ASSETS / 'hero.webp'}")


def generate_explainer_svg() -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 360" width="1100" height="360">
  <defs>
    <style>
      .bg { fill: #0d1117; }
      .card { fill: #161b22; stroke: #30363d; stroke-width: 1.5; rx: 10; }
      .title { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 20px; font-weight: 700; fill: #f0f6fc; }
      .sub { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; fill: #8b949e; }
      .h { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #f0f6fc; }
      .t { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px; fill: #c9d1d9; }
      .arrow { stroke: #58a6ff; stroke-width: 2.2; fill: none; marker-end: url(#ah); }
      .arrow-g { stroke: #3fb950; stroke-width: 2.2; fill: none; marker-end: url(#ahg); }
    </style>
    <marker id="ah" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#58a6ff"/>
    </marker>
    <marker id="ahg" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#3fb950"/>
    </marker>
  </defs>
  <rect class="bg" width="1100" height="360" rx="14"/>
  <text x="32" y="40" class="title">The Idea in 30 Seconds: Single .hl Binary -&gt; dlopen Vulkan or wgsl_simd</text>
  <text x="32" y="62" class="sub">No CUDA toolkit, no C++ compiler, no Python runtime, no link-time libvulkan dependency</text>

  <!-- Step 1 -->
  <rect class="card" x="32" y="92" width="220" height="220" rx="10" style="stroke:#388bfd;"/>
  <text x="48" y="122" class="h">1. Single .hl Source</text>
  <text x="48" y="152" class="t">dx: Real&lt;meter&gt;</text>
  <text x="48" y="174" class="t">dt: Real&lt;second&gt;</text>
  <text x="48" y="196" class="t">std::gpu::</text>
  <text x="48" y="216" class="t">  matmul_multi_device</text>
  <text x="48" y="246" class="t">std::linalg::trace</text>
  <text x="48" y="276" class="t">std::chart::subplots</text>

  <path class="arrow" d="M 252 202 L 298 202"/>

  <!-- Step 2 -->
  <rect class="card" x="304" y="122" width="210" height="160" rx="10" style="stroke:#a371f7;"/>
  <text x="320" y="152" class="h">2. helios build</text>
  <text x="320" y="182" class="t">Output: 608 KB ELF</text>
  <text x="320" y="206" class="t">ldd links ONLY:</text>
  <text x="320" y="226" class="t">  libc.so.6</text>
  <text x="320" y="246" class="t">  libm.so.6 / libgcc_s</text>

  <!-- Branch arrows -->
  <path class="arrow" d="M 514 175 L 574 135"/>
  <path class="arrow-g" d="M 514 230 L 574 265"/>

  <!-- Branch A: Vulkan -->
  <rect class="card" x="580" y="88" width="260" height="106" rx="10" style="stroke:#388bfd;"/>
  <text x="596" y="114" class="h">Vulkan Path (dlopen)</text>
  <text x="596" y="138" class="t">dlopen("libvulkan.so.1")</text>
  <text x="596" y="158" class="t">Dev 0: RTX 4060 Ti (65%)</text>
  <text x="596" y="178" class="t">Dev 1: RX 6700 XT  (35%)</text>

  <!-- Branch B: wgsl_simd -->
  <rect class="card" x="580" y="214" width="260" height="106" rx="10" style="stroke:#3fb950;"/>
  <text x="596" y="240" class="h">wgsl_simd Fallback</text>
  <text x="596" y="264" class="t">Deterministic f64 SIMD</text>
  <text x="596" y="284" class="t">0.0 max error vs oracle</text>
  <text x="596" y="304" class="t">Runs on any headless CPU</text>

  <path class="arrow" d="M 840 140 L 892 185"/>
  <path class="arrow-g" d="M 840 265 L 892 215"/>

  <!-- Step 4 -->
  <rect class="card" x="898" y="122" width="170" height="160" rx="10" style="stroke:#f0883e;"/>
  <text x="914" y="152" class="h">4. Zero C Deps</text>
  <text x="914" y="182" class="t">0 MB CUDA</text>
  <text x="914" y="204" class="t">0 MB C++ SDK</text>
  <text x="914" y="226" class="t">0 MB Python</text>
  <text x="914" y="256" class="t">+ Native SVG</text>
</svg>
"""
    (ASSETS / "explainer-30s.svg").write_text(svg, encoding="utf-8")
    print(f"Generated {ASSETS / 'explainer-30s.svg'}")


def generate_bench_svg(bench_path: Path) -> None:
    if bench_path.exists():
        data = json.loads(bench_path.read_text(encoding="utf-8"))
    else:
        raise FileNotFoundError(f"Missing benchmark data JSON: {bench_path}")

    # Expected keys: helios_vulkan, helios_cpu, python_numpy
    rows = [
        ("Helios Vulkan GPU", data["helios_vulkan"], "#388bfd"),
        ("Helios CPU (wgsl_simd)", data["helios_cpu"], "#3fb950"),
        ("Python / NumPy", data["python_numpy"], "#f0883e"),
    ]

    max_compute = max(r[1]["per_iter_ms"] for r in rows) or 1.0
    max_rss = max(r[1]["max_rss_mb"] for r in rows) or 1.0
    max_footprint = max(r[1]["footprint_mb"] for r in rows) or 1.0

    def bar_width(val: float, mx: float, max_px: int = 230) -> int:
        return max(6, int((val / mx) * max_px))

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 420" width="1100" height="420">',
        '  <defs><style>',
        '    .bg { fill: #0d1117; }',
        '    .panel { fill: #161b22; stroke: #30363d; stroke-width: 1.5; }',
        '    .title { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 20px; font-weight: 700; fill: #f0f6fc; }',
        '    .sub { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; fill: #8b949e; }',
        '    .h { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #f0f6fc; }',
        '    .lbl { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; fill: #c9d1d9; }',
        '    .val { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px; fill: #f0f6fc; }',
        '  </style></defs>',
        '  <rect class="bg" width="1100" height="420" rx="14"/>',
        f'  <text x="32" y="40" class="title">Host Benchmark Comparison (N={data["matrix_size"]}x{data["matrix_size"]}, {data["iterations"]} iters)</text>',
        f'  <text x="32" y="62" class="sub">Measured on {data["host_label"]} | Binary: {data["binary_kb"]} KB | External Runtime: 0 MB (Helios) vs {data["python_numpy"]["footprint_mb"]:.1f} MB (NumPy pkg)</text>',
    ]

    panels = [
        (32, "Matmul Time / Iter (ms, lower is better)", "per_iter_ms", max_compute, "ms"),
        (384, "Peak Memory / Max RSS (MB, lower is better)", "max_rss_mb", max_rss, "MB"),
        (736, "Deployable Footprint (MB, lower is better)", "footprint_mb", max_footprint, "MB"),
    ]

    for px, ptitle, key, mx, unit in panels:
        parts.append(f'  <rect class="panel" x="{px}" y="88" width="332" height="296" rx="10"/>')
        parts.append(f'  <text x="{px + 18}" y="118" class="h">{ptitle}</text>')
        for idx, (name, metrics, color) in enumerate(rows):
            y = 156 + idx * 72
            v = metrics[key]
            bw = bar_width(v, mx)
            parts.append(f'  <text x="{px + 18}" y="{y}" class="lbl">{name}</text>')
            parts.append(f'  <rect x="{px + 18}" y="{y + 10}" width="296" height="22" rx="4" fill="#21262d"/>')
            parts.append(f'  <rect x="{px + 18}" y="{y + 10}" width="{bw}" height="22" rx="4" fill="{color}"/>')
            parts.append(f'  <text x="{px + 24}" y="{y + 26}" class="val">{v:.2f} {unit}</text>')

    parts.append('</svg>')
    (ASSETS / "bench-comparison.svg").write_text("\n".join(parts), encoding="utf-8")
    print(f"Generated {ASSETS / 'bench-comparison.svg'}")


def main() -> None:
    generate_hero()
    generate_explainer_svg()
    bench_json = ASSETS / "bench-results.json"
    if bench_json.exists():
        generate_bench_svg(bench_json)


if __name__ == "__main__":
    main()
