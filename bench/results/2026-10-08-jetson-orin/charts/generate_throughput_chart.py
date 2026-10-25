#!/usr/bin/env python3
"""Plot the recorded 557-token Coder IQ1_M throughput by context."""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
MATRIX = HERE.parent / "rebased-context-sweep" / "matrix.json"
OUT = HERE / "coder-iq1m-context-throughput.svg"
CONTEXTS = [1024, 2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144]
LABELS = ["1K", "2K", "4K", "8K", "16K", "32K", "64K", "128K", "256K"]
COLORS = {"baseline": "#52677e", "rebased": "#087f8c"}


def get_data():
    matrix = json.loads(MATRIX.read_text())
    result = {}
    for cell in matrix["cells"]:
        if cell["context_limit"] not in CONTEXTS:
            continue
        rows = [r["response"] for r in cell["requests"]
                if r.get("task") == "throughput" and r.get("round", 99) < 99
                and r["response"].get("usage", {}).get("prompt_tokens") == 557]
        result[(cell["label"], cell["context_limit"])] = (
            statistics.median(r["timings"]["prompt_per_second"] for r in rows),
            statistics.median(r["timings"]["predicted_per_second"] for r in rows),
        ) if rows else None
    return result


def main():
    data = get_data()
    W, H, L, R = 1000, 690, 90, 965
    panels = [("Prompt processing", 0, 70, 110, 340),
              ("Token generation", 1, 25, 415, 630)]
    labels = [("Original 0.1.40.3 baseline", "baseline"),
              ("0.1.41 rebased Orin port", "rebased")]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#202124}.title{font-size:24px;font-weight:700}.sub{font-size:14px;fill:#555}.panel{font-size:16px;font-weight:700}.tick{font-size:12px;fill:#555}.axis{stroke:#444}.grid{stroke:#ddd}.label{font-size:13px}.legend{font-size:14px}</style>',
           '<rect width="100%" height="100%" fill="white"/>',
           f'<text x="{L}" y="34" class="title">Strata Orin port: Coder IQ1_M throughput by context</text>',
           f'<text x="{L}" y="60" class="sub">557-token prompt + 64 generated tokens; medians of three runs; MTP spec 4; automatic expert cache</text>']
    x0 = L
    for name, key in labels:
        col = COLORS[key]
        svg += [f'<line x1="{x0}" y1="83" x2="{x0+24}" y2="83" stroke="{col}" stroke-width="3"/>',
                f'<circle cx="{x0+12}" cy="83" r="4" fill="{col}"/>',
                f'<text x="{x0+31}" y="88" class="legend">{name}</text>']
        x0 += 300
    for title, metric, ymax, top, bottom in panels:
        svg.append(f'<text x="{L}" y="{top-18}" class="panel">{title}</text>')
        for i in range(6):
            y = bottom - (bottom-top)*i/5
            val = ymax*i/5
            svg += [f'<line x1="{L}" y1="{y:.1f}" x2="{R}" y2="{y:.1f}" class="grid"/>',
                    f'<text x="{L-12}" y="{y+4:.1f}" text-anchor="end" class="tick">{val:.0f}</text>']
        svg += [f'<line x1="{L}" y1="{top}" x2="{L}" y2="{bottom}" class="axis"/>',
                f'<line x1="{L}" y1="{bottom}" x2="{R}" y2="{bottom}" class="axis"/>']
        for i, label in enumerate(LABELS):
            x = L+(R-L)*i/(len(LABELS)-1)
            svg.append(f'<text x="{x:.1f}" y="{bottom+22}" text-anchor="middle" class="tick">{label}</text>')
        for name, key in labels:
            points=[]
            for i, context in enumerate(CONTEXTS):
                pair = data.get((key, context))
                if pair is not None:
                    x=L+(R-L)*i/(len(CONTEXTS)-1)
                    y=bottom-(bottom-top)*pair[metric]/ymax
                    points.append((x,y))
            coords=" ".join(f"{x:.1f},{y:.1f}" for x,y in points)
            svg.append(f'<polyline points="{coords}" fill="none" stroke="{COLORS[key]}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
            for x,y in points:
                svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{COLORS[key]}" stroke="white" stroke-width="1.5"/>')
        svg.append(f'<text transform="translate(27 {(top+bottom)/2:.1f}) rotate(-90)" text-anchor="middle" class="label">tokens/s</text>')
    svg += [f'<text x="{(L+R)/2}" y="680" text-anchor="middle" class="label">Configured context capacity (tokens, log₂ spacing)</text>', '</svg>']
    OUT.write_text("\n".join(svg)+"\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
