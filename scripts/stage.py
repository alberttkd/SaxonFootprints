"""Stage local-only assets without publishing. Run after frozen evaluation."""

from pathlib import Path
import json
import shutil
import subprocess
import sys
import zipfile
from saxonfootprints.acquisition import digest, atomic
from saxonfootprints.inference import restore
import rasterio as rio
import geopandas as gpd


def copy(src, dst):
    shutil.copyfile(src, dst)
    if digest(Path(src)) != digest(dst):
        raise ValueError(src)


R = Path("release/v0.1.0")
M = Path("reports/metrics")
R.mkdir(exist_ok=True, parents=True)
params = json.loads((M / "freeze.json").read_text())["models"]
results = json.loads((M / "summary.json").read_text())
if len(results) != 6:
    raise ValueError("Incomplete evaluation")
for k, config in params.items():
    path = Path("runs") / k / "best.pt"
    if digest(path) != config["model"]:
        raise ValueError("Changed checkpoint")
    copy(path, R / (k + ".pt"))
    restore(R / (k + ".pt"), "cpu")
copy("runs/pilot/sample.tif", R / "sample.tif")
atomic(R / "inference.json", params)
copy(M / "summary.json", R / "metrics.json")
copy(M / "pixels.csv", R / "pixels.csv")
for name in ("objects.csv", "size.csv"):
    copy(M / name, R / name)
with zipfile.ZipFile(R / "analysis.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for asset in sorted(Path("reports/atlas").rglob("*")):
        if asset.is_file():
            z.write(asset)
    for folder in (M, Path("reports/training"), Path("reports/figures")):
        for p in sorted(folder.rglob("*")):
            if p.is_file() and p.suffix in (".png", ".json", ".csv"):
                z.write(p)
    for p in (
        "DATA_LICENSE.md",
        "reports/coverage.png",
        "reports/observations.md",
        "reports/SaxonFootprints.md",
        "reports/SaxonFootprints.typ",
        "scripts/report.py",
        "docs/EDITORIAL.md",
        "docs/references.json",
        "data/manifests/relief.json",
        "data/manifests/split.json",
    ):
        z.write(p)
for name in [
    "LICENSE",
    "DATA_LICENSE.md",
    "MODEL_LICENSE.md",
    "CITATION.cff",
    "requirements-win.txt",
]:
    copy(name, R / name)
copy("reports/SaxonFootprints.pdf", R / "SaxonFootprints.pdf")
copy("docs/QGIS.md", R / "QGIS.md")
copy("docs/RELEASE.md", R / "RELEASE.md")
subprocess.run([sys.executable, "scripts/package_plugin.py"], check=True)
subprocess.run([sys.executable, "scripts/reproduce.py"], check=True)
for name in [
    "buildings.gpkg",
    "buildings.mask.tif",
    "buildings.json",
    "probability.tif",
    "probability.tif.json",
    "demo.png",
]:
    copy(Path("runs/notebook") / name, R / name)
with rio.open(R / "sample.tif") as src:
    for name in ["buildings.mask.tif", "probability.tif"]:
        with rio.open(R / name) as dst:
            assert (
                dst.crs == src.crs
                and dst.transform == src.transform
                and dst.shape == src.shape
            )
            dst.read(1)
g = gpd.read_file(R / "buildings.gpkg")
assert g.is_valid.all() and g.crs.to_epsg() == 25833
assert {
    "area_m2",
    "building_id",
    "mean_prob",
    "source_tile",
    "inference_date",
    "model_version",
    "perimeter_m",
} <= set(g.columns)
with zipfile.ZipFile(R / "saxonfootprints-0.1.0.zip") as z:
    assert z.testzip() is None and all(
        x.startswith("saxonfootprints/") for x in z.namelist()
    )
checks = R / "SHA256SUMS.txt"
checks.write_text(
    "".join(
        f"{digest(p)}  {p.name}\n"
        for p in sorted(R.iterdir())
        if p.is_file() and p != checks
    )
)
for row in checks.read_text().splitlines():
    sha, name = row.split("  ", 1)
    assert digest(R / name) == sha
print("Verified", len(checks.read_text().splitlines()), "artifacts")
