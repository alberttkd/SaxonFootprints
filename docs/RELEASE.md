# SaxonFootprints v0.1.0

**Five buildings, one polygon** follows a row of houses in Pirna through a spatial validation experiment on 40 km² of aerial imagery in Saxony. [Read the paper](https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/SaxonFootprints.pdf) · [Run the example](https://github.com/alberttkd/SaxonFootprints/tree/v0.1.0#run-the-example) · [QGIS guide](https://github.com/alberttkd/SaxonFootprints/blob/v0.1.0/docs/QGIS.md)

### Choose a download

| Purpose | Files |
|---|---|
| Explore the example in QGIS | `sample.tif`, `buildings.gpkg`, `buildings.mask.tif`, `probability.tif` and the JSON sidecars |
| Install the Processing provider | `saxonfootprints-0.1.0.zip` directly in QGIS 4.2, plus an external Python environment |
| Run inference | `E2.pt`, `sample.tif` and `inference.json` for the CPU notebook |
| Compare six checkpoints | `E1.pt` and `E2.pt` are seed 42. Suffixes `_43` and `_44` identify the other two pairs. Use the configuration for the chosen file. |
| Audit the study | `metrics.json`, `pixels.csv`, `objects.csv` and `size.csv` |
| Rebuild the manuscript | Extract `analysis.zip` into an empty folder and follow `docs/EDITORIAL.md` |
| Work with the full project | Download GitHub’s source archive or clone the tagged repository. Model files are separate. |

Compare `Get-FileHash .\E2.pt -Algorithm SHA256` with `SHA256SUMS.txt` before loading the model. The manifest covers the uploaded files except itself. GitHub generates the source archives separately.

### Scientific scope

The external test uses one urban tile and one rural tile. E2 gained 9.77 points of external pixel IoU for seed 42 and lost 15.89 for seed 44. No general ranking follows from those two sites. The development sample in the notebook demonstrates the workflow. Use independent checks before interpreting an outline as a cadastral boundary.

### Credits

Albert Herrera · [MIT software](https://github.com/alberttkd/SaxonFootprints/blob/v0.1.0/LICENSE) · [GPL-3.0-or-later QGIS plugin](https://github.com/alberttkd/SaxonFootprints/blob/v0.1.0/qgis_plugin/saxonfootprints/LICENSE) · [CC BY 4.0 weights](https://github.com/alberttkd/SaxonFootprints/blob/v0.1.0/MODEL_LICENSE.md)

Quelle: GeoSN, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0). Imagery and footprints were cropped, rasterised, mapped and used for model training and evaluation. [Full attribution](https://github.com/alberttkd/SaxonFootprints/blob/v0.1.0/DATA_LICENSE.md).
