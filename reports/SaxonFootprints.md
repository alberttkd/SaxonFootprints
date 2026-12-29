# Five buildings, one polygon

[Read the illustrated manuscript](SaxonFootprints.pdf) · [Edit the source](SaxonFootprints.typ) · [Rebuild the figures](../docs/EDITORIAL.md)

## Numerical companion

Building 2 in Pirna occupies 209.4 m². Polygon 1254 covers 204.5 m² of it and another 486.7 m² outside it. Coverage reaches 97.7%, yet intersection over union is only 0.294. None of the six models matched any of the five footprints in this row. [Compare the five units across runs](atlas/street.csv) or [inspect the union](atlas/row.json).

![Orthophoto, five cadastral units and the single predicted polygon in Pirna](atlas/case.svg)

In Seiffen, none of the 2,280 pixels inside the northern rectangle reached the cutoff. The nearby circle had 149 pixels above it. [Inspect the two footprints](atlas/clearing.csv). For E2 with seed 42, 1,421 of 2,807 unmatched buildings across both sites had at least half their area in one prediction. These examples were selected after scoring. [Coverage by site and run](atlas/omissions.csv).

The tables below give the training logs, pixel results, object counts, matched geometry and paired differences in percentage points. The comparisons use identical test support within each pair. The two external sites are shared across seeds.

| Site | Tiles | Flight date | Role |
| --- | --- | --- | --- |
| Freiberg | 0 to 3 | 2024-04-06 | Development |
| Chemnitz | 4 to 7 | 2025-04-20 | Development |
| Pirna | 8 | 2024-03-19 | External urban |
| Seiffen | 9 | 2024-04-07 | External rural |

| Run | Epochs | Best epoch | Best IoU | Seconds | Threshold | Simplify m |
| --- | --- | --- | --- | --- | --- | --- |
| E1 / 42 | 28 | 21 | 0.632 | 600 | 0.5 | 0 |
| E2 / 42 | 29 | 22 | 0.649 | 802 | 0.4 | 0.4 |
| E1 / 43 | 28 | 21 | 0.619 | 599 | 0.5 | 0 |
| E2 / 43 | 35 | 28 | 0.670 | 790 | 0.5 | 0 |
| E1 / 44 | 40 | 35 | 0.640 | 901 | 0.4 | 0 |
| E2 / 44 | 19 | 12 | 0.606 | 409 | 0.6 | 0 |

| Run | Internal IoU | Pirna IoU | Seiffen IoU | Pooled IoU | Precision | Recall | Dice |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 / 42 | 0.604 | 0.477 | 0.361 | 0.474 | 0.516 | 0.853 | 0.643 |
| E2 / 42 | 0.652 | 0.578 | 0.372 | 0.572 | 0.694 | 0.764 | 0.728 |
| E1 / 43 | 0.584 | 0.543 | 0.373 | 0.539 | 0.584 | 0.874 | 0.700 |
| E2 / 43 | 0.639 | 0.543 | 0.371 | 0.538 | 0.636 | 0.777 | 0.700 |
| E1 / 44 | 0.642 | 0.574 | 0.393 | 0.569 | 0.650 | 0.821 | 0.725 |
| E2 / 44 | 0.565 | 0.414 | 0.284 | 0.410 | 0.486 | 0.725 | 0.582 |

| Run | Raw F1 | Final F1 | TP | FP | FN | Splits | Merges |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 / 42 | 0.153 | 0.181 | 512 | 1598 | 3025 | 98 | 441 |
| E2 / 42 | 0.236 | 0.259 | 730 | 1378 | 2807 | 145 | 555 |
| E1 / 43 | 0.161 | 0.196 | 620 | 2182 | 2917 | 112 | 544 |
| E2 / 43 | 0.203 | 0.228 | 625 | 1330 | 2912 | 125 | 536 |
| E1 / 44 | 0.184 | 0.228 | 670 | 1666 | 2867 | 125 | 546 |
| E2 / 44 | 0.151 | 0.166 | 503 | 2030 | 3034 | 221 | 525 |

| Run | Bias m² | MAE m² | Centroid m | Mean IoU | Median IoU |
| --- | --- | --- | --- | --- | --- |
| E1 / 42 | 34.351 | 52.540 | 1.548 | 0.684 | 0.682 |
| E2 / 42 | 21.527 | 51.685 | 1.581 | 0.691 | 0.689 |
| E1 / 43 | 50.931 | 63.204 | 1.508 | 0.687 | 0.690 |
| E2 / 43 | 20.579 | 48.507 | 1.559 | 0.693 | 0.691 |
| E1 / 44 | 34.796 | 55.401 | 1.502 | 0.699 | 0.703 |
| E2 / 44 | 16.708 | 48.430 | 1.615 | 0.671 | 0.656 |

| Measure | Seed 42 | Seed 43 | Seed 44 |
| --- | --- | --- | --- |
| Internal IoU | +4.80 | +5.49 | -7.70 |
| External IoU | +9.77 | -0.09 | -15.89 |
| External object F1 | +7.73 | +3.20 | -6.24 |
