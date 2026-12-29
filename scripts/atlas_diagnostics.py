"""Post-hoc descriptive overlay, after the frozen evaluation. No model selection."""

from pathlib import Path
import json
import csv
import saxonfootprints  # noqa: F401
import geopandas as gpd
import numpy as np
import shapely as sh
import rasterio as rio
from rasterio.mask import mask
from saxonfootprints.acquisition import digest

root = Path("reports/atlas")


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


summary = read("reports/metrics/summary.json")
example = read("reports/metrics/freeze.json")["models"]["E2"]
rows = []
street = []
for site, code in [("Pirna", "424_5646"), ("Seiffen", "388_5610")]:
    tile = "dop20rgb_33" + code + "_2_sn_tiff"
    refs = gpd.read_file(Path("data/processed") / tile / "reference.gpkg")
    with rio.open(Path("data/processed") / tile / "mask.tif") as ds:
        boundary = sh.box(*ds.bounds)
    r = refs.geometry.to_numpy()
    valid = sh.contains_properly(boundary, r)
    for name in summary:
        report = read(Path("reports/metrics") / (name + "_" + tile + ".json"))[
            "processed"
        ]
        folder = Path("runs") / name / tile
        p = gpd.read_file(folder / "processed.gpkg")
        assert p.crs == refs.crs and p.crs.to_epsg() == 25833
        geom = p.geometry.to_numpy()
        eligible = sh.contains_properly(boundary, geom)
        tree = sh.STRtree(geom)
        ii, jj = tree.query(r, predicate="intersects")
        keep = valid[ii] & eligible[jj]
        ii, jj = ii[keep], jj[keep]
        inter = sh.area(sh.intersection(r[ii], geom[jj]))
        iou = inter / (sh.area(r[ii]) + sh.area(geom[jj]) - inter)
        high = np.zeros(len(r))
        np.maximum.at(high, ii, inter / sh.area(r[ii]))
        best = np.zeros(len(r))
        np.maximum.at(best, ii, iou)
        paired = np.zeros(len(r), bool)
        for match in report["matches"]:
            a, b = match["ref"], match["pred"]
            actual = r[a].intersection(geom[b]).area / r[a].union(geom[b]).area
            assert np.isclose(match["iou"], actual) and actual >= 0.5
            paired[a] = True
        missed = valid & ~paired
        assert missed.sum() == report["fn"]
        if site == "Pirna":
            # Use Figure 1b order, fixed by the example, across all six runs.
            ids = read(root / "row.json")["ids"]
            units = np.flatnonzero(refs.OI.isin(ids))
            units = sorted(units, key=lambda i: -r[i].centroid.y)
            assert len(units) == 5 and valid[units].all()
            for number, i in enumerate(units, 1):
                edges = np.flatnonzero(ii == i)
                assert edges.size and not paired[i] and best[i] < 0.5
                edge = edges[np.argmax(iou[edges])]
                j = jj[edge]
                street.append(
                    dict(
                        run=name,
                        unit=number,
                        reference=refs.OI.iloc[i],
                        area_m2=r[i].area,
                        best_iou_id=int(p.building_id.iloc[j]),
                        predicted_m2=geom[j].area,
                        intersection_m2=inter[edge],
                        coverage=inter[edge] / r[i].area,
                        iou=iou[edge],
                        matched=bool(paired[i]),
                    )
                )
        rows.append(
            dict(
                site=site,
                run=name,
                eligible=int(valid.sum()),
                matched=int(paired.sum()),
                missed=int(missed.sum()),
                no_intersection=int((missed & (high == 0)).sum()),
                partial=int((missed & (high > 0) & (high < 0.5)).sum()),
                majority=int((missed & (high >= 0.5)).sum()),
                majority_below_iou=int((missed & (high >= 0.5) & (best < 0.5)).sum()),
            )
        )
        if name == "E2":
            np.savez(
                Path("runs/edition") / code / "diagnostic.npz",
                high=high,
                valid=valid,
                paired=paired,
            )
            if code.startswith("424"):
                j = p.index[p.building_id == 1254].item()
                ids = ii[(jj == j) & (inter > 0)]
                assert len(ids) == 5 and missed[ids].all()
                print("case overlaps", high[ids], best[ids])
            else:
                # The two landmarks discussed in Figure 10, sampled at pixel centres.
                clearing = []
                with rio.open(folder / "probability.tif") as scores:
                    assert scores.crs == refs.crs
                    for landmark, oid in [
                        ("north rectangle", "DESNALK0af000I7w"),
                        ("circle", "DESNALK0af000IJN"),
                    ]:
                        i = np.flatnonzero(refs.OI == oid).item()
                        assert missed[i]
                        values = mask(scores, [r[i]], crop=True, filled=False)[
                            0
                        ].compressed()
                        clearing.append(
                            dict(
                                landmark=landmark,
                                reference=oid,
                                area_m2=r[i].area,
                                threshold=example["threshold"],
                                pixels=len(values),
                                positive=int((values >= example["threshold"]).sum()),
                                peak=float(values.max()),
                                coverage=high[i],
                                iou=best[i],
                            )
                        )
                with (root / "clearing.csv").open("w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=clearing[0].keys())
                    writer.writeheader()
                    writer.writerows(clearing)
        print(rows[-1], flush=True)
with (root / "street.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=street[0].keys())
    writer.writeheader()
    writer.writerows(street)
with (root / "omissions.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
print("Input signatures", digest(Path("reports/metrics/summary.json")))
