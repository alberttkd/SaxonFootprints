"""Prepare projected geometry and texture coordinates for Blender, in metres."""

from pathlib import Path
import xml.etree.ElementTree as ET
import json
import saxonfootprints  # noqa: F401
import geopandas as gpd
import rasterio as rio
from rasterio.features import rasterize
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter, binary_dilation


def build(code):
    base = Path("data/raw/relief")
    key = "33" + code + "_2_sn"
    tile = "dop20rgb_" + key + "_tiff"
    path = Path("runs/edition") / code
    path.mkdir(exist_ok=True, parents=True)
    with (
        rio.open(base / ("dgm1_" + key + ".tif")) as src,
        rio.open(base / ("dom1_" + key + ".tif")) as other,
        rio.open("data/raw/dop20rgb_" + key + ".tif") as img,
    ):
        assert src.crs == other.crs == img.crs == rio.crs.CRS.from_epsg(25833)
        assert (
            src.bounds == other.bounds == img.bounds
            and src.transform == other.transform
        )
        assert (
            src.res == (1, 1) and src.read_masks(1).all() and other.read_masks(1).all()
        )
        x0, y0 = src.bounds.left, src.bounds.bottom
        ground = src.read(1)
        surface = other.read(1)
        ref = gpd.read_file(Path("data/processed") / tile / "reference.gpkg")
        buildings = rasterize(
            ref.geometry, out_shape=ground.shape, transform=src.transform
        )
        Image.fromarray(
            img.read(
                out_shape=(3, 6000, 6000), resampling=rio.enums.Resampling.bilinear
            ).transpose(1, 2, 0)
        ).save(path / "rgb.jpg", quality=96, subsampling=0)
        if code.startswith("424"):
            pred = gpd.read_file(Path("runs/E2") / tile / "processed.gpkg")
            poly = pred[pred.building_id == 1254].geometry.item()
            a = ref[ref.intersects(poly)].sort_values("OI")
            u = a.union_all()
            evidence = dict(
                id=1254,
                area=poly.area,
                union_area=u.area,
                joint_iou=poly.intersection(u).area / poly.union(u).area,
                covered=poly.intersection(u).area / u.area,
                ids=list(a.OI),
                individual=[
                    poly.intersection(g).area / poly.union(g).area for g in a.geometry
                ],
            )
            Path("reports/atlas/row.json").write_text(json.dumps(evidence, indent=2))
            print(evidence, flush=True)
            a.to_file(path / "five.gpkg")
            Image.fromarray(
                rasterize(
                    a.geometry,
                    out_shape=(5000, 5000),
                    transform=src.transform * rio.Affine.scale(0.4),
                    default_value=255,
                    dtype="uint8",
                )
            ).save(path / "five.png")
    z0 = int(ground.min())
    height = np.maximum(0, surface - ground)
    height[(height < 2.5) | binary_dilation(buildings, iterations=3)] = 0
    z = ground + gaussian_filter(height, 0.85) - z0
    np.save(path / "z.npy", z[::-1, :].copy())
    from scipy.ndimage import maximum_filter

    hh = gaussian_filter(height, 1.15)
    y, x = np.where((hh == maximum_filter(hh, 7)) & (hh > 4))
    np.save(
        path / "trees.npy",
        np.column_stack([x + 0.5, 1999.5 - y, ground[y, x] - z0, hh[y, x]]),
    )
    np.save(path / "bare.npy", ground[::-1, :] - z0)
    meta = dict(
        easting=x0,
        northing=y0,
        base=z0,
        range_m=[float(ground.min()), float(ground.max())],
    )
    faces = []
    for _, element in ET.iterparse(base / ("lod2_" + key + ".gml")):
        tag = element.tag.split("}")[-1]
        if tag in ("RoofSurface", "WallSurface"):
            for polygon in element.findall(".//{*}Polygon"):
                coords = polygon.find("./{*}exterior/{*}LinearRing/{*}posList")
                if coords is None:
                    continue
                xyz = np.fromstring(coords.text, sep=" ").reshape(-1, 3)[:-1] - [
                    x0,
                    y0,
                    z0,
                ]
                if len(xyz) < 3:
                    continue
                if (xyz[:, :2] < 0).any() or (xyz[:, :2] > 2000).any():
                    continue
                faces.append([int(tag == "WallSurface"), xyz.round(3).tolist()])
        if tag == "cityObjectMember":
            element.clear()
    meta["faces"] = len(faces)
    print(code, meta, flush=True)
    (path / "faces.json").write_text(json.dumps(faces))
    (path / "geo.json").write_text(json.dumps(meta))


if __name__ == "__main__":
    for key in ["424_5646", "388_5610"]:
        build(key)
