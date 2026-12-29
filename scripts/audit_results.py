"""Check outputs and derive exploratory size strata after the primary evaluation."""

from pathlib import Path
import csv
import json
from saxonfootprints.experiment import MODELS, ROOT, REPORT, OUT
from saxonfootprints.acquisition import digest
from saxonfootprints.metrics import scores
import geopandas as gpd
import numpy as np
import rasterio as rio
import shapely as sh


def read(p):
    return json.loads(Path(p).read_text())


def main():
    summary = read(REPORT / "summary.json")
    frozen = read(REPORT / "freeze.json")
    split = read("data/manifests/split.json")
    strata = []
    totals = []
    for name in MODELS:
        config = frozen["models"][name]
        assert config["model"] == digest(ROOT / name / "best.pt")
        tests = read(REPORT / (name + "_internal.json"))
        assert [x["id"] for x in tests["patches"]] == split["groups"]["internal"]
        assert tests["micro"] == summary[name]["internal"]
        counts = np.zeros(4, dtype=np.int64)
        for site, code in [("Pirna", "33424_5646"), ("Seiffen", "33388_5610")]:
            tile = "dop20rgb_" + code + "_2_sn_tiff"
            folder = ROOT / name / tile
            stats = read(REPORT / (name + "_" + tile + ".json"))
            ref = gpd.read_file(OUT / tile / "reference.gpkg")
            with rio.open(folder / "probability.tif") as src:
                assert src.crs.to_epsg() == 25833 and src.shape == (10000, 10000)
                extent = sh.box(*src.bounds)
                valid = sh.contains_properly(extent, ref.geometry.to_numpy())
                with (
                    rio.open(folder / "raw.mask.tif") as a,
                    rio.open(folder / "processed.mask.tif") as b,
                ):
                    assert a.transform == b.transform == src.transform
                    assert a.crs == b.crs == src.crs
                    for _, w in src.block_windows(1):
                        z = src.read(1, window=w)
                        assert np.isfinite(z).all() and z.min() >= 0 and z.max() <= 1
                        assert np.array_equal(
                            a.read(1, window=w), z >= config["threshold"]
                        )
                        assert np.array_equal(a.read(1, window=w), b.read(1, window=w))
            c = np.array([stats["pixel"][k] for k in ("tn", "fp", "fn", "tp")])
            assert c.sum() == 100000000
            counts += c
            for kind in ("raw", "processed"):
                pred = gpd.read_file(folder / (kind + ".gpkg"))
                assert pred.is_valid.all() and pred.crs.to_epsg() == 25833
                assert (
                    pred.mean_prob.between(0, 1).all()
                    and pred.model_version.eq(config["model"]).all()
                )
                m = stats[kind]
                assert m["tp"] + m["fp"] + m["excluded_pred"] == len(pred)
                assert m["tp"] + m["fn"] + m["excluded_ref"] == len(ref)
                assert all(x["iou"] >= 0.5 for x in m["matches"])
                assert len(set(x["pred"] for x in m["matches"])) == m["tp"]
                found = ref.index.isin([x["ref"] for x in m["matches"]])
                assert found.sum() == m["tp"]
                for label, lo, hi in [
                    ("under50", 0, 50),
                    ("50to200", 50, 200),
                    ("200plus", 200, np.inf),
                ]:
                    subset = valid & (ref.area >= lo) & (ref.area < hi)
                    n = int(subset.sum())
                    k = int((subset & found).sum())
                    strata.append(
                        dict(
                            run=name,
                            site=site,
                            variant=kind,
                            size=label,
                            reference=n,
                            matched=k,
                            recall=k / n if n else None,
                        )
                    )
                totals.append(
                    dict(
                        run=name,
                        site=site,
                        variant=kind,
                        **{k: v for k, v in m.items() if k != "matches"},
                    )
                )
            print(name, site, "verified", flush=True)
        assert scores(counts) == summary[name]["external"]
    for filename, rows in [("size.csv", strata), ("objects.csv", totals)]:
        with (REPORT / filename).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
