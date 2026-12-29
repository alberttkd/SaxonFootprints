[![SaxonFootprints · Building footprints from 20 cm aerial imagery. Blender rendering of five adjoining footprints in Pirna, Germany.](docs/media/cover.png)](https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/SaxonFootprints.pdf)

**[Read the paper · PDF](https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/SaxonFootprints.pdf)** &nbsp; / &nbsp; [Run the example](#run-the-example) &nbsp; / &nbsp; [Install the QGIS plugin](docs/QGIS.md) &nbsp; / &nbsp; [Download the models](https://github.com/alberttkd/SaxonFootprints/releases/tag/v0.1.0)

## Five buildings, one polygon

The second building in this row occupies 209 m². Our model found all but 5 m² of it. **Why did we count it as a miss?**

![The same street in Pirna in three views. The photograph shows a row of roofs. The cadastre divides the row into five units. Predicted polygon 1254 crosses all four internal boundaries.](docs/media/street.png)

*Pirna, 19 March 2024 · 56 × 102 m, north up · E2, seed 42. Quelle: GeoSN, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0). Photograph cropped and overlaid with cadastral and predicted outlines. The cover uses simulated lighting and vegetation.*

The orange polygon continues down the street. It covers **97.7%** of building 2 and a further 486.7 m² outside it. Intersection over union (IoU) falls to **0.294**, below the 0.50 required to count a match. All six models missed all five buildings as individual units.

We chose this street after scoring. Across the two external sites, **50.6% to 77.5%** of each model’s missed buildings had at least half their area inside a single prediction. An oversized or displaced outline can produce the same pattern. [Inspect the five buildings](reports/atlas/street.csv) · [Check all six runs](reports/atlas/omissions.csv)

## Would moving the training area help?

We trained a U-Net with a ResNet-18 encoder on GeoSN orthophotos of Freiberg and Chemnitz. Each pair saw 610 training windows and the same 128 internal test windows. No test pixel occurred in training. In the mixed sample, 65 buildings crossed the training and test boundaries. With the test blocks excluded, none did. The closest training window was then 259.2 m away.

| Training sample | Internal IoU | External IoU | External Dice | Object F1, raw | Object F1, processed |
|:---|---:|---:|---:|---:|---:|
| E1 · Mixed | 0.6102 | 0.5273 | 0.6896 | 0.1659 | 0.2017 |
| E2 · Separated | 0.6189 | 0.5066 | 0.6696 | 0.1966 | 0.2173 |

*Means over seeds 42, 43 and 44. Each external run pools counts from Pirna and Seiffen. Object scores use one-to-one matching on complete tiles and exclude footprints touching the tile edge.*

E2 gained 9.77 percentage points of external IoU in the first pair, lost 0.09 in the second and lost 15.89 in the third. The same two sites appear in every pair. This experiment gives us little reason to prefer either sampling scheme across Saxony.

[Study protocol](docs/EXPERIMENT_PROTOCOL.md) · [Replications](docs/REPLICATIONS.md) · [Pixel counts](reports/metrics/pixels.csv) · [Object counts](reports/metrics/objects.csv) · [Results by size](reports/metrics/size.csv)

## Run the example

![Freiberg example. RGB photograph, uncalibrated model scores and the seven resulting polygons.](reports/figures/demo.png)

*Freiberg · 102.4 m square from the development area. The example uses E2, seed 42, selected before evaluation. It contributes no external test evidence.*

With Git, [uv](https://docs.astral.sh/uv/) and PowerShell on Windows, run the following from the directory where you want the checkout. The example needs no GPU. The download helper verifies the model and the sample against the archived hashes.

```powershell
git clone https://github.com/alberttkd/SaxonFootprints.git
cd SaxonFootprints
uv venv --python 3.12 .venv
uv pip install torch==2.8.0+cpu torchvision==0.23.0+cpu --index https://download.pytorch.org/whl/cpu
uv pip install -e ".[demo]"
.venv/Scripts/python scripts/fetch_demo.py
.venv/Scripts/saxon reproduce
```

Open `runs/notebook/buildings.gpkg` over `release/v0.1.0/sample.tif` in QGIS. The [notebook](notebooks/01_reproduce_demo.ipynb) also writes a score raster, binary mask and preview. To skip inference, download the [sample](https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/sample.tif) and [seven polygons](https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/buildings.gpkg).

| To explore | Start here |
|:---|:---|
| QGIS Processing | [Plugin ZIP](https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/saxonfootprints-0.1.0.zip) · [Installation and algorithms](docs/QGIS.md) |
| Geography and dates | [Dataset card](docs/DATASET_CARD.md) · [Spatial split](data/manifests/split.json) |
| Training and evaluation | [Model card](docs/MODEL_CARD.md) · [Reproduction guide](docs/REPRODUCTION.md) · [Tests](docs/TESTS.md) |
| Paper and illustrations | [Editable manuscript](reports/SaxonFootprints.typ) · [Blender and map methods](docs/EDITORIAL.md) · [Literature](docs/LITERATURE.md) |
| Release integrity | [Assets and versions](docs/RELEASE.md) · [SHA-256 checksums](https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/SHA256SUMS.txt) · [CPU checks](https://github.com/alberttkd/SaxonFootprints/actions/workflows/ci.yml) |

## Use and attribution

This research prototype supports visual inspection. Roof displacement, acquisition dates and shared boundaries limit its use for individual buildings. The technical report has not undergone peer review. Independent verification is essential before any cadastral use.

**Albert Herrera** · [Cite this software](CITATION.cff) · [MIT core](LICENSE) · [GPL-3.0-or-later plugin](qgis_plugin/saxonfootprints/LICENSE) · [CC BY 4.0 weights](MODEL_LICENSE.md)

Quelle: GeoSN, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0). Data were cropped, rasterised, rendered, used for training and classified. [Source credits and reuse](DATA_LICENSE.md).
