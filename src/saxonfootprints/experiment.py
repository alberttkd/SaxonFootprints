"""Freeze both validation decisions before any test prediction."""

from pathlib import Path
import json
import time
import geopandas as gpd
import numpy as np
import rasterio as rio
from rasterio.features import shapes
from rasterio.transform import from_origin
import shapely as sh
from shapely.geometry import shape
import torch
from .train import load, batch
from .metrics import scores, counts, objects
from .inference import restore, vectorize, predict
from .acquisition import digest, atomic
from .preprocess import OUT

ROOT = Path("runs")
MODELS = ("E1", "E2", "E1_43", "E2_43", "E1_44", "E2_44")
SPLIT = Path("data/manifests/split.json")
REPORT = Path("reports/metrics")


def reference(tile):
    return gpd.read_file(OUT / tile / "reference.gpkg").geometry.to_numpy()


def patches(name, df):
    model = restore(ROOT / name / "best.pt", "cuda")
    cache = load(df)
    with torch.inference_mode():
        for row in df.itertuples():
            x, y = batch(cache, [row.id])
            yield row, model(x)[0].sigmoid().cpu().numpy(), y[0].cpu().numpy()


def aggregate(items):
    def total(k):
        return sum(m[k] for m in items)

    t, f, n = map(total, ("tp", "fp", "fn"))
    matches = [p for item in items for p in item["matches"]]
    result = scores([0, f, n, t])
    del result["tn"], result["iou"]
    for k in ("splits", "merges", "excluded_ref", "excluded_pred"):
        result[k] = total(k)
    for k in ("error_m2", "abs_m2", "relative", "distance_m", "iou"):
        vals = [x[k] for x in matches]
        result[k] = float(np.mean(vals)) if vals else None
        if vals:
            result[k + "_quartiles"] = np.quantile(vals, [0.25, 0.5, 0.75]).tolist()
    return result


def tune(name, val):
    candidates = [0.5, 0.4, 0.6]
    data = list(patches(name, val))
    table = {
        str(t): scores(sum(counts(y, p >= t, y != 255) for _, p, y in data))
        for t in candidates
    }
    selected = max(candidates, key=lambda t: table[str(t)]["iou"])
    refs = {tile: reference(tile) for tile in val.tile.unique()}
    trials = {0: [], 0.4: []}
    for row, p, _ in data:
        left, _, _, top = row.geometry.bounds
        transform = from_origin(left, top, 0.2, 0.2)
        mask = p >= selected
        parts = []
        for geo, _ in shapes(
            mask.astype("uint8"), mask=mask, transform=transform, connectivity=4
        ):
            poly = shape(geo)
            if not poly.is_valid:
                poly = poly.buffer(0)
            parts.extend(
                g for g in getattr(poly, "geoms", [poly]) if g.area + 1e-8 >= 6
            )
        for t in trials:
            polys = [g.simplify(t, preserve_topology=True) for g in parts]
            trials[t].append(objects(refs[row.tile], polys, row.geometry))
    stats = {t: aggregate(v) for t, v in trials.items()}
    t = max(trials, key=lambda t: (stats[t]["f1"] or 0, stats[t]["iou"] or 0))
    return dict(
        model=digest(ROOT / name / "best.pt"),
        threshold=selected,
        area=6,
        tolerance=t,
        validation=table,
        vector_validation=stats,
    )


def internal(name, df, param):
    by_tile = {}
    rows = []
    for row, p, y in patches(name, df):
        c = counts(y, p >= param["threshold"], y != 255)
        by_tile[row.tile] = by_tile.get(row.tile, 0) + c
        rows.append(dict(id=row.id, tile=row.tile, **scores(c)))
    return dict(
        micro=scores(sum(by_tile.values())),
        tiles={k: scores(v) for k, v in by_tile.items()},
        patches=rows,
    )


def external(name, tile, param):
    folder = ROOT / name / tile
    folder.mkdir(exist_ok=True)
    image = Path("data/raw") / (tile.removesuffix("_tiff") + ".tif")
    prob = folder / "probability.tif"
    start = time.monotonic()
    predict(image, ROOT / name / "best.pt", prob, "cuda")
    infer = time.monotonic() - start
    with rio.open(prob) as src, rio.open(OUT / tile / "mask.tif") as dst:
        if (
            src.transform != dst.transform
            or src.crs != dst.crs
            or src.shape != dst.shape
        ):
            raise ValueError("Grid mismatch")
        c = np.zeros(4, dtype=np.int64)
        for _, w in src.block_windows(1):
            p, y = src.read(1, window=w), dst.read(1, window=w)
            if (p < 0).any() or (y == 255).any():
                raise ValueError("Incomplete external support")
            c += counts(y, p >= param["threshold"], y != 255)
        extent = sh.box(*src.bounds)
    results = dict(pixel=scores(c), inference_s=infer)
    ref = reference(tile)
    for key in ["raw", "processed"]:
        area, tol = (0, 0) if key == "raw" else (param["area"], param["tolerance"])
        pred = vectorize(prob, folder / (key + ".gpkg"), param["threshold"], area, tol)
        if not pred.is_valid.all():
            raise ValueError("Invalid prediction")
        results[key] = objects(ref, pred.geometry.to_numpy(), extent)
    results["seconds"] = time.monotonic() - start
    atomic(REPORT / (name + "_" + tile + ".json"), results)
    return c, results


def evaluate():
    REPORT.mkdir(exist_ok=True, parents=True)
    df = gpd.read_file(OUT / "manifest.gpkg")
    spec = json.loads(SPLIT.read_text())
    for name in MODELS:
        meta = json.loads((ROOT / name / "complete.json").read_text())
        if meta["config"]["split"] != digest(SPLIT) or meta["sha256"] != digest(
            ROOT / name / "best.pt"
        ):
            raise ValueError("Incomplete or changed model")
    for group in spec["groups"]:
        if list(df[df[group]].id) != spec["groups"][group] and set(
            df[df[group]].id
        ) != set(spec["groups"][group]):
            raise ValueError("Group changed")
    frozen = REPORT / "freeze.json"
    if not frozen.exists():
        start = time.monotonic()
        trial = {name: tune(name, df[df.validation]) for name in MODELS}
        atomic(
            frozen,
            dict(
                split=digest(SPLIT),
                models=trial,
                validation_seconds=time.monotonic() - start,
            ),
        )
    params = json.loads(frozen.read_text())
    if params["split"] != digest(SPLIT) or any(
        params["models"][k]["model"] != digest(ROOT / k / "best.pt") for k in MODELS
    ):
        raise ValueError("Changed inputs after freeze")
    print("All validation decisions frozen", flush=True)
    all_results = {}
    for name, param in params["models"].items():
        item = internal(name, df[df.internal], param)
        atomic(REPORT / (name + "_internal.json"), item)
        print(name, item["micro"], flush=True)
        tiles = {}
        total = np.zeros(4, dtype=np.int64)
        for tile in sorted(df[df.external].tile.unique()):
            c, r = external(name, tile, param)
            tiles[tile] = r
            total += c
            print(name, tile, r["pixel"], flush=True)
        all_results[name] = dict(
            internal=item["micro"],
            external=scores(total),
            **{
                k: aggregate([r[k] for r in tiles.values()])
                for k in ("raw", "processed")
            },
        )
        atomic(REPORT / "summary.json", all_results)


if __name__ == "__main__":
    evaluate()
