from saxonfootprints.preprocess import OUT
import geopandas as gpd
import rasterio as rio
import matplotlib.pyplot as plt
from pathlib import Path
import json

fig, axes = plt.subplots(2, 5, figsize=(15, 6), layout="constrained")
for f in OUT.glob("*/qa.json"):
    q = json.loads(f.read_text())
    ax = axes.flat[q["block"]]
    image = Path("data/raw") / (q["tile"].removesuffix("_tiff") + ".tif")
    with rio.open(image) as src:
        left, b, r, t = src.bounds
        ax.imshow(
            src.read(out_shape=(3, 600, 600)).transpose(1, 2, 0), extent=(left, r, b, t)
        )
    hu = gpd.read_file(f.parent / "reference.gpkg")
    hu.boundary.plot(ax=ax, color="#fcbd46", linewidth=0.16)
    ax.set(
        xlim=(left, r),
        ylim=(b, t),
        title=f"{q['block']}   {q['dates'][0]}   N={len(hu)}",
    )
    ax.axis("off")
fig.suptitle(
    "GeoSN  •  DOP20 + Hausumringe  |  EPSG:25833  |  2 km per panel  |  dl-de/by-2-0"
)
Path("reports").mkdir(exist_ok=True)
fig.savefig("reports/coverage.png", dpi=100)
