from pathlib import Path
import json
import zipfile
import shutil
import os
import time
import geopandas as gpd
import numpy as np
import rasterio as rio
from rasterio.features import rasterize
from rasterio.windows import Window
from shapely import box
from .acquisition import digest, atomic

OUT = Path("data/processed")


def grid(src):
    if (
        src.crs != rio.crs.CRS.from_epsg(25833)
        or src.count != 3
        or src.dtypes != ("uint8",) * 3
    ):
        raise ValueError(f"Expected EPSG:25833 RGB8, got {src.crs} {src.dtypes}")
    if [c.name for c in src.colorinterp] != ["red", "green", "blue"]:
        raise ValueError(src.colorinterp)
    if not np.allclose(
        [src.transform.a, src.transform.b, src.transform.d, src.transform.e],
        [0.2, 0, 0, -0.2],
        atol=1e-8,
        rtol=0,
    ):
        raise ValueError(src.transform)


def unpack(record):
    p = Path(record["path"])
    if digest(p) != record["sha256"]:
        raise ValueError(p)
    with zipfile.ZipFile(p) as z:
        for i in z.infolist():
            if Path(i.filename).name != i.filename:
                raise ValueError(i.filename)
            path = p.parent / i.filename
            if not path.exists() or path.stat().st_size != i.file_size:
                tmp = path.with_suffix(".extract")
                with z.open(i) as a, tmp.open("wb") as b:
                    shutil.copyfileobj(a, b)
                os.replace(tmp, path)


def prepare(idx, d, shp):
    start = time.monotonic()
    unpack(d)
    tile = Path(d["path"]).stem
    tif = next(Path("data/raw") / x for x in d["members"] if x.endswith(".tif"))
    csv = next(Path("data/raw") / x for x in d["members"] if x.endswith(".csv"))
    dates = [s.split(";")[-1] for s in csv.read_text().splitlines()[1:] if s]
    folder = OUT / tile
    folder.mkdir(exist_ok=True, parents=True)
    with rio.open(tif) as src:
        grid(src)
        if src.shape != (10000, 10000) or not np.allclose(
            src.bounds, d["bbox_m"], rtol=0, atol=0.001
        ):
            raise ValueError(src.bounds)
        hu = gpd.read_file(shp, bbox=tuple(src.bounds), engine="pyogrio")
        if hu.crs.to_epsg() != 25833:
            raise ValueError(hu.crs)
        repairs = int((~hu.is_valid).sum())
        hu.geometry = hu.make_valid()
        hu = hu[hu.intersects(box(*src.bounds))].reset_index(drop=True)
        if (
            hu.empty
            or hu.OI.isna().any()
            or not hu.geom_type.isin(["Polygon", "MultiPolygon"]).all()
        ):
            raise ValueError("Check HU")
        hu.to_file(folder / "reference.gpkg", driver="GPKG")
        mask = rasterize(
            hu.geometry, out_shape=src.shape, transform=src.transform, dtype="uint8"
        )
        valid = np.all(src.read_masks() > 0, axis=0)
        profile = dict(
            driver="GTiff",
            height=src.height,
            width=src.width,
            transform=src.transform,
            crs=src.crs,
            count=1,
            dtype="uint8",
            nodata=255,
            tiled=True,
            compress="deflate",
        )
        mask[~valid] = 255
        with rio.open(folder / "mask.tif", "w", **profile) as dst:
            dst.write(mask, 1)
        rows = []
        for r in range(0, 10000 - 511, 512):
            for c in range(0, 10000 - 511, 512):
                w = Window(c, r, 512, 512)
                geom = box(*src.window_bounds(w))
                sample = mask[w.toslices()]
                ids = sorted(
                    set(
                        hu.OI.iloc[
                            hu.sindex.query(geom, predicate="intersects")
                        ].astype(str)
                    )
                )
                rows.append(
                    dict(
                        id=f"{idx:02}-{r}-{c}",
                        block=idx,
                        region=d["site"],
                        tile=tile,
                        row=r,
                        col=c,
                        geometry=geom,
                        affine=json.dumps(tuple(src.window_transform(w))[:6]),
                        dates=",".join(dates),
                        valid=float((sample != 255).mean()),
                        fraction=float(
                            (sample == 1).sum() / max(1, (sample != 255).sum())
                        ),
                        ids=json.dumps(ids),
                    )
                )
        gpd.GeoDataFrame(rows, crs=src.crs).to_file(
            folder / "windows.gpkg", driver="GPKG"
        )
        report = dict(
            tile=tile,
            block=idx,
            bounds=list(src.bounds),
            dates=dates,
            crs=str(src.crs),
            references=len(hu),
            repairs=repairs,
            valid=int(valid.sum()),
            foreground=int((mask == 1).sum()),
            seconds=time.monotonic() - start,
            source=d["sha256"],
        )
        atomic(folder / "qa.json", report)
        print(report, flush=True)


def run(wait=False):
    OUT.mkdir(exist_ok=True, parents=True)
    for i, site in enumerate(
        json.loads(Path("docs/candidates.json").read_text())["candidates"]
    ):
        key = Path(site["url"]).stem
        start = time.monotonic()
        while True:
            records = json.loads(Path("data/manifests/download.json").read_text())
            if key in records:
                break
            if not wait or time.monotonic() - start > 1200:
                raise ValueError("Missing " + key)
            time.sleep(10)
        if i == 0:
            unpack(records["hu_sn_shape"])
            (shp,) = Path("data/raw").glob("hu*.shp")
        prepare(i, records[key], shp)


if __name__ == "__main__":
    run(True)
