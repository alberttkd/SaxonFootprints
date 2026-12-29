"""Independently verify downloaded archives, affine alignment and split evidence."""

from pathlib import Path
import json
from saxonfootprints.acquisition import digest, atomic
from saxonfootprints.preprocess import OUT, grid
from saxonfootprints.splits import audit
import rasterio as rio
from rasterio.windows import Window
from rasterio.features import rasterize
import numpy as np
import geopandas as gpd
import shapely as sh


def read(name):
    return json.loads(Path(name).read_text())


def main():
    manifest = read("data/manifests/download.json")
    split = read("data/manifests/split.json")
    for record in manifest.values():
        assert record["sha256"] == digest(Path(record["path"]))
    df = gpd.read_file(OUT / "manifest.gpkg")
    assert df.id.is_unique and len(df) == 3610 and df.crs.to_epsg() == 25833
    assert all(
        set(df.loc[df[k], "id"]) == set(v) and len(v) == len(set(v))
        for k, v in split["groups"].items()
    )
    checked = 0
    bounds = {}
    features = {}
    for b, g in df.groupby("block"):
        tile = g.tile.iloc[0]
        item = manifest[tile]
        ref = gpd.read_file(OUT / tile / "reference.gpkg")
        features[b] = set(ref.OI.astype(str))
        with (
            rio.open(OUT / tile / "mask.tif") as dst,
            rio.open(
                Path("data/raw")
                / next(n for n in item["members"] if n.endswith(".tif"))
            ) as src,
        ):
            grid(src)
            bounds[b] = sh.box(*src.bounds)
            assert src.crs == dst.crs == ref.crs and src.transform == dst.transform
            for r in g.iloc[::36].itertuples():
                w = Window(r.col, r.row, 512, 512)
                assert src.window_transform(w) == rio.Affine(*json.loads(r.affine))
                assert r.geometry.equals(sh.box(*src.window_bounds(w)))
                subset = ref.iloc[ref.sindex.query(r.geometry, predicate="intersects")]
                assert set(json.loads(r.ids)) == set(subset.OI.astype(str))
                check = (
                    rasterize(
                        subset.geometry,
                        out_shape=(512, 512),
                        transform=src.window_transform(w),
                        dtype="uint8",
                    )
                    if len(subset)
                    else np.zeros((512, 512), np.uint8)
                )
                diff = int(np.count_nonzero(dst.read(1, window=w) != check))
                assert diff == 0, (tile, r.id, diff)
                checked += 1
    checks = {}
    for label, stored in split["checks"].items():
        a, b = label.split("_")
        m = audit(df[df[a]], df[df[b]], label != "E1_internal")
        assert m == stored
        checks[label] = m
    for arm, blocks in [("E1", [3, 7, 8, 9]), ("E2", [0, 3, 4, 7, 8, 9])]:
        pool = df[df[arm]]
        for k in blocks:
            assert pool.distance(bounds[k]).min() >= 200
            assert not any(
                features[k].intersection(json.loads(row)) for row in pool.ids
            )
    record = dict(
        checked_patches=checked,
        archives=len(manifest),
        checks=checks,
        block_assertions=True,
    )
    atomic(Path("reports/input_audit.json"), record)
    print("PASS", checked, "windows", len(manifest), "archives")


if __name__ == "__main__":
    main()
