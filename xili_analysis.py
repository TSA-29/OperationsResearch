import argparse
import csv
import difflib
import json
import os
from pathlib import Path

from network_model import CityGraph, TimeExpandedGraph
from method1_pulp import solve_milp_pulp

EPS = 1e-6


def _default_path(candidates):
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[0]


def _write_csv(path, rows, header):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _sorted_destinations(destinations):
    return sorted(
        [(name, flow) for name, flow in destinations.items() if flow > EPS],
        key=lambda x: x[1],
        reverse=True,
    )


def _format_float(val):
    return f"{val:.6f}"


def main():
    parser = argparse.ArgumentParser(description="Xili analysis using Method1 with fixed shelters.")
    parser.add_argument("--nodes", default=_default_path(["Nodes.csv", "Nodes.csv"]))
    parser.add_argument("--edges", default=_default_path(["Edges.csv", "Edges.csv"]))
    parser.add_argument("--T", type=int, default=60)
    parser.add_argument("--budget", type=int, default=5)
    parser.add_argument("--Ks", type=float, default=50000)
    parser.add_argument("--xili_name", default="\u897f\u4e3d\u8857\u9053")
    parser.add_argument("--outdir", default="outputs")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # Step 1: Base run with all demands
    city = CityGraph(args.nodes, args.edges)
    teg = TimeExpandedGraph(city, time_horizon=args.T)
    base_obj, activated_shelters = solve_milp_pulp(
        city, teg, budget_P=args.budget, K_s=args.Ks
    )

    opened_names = [name for name, _usage in activated_shelters]

    with open(outdir / "open_shelters.txt", "w", encoding="utf-8") as f:
        for name in opened_names:
            f.write(f"{name}\n")

    print("Opened shelters (base run):")
    if opened_names:
        for name, usage in activated_shelters:
            print(f"  {name} (usage={usage:.2f})")
    else:
        print("  None")

    # Step 2: Xili-only demand, fixed shelters
    city2 = CityGraph(args.nodes, args.edges)
    teg2 = TimeExpandedGraph(city2, time_horizon=args.T)

    xili_name = args.xili_name
    if xili_name not in city2.id_to_idx:
        candidates = list(city2.id_to_idx.keys())
        matches = difflib.get_close_matches(xili_name, candidates, n=10, cutoff=0.4)
        print(f'Xili name "{xili_name}" not found.')
        if matches:
            print("Close matches:", ", ".join(matches))
        else:
            preview = ", ".join(candidates[:10])
            print(f"Available names (sample): {preview}")
        return 1

    xili_idx = city2.id_to_idx[xili_name]
    demand_xili = float(city2.demands.get(xili_idx, 0.0))
    demand_override = {xili_idx: demand_xili}

    xili_obj, _activated2, flow_vals = solve_milp_pulp(
        city2,
        teg2,
        budget_P=args.budget,
        K_s=args.Ks,
        demand_override=demand_override,
        fixed_open_shelters=opened_names,
        return_flow=True,
    )

    rescued_to_safe = 0.0
    rescued_to_shelter = 0.0
    not_rescued = 0.0
    dest_safe = {}
    dest_shelter = {}

    for i, edge in enumerate(teg2.teg_edges):
        if edge["dst"] != teg2.super_sink_id:
            continue
        val = flow_vals[i] if flow_vals is not None else 0.0
        if val <= EPS:
            continue
        if edge["type"] == "rescue_safe":
            rescued_to_safe += val
            dest_name = city2.idx_to_id[edge["original_u"]]
            dest_safe[dest_name] = dest_safe.get(dest_name, 0.0) + val
        elif edge["type"] == "rescue_shelter":
            rescued_to_shelter += val
            dest_name = city2.idx_to_id[edge["original_u"]]
            dest_shelter[dest_name] = dest_shelter.get(dest_name, 0.0) + val
        elif edge["type"] == "casualty":
            not_rescued += val

    total_rescued = rescued_to_safe + rescued_to_shelter
    not_rescued_alt = demand_xili - total_rescued
    if abs((total_rescued + not_rescued) - demand_xili) > EPS and not_rescued_alt >= -EPS:
        not_rescued = max(0.0, not_rescued_alt)

    safe_within_60 = abs(demand_xili - total_rescued) <= EPS
    if demand_xili <= EPS:
        pct_rescued = 1.0 if total_rescued <= EPS else 0.0
    else:
        pct_rescued = total_rescued / demand_xili

    summary = {
        "demand_xili": demand_xili,
        "rescued_to_safe": rescued_to_safe,
        "rescued_to_shelter": rescued_to_shelter,
        "not_rescued": not_rescued,
        "pct_rescued": pct_rescued,
        "safe_within_60": safe_within_60,
    }

    with open(outdir / "xili_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    safe_rows = _sorted_destinations(dest_safe)
    shelter_rows = _sorted_destinations(dest_shelter)

    _write_csv(outdir / "xili_destinations_safe.csv", safe_rows, ["dest", "flow"])
    _write_csv(outdir / "xili_destinations_shelter.csv", shelter_rows, ["dest", "flow"])

    sankey_rows = []
    for name, flow in safe_rows + shelter_rows:
        sankey_rows.append([xili_name, name, flow])
    _write_csv(outdir / "xili_sankey_edges.csv", sankey_rows, ["source", "target", "value"])

    try:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(6, 4))
        labels = ["rescued_safe", "rescued_shelter", "not_rescued"]
        values = [rescued_to_safe, rescued_to_shelter, not_rescued]
        colors = ["#4C9F70", "#5B8DB8", "#D64541"]
        bars = ax.bar(labels, values, color=colors)
        ax.set_ylabel("People")
        ax.set_title(f"Xili Evacuation Outcomes (T={args.T})")
        for bar, val in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                _format_float(val),
                ha="center",
                va="bottom",
                fontsize=8,
            )
        fig.tight_layout()
        fig.savefig(outdir / "xili_bar.png", dpi=150)
        plt.close(fig)
    except ImportError:
        print("matplotlib not available, skipping xili_bar.png")

    print("\nXili-only summary:")
    print(f"  demand_xili: {_format_float(demand_xili)}")
    print(f"  rescued_to_safe: {_format_float(rescued_to_safe)}")
    print(f"  rescued_to_shelter: {_format_float(rescued_to_shelter)}")
    print(f"  not_rescued: {_format_float(not_rescued)}")
    print(f"  pct_rescued: {pct_rescued:.4f}")
    print(f"  safe_within_60: {safe_within_60}")

    if safe_rows:
        print("\nSafe destination breakdown:")
        for name, flow in safe_rows:
            print(f"  {name}: {_format_float(flow)}")
    if shelter_rows:
        print("\nShelter destination breakdown:")
        for name, flow in shelter_rows:
            print(f"  {name}: {_format_float(flow)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
