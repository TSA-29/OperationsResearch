## What This Run Did
- Base run (all demands active) using Method1 (PuLP MILP on the time-expanded graph), budget=5 shelters, T=60.
- Xili-only run: only 西丽街道 demand injected at t=0; shelter openings fixed to the 5 shelters from the base run.
- Objective: maximize rescued flow to sink edges of type `rescue_safe` + `rescue_shelter` (casualty is not counted).

## Opened Shelters (From Base Run)
1. 新桥街道
2. 新湖街道
3. 海山街道
4. 盐田街道
5. 龙岗街道

## Xili-Only Outcomes (T=60)

| Metric | Value |
|---|---:|
| 西丽街道 demand | 256,177.50 |
| Rescued to safe zones (`rescue_safe`) | 245,777.50 (95.94%) |
| Rescued to shelters (`rescue_shelter`) | 10,400.00 (4.06%) |
| Not rescued (`casualty`) | 0.00 (0.00%) |
| Total rescued | 256,177.50 (100.00%) |
| Safe within 60 minutes? | `True` |
| Mass balance check (demand - (safe+shelter+casualty)) | 0.000000 |

## Where People Went (Destination Breakdown)

### Safe Zone Destinations (`rescue_safe`)

| Destination | Flow | Share of demand |
|---|---:|---:|
| 南山街道 | 159,577.50 | 62.29% |
| 招商街道 | 23,500.00 | 9.17% |
| 福永街道 | 19,400.00 | 7.57% |
| 公明街道 | 18,100.00 | 7.07% |
| 松岗街道 | 15,300.00 | 5.97% |
| 蛇口街道 | 4,400.00 | 1.72% |
| 燕罗街道 | 3,500.00 | 1.37% |
| 坪地街道 | 1,000.00 | 0.39% |
| 沙井街道 | 1,000.00 | 0.39% |

### Shelter Destinations (`rescue_shelter`)

| Destination (Shelter node) | Flow | Share of demand |
|---|---:|---:|
| 海山街道 | 3,100.00 | 1.21% |
| 新湖街道 | 2,900.00 | 1.13% |
| 新桥街道 | 2,800.00 | 1.09% |
| 盐田街道 | 1,200.00 | 0.47% |
| 龙岗街道 | 400.00 | 0.16% |

## Output Files
- `outputs/open_shelters.txt`: the base-run opened shelters (used as fixed openings in Xili-only run).
- `outputs/xili_summary.json`: headline metrics (demand/rescue/casualty).
- `outputs/xili_destinations_safe.csv`: safe-zone destination breakdown.
- `outputs/xili_destinations_shelter.csv`: shelter destination breakdown.
- `outputs/xili_sankey_edges.csv`: simple edges suitable for Sankey plotting.
