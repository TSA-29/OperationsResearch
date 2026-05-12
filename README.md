# Operations Research Evacuation Optimization

This repository models an evacuation and shelter-allocation problem on a Shenzhen subdistrict road network. It builds a time-expanded network, solves a mixed-integer linear program (MILP), and reports where demand from Xili Subdistrict can be evacuated within a 60-minute planning horizon.

## Headline Result

For the Xili-only scenario, with the five shelters selected by the base all-demand run fixed open, the model evacuates the full Xili demand within 60 minutes.

| Metric | Value |
|---|---:|
| Xili demand | 256,177.50 |
| Evacuated to safe zones | 245,777.50 |
| Evacuated to opened shelters | 10,400.00 |
| Not rescued | 0.00 |
| Total rescued | 100.00% |

Opened shelters from the base run:

- Xinqiao Subdistrict
- Xinhu Subdistrict
- Haishan Subdistrict
- Yantian Subdistrict
- Longgang Subdistrict

## Visual Outputs

### Evacuation Outcome Summary

![Xili evacuation outcome summary](outputs/xili_flow_overview.png)

### Destination Breakdown

![Xili destination breakdown](outputs/xili_destination_breakdown.png)

Additional generated figures and interactive views are available in `outputs/`, including:

- `outputs/xili_sankey_overall.html`
- `outputs/xili_flow_stages.html`
- `outputs/xili_sankey_overall.png`
- `outputs/xili_destinations_pie.png`
- `outputs/xili_flow_comparison.png`

## Model Structure

The project has three main layers:

1. Static city graph loading from `Nodes.csv` and `Edges.csv`.
2. Time-expanded graph construction over a planning horizon `T`.
3. MILP optimization using PuLP to maximize rescued flow into safe zones and opened shelters.

The model includes:

- candidate shelter opening variables,
- a shelter budget constraint,
- per-shelter capacity constraints,
- flow conservation at every node-time pair,
- road travel-time and capacity constraints,
- safe-zone rescue edges,
- shelter rescue edges,
- casualty sink edges to preserve feasibility while excluding casualties from the objective.

## Repository Layout

| Path | Purpose |
|---|---|
| `network_model.py` | Loads node/edge data and builds the time-expanded graph. |
| `method1_pulp.py` | Defines and solves the PuLP MILP. |
| `xili_analysis.py` | Runs the base shelter-selection model, then the Xili-only fixed-shelter analysis. |
| `visualize_xili_simple.py` | Creates simple static PNG visualizations. |
| `visualize_xili_flow.py` | Creates Sankey-style and richer flow visualizations. |
| `Nodes.csv` | Node data, including demand and safe-node flags. |
| `Edges.csv` | Directed/undirected road links, travel times, and capacities. |
| `outputs/` | Generated summaries, CSVs, PNGs, and HTML visualizations. |

## Setup

Use Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install pandas numpy pulp matplotlib plotly kaleido
```

`kaleido` is only needed when exporting Plotly figures to PNG. The interactive Plotly HTML outputs do not require it after generation.

## Reproduce the Analysis

Run the optimization and write result files into `outputs/`:

```bash
python xili_analysis.py --T 60 --budget 5 --Ks 50000
```

Create the static overview and destination charts:

```bash
python visualize_xili_simple.py
```

Create the Sankey and richer flow visualizations:

```bash
python visualize_xili_flow.py
```

## Key Output Files

| Path | Description |
|---|---|
| `outputs/open_shelters.txt` | Opened shelters from the base all-demand run. |
| `outputs/xili_summary.json` | Headline Xili-only metrics. |
| `outputs/xili_destinations_safe.csv` | Safe-zone destination flows. |
| `outputs/xili_destinations_shelter.csv` | Shelter destination flows. |
| `outputs/xili_sankey_edges.csv` | Source-target-value table for Sankey visualizations. |
| `outputs/xili_report.md` | Generated run report. |

## Notes

The CSV data contains Chinese subdistrict names. Some terminals may display those names incorrectly if their active encoding is not UTF-8, but the files are written and read with UTF-8 in the analysis script.
