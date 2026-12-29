from saxonfootprints.inference import predict, vectorize
from saxonfootprints.preprocess import OUT
from pathlib import Path
import geopandas as gpd
import rasterio as rio
from rasterio.windows import Window

frame = gpd.read_file(OUT / "manifest.gpkg")
part = frame[frame.E1 & frame.E2].sort_values("id").head(8)
r = part.sort_values("fraction").iloc[-1]
folder = Path("runs/pilot")
image = folder / "sample.tif"
with rio.open(Path("data/raw") / (r.tile.removesuffix("_tiff") + ".tif")) as src:
    w = Window(r.col, r.row, 512, 512)
    with rio.open(
        image,
        "w",
        driver="GTiff",
        height=512,
        width=512,
        crs=src.crs,
        transform=src.window_transform(w),
        count=3,
        dtype="uint8",
    ) as dst:
        dst.write(src.read(window=w))
predict(image, folder / "best.pt", folder / "prob.tif", "cuda")
g = vectorize(folder / "prob.tif", folder / "footprints.gpkg", 0.5, 6, 0.4)
print(r.id, r.fraction, len(g), g.is_valid.all())
