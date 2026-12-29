from .preprocess import grid
from .models import UNet
from .acquisition import digest, atomic
from pathlib import Path
import tempfile
import torch
import numpy as np
import rasterio as rio
from rasterio.windows import Window


def restore(weights, device):
    state = torch.load(weights, map_location="cpu", weights_only=True)
    if (
        state["config"]["architecture"] != "UNet-R18"
        or state["config"]["normalization"] != "x/127.5-1"
    ):
        raise ValueError("Incompatible model")
    model = UNet()
    model.load_state_dict(state["model"])
    return model.eval().to(device)


def starts(n):
    return sorted(set(range(0, max(n - 512, 0), 384)) | {max(n - 512, 0)})


def stitch(src, model, device, out, tmp):
    h, w = src.shape
    taper = np.maximum(np.hanning(512), 0.02).astype("float32")
    weight = taper[:, None] * taper
    acc, norm = [
        np.memmap(Path(tmp) / k, mode="w+", shape=(h, w), dtype="float32")
        for k in ("a", "n")
    ]
    with torch.inference_mode():
        for r in starts(h):
            for c in starts(w):
                rh, cw = min(h - r, 512), min(w - c, 512)
                win = Window(c, r, cw, rh)
                valid = src.read_masks(window=win).min(0) > 0
                x = src.read(window=win).astype("float32") / 127.5 - 1
                x[:, ~valid] = 0
                x = np.pad(x, ((0, 0), (0, 512 - rh), (0, 512 - cw)))
                prob = (
                    model(torch.from_numpy(x[None]).to(device))
                    .sigmoid()[0, :rh, :cw]
                    .cpu()
                    .numpy()
                )
                ww = weight[:rh, :cw] * valid
                acc[win.toslices()] += prob * ww
                norm[win.toslices()] += ww
    with rio.open(
        out,
        "w",
        driver="GTiff",
        height=h,
        width=w,
        crs=src.crs,
        transform=src.transform,
        count=1,
        dtype="float32",
        nodata=-1,
        tiled=True,
        compress="deflate",
        predictor=3,
    ) as dst:
        for _, window in dst.block_windows(1):
            sl = window.toslices()
            v = np.divide(
                acc[sl], norm[sl], out=np.full_like(acc[sl], -1), where=norm[sl] > 0
            )
            if not np.isfinite(v).all():
                raise ValueError("Nonfinite prediction")
            dst.write(v, 1, window=window)
    del acc, norm


def predict(image, weights, out, device="cpu"):
    if Path(out).resolve() in [Path(x).resolve() for x in (image, weights)]:
        raise ValueError("Output overlaps input")
    with (
        rio.open(image) as src,
        tempfile.TemporaryDirectory(dir=Path(out).parent) as tmp,
    ):
        grid(src)
        stitch(src, restore(weights, device), device, out, tmp)
    atomic(
        Path(str(out) + ".json"),
        dict(image=Path(image).name, model=digest(weights), device=device, stride=384),
    )


def vectorize(prob, out, threshold=0.5, area=0, tolerance=0):
    from rasterio.features import shapes, geometry_mask, geometry_window
    from shapely.geometry import shape
    import geopandas as gpd
    from datetime import datetime, timezone
    import json

    if not 0 <= threshold <= 1 or min(area, tolerance) < 0:
        raise ValueError("Invalid parameters")
    out = Path(out)
    info = json.loads(Path(str(prob) + ".json").read_text())
    rows = []
    date = datetime.now(timezone.utc).isoformat()
    with rio.open(prob) as src:
        if src.crs.to_epsg() != 25833 or src.count != 1:
            raise ValueError("Expected probability in EPSG:25833")
        data = src.read(1, masked=True)
        if data.count() and (
            data.min() < 0 or data.max() > 1 or not np.isfinite(data).all()
        ):
            raise ValueError("Invalid probability")
        mask = (data >= threshold).astype("uint8").filled(255)
        profile = src.profile.copy()
        profile.update(dtype="uint8", nodata=255, predictor=1)
        with rio.open(out.with_suffix(".mask.tif"), "w", **profile) as dst:
            dst.write(mask, 1)
        for geo, _ in shapes(
            mask, mask=mask == 1, transform=src.transform, connectivity=4
        ):
            poly = shape(geo)
            if not poly.is_valid:
                poly = poly.buffer(0)
            for part in getattr(poly, "geoms", [poly]):
                if part.area + 1e-8 < area or part.is_empty:
                    continue
                g = part.simplify(tolerance, preserve_topology=True)
                w = geometry_window(src, [g])
                sel = geometry_mask(
                    [g],
                    out_shape=(int(w.height), int(w.width)),
                    transform=src.window_transform(w),
                    invert=True,
                )
                score = data[w.toslices()][sel].mean()
                rows.append(
                    [
                        len(rows) + 1,
                        g.area,
                        g.length,
                        float(score),
                        info["image"],
                        info["model"],
                        date,
                        g,
                    ]
                )
    cols = [
        "building_id",
        "area_m2",
        "perimeter_m",
        "mean_prob",
        "source_tile",
        "model_version",
        "inference_date",
        "geometry",
    ]
    frame = gpd.GeoDataFrame(rows, columns=cols, geometry="geometry", crs=25833).astype(
        {
            "building_id": "int64",
            "area_m2": "float64",
            "perimeter_m": "float64",
            "mean_prob": "float64",
        }
    )
    frame.to_file(
        out,
        layer="footprints",
        driver="GPKG",
        geometry_type="Polygon",
        engine="pyogrio",
    )
    atomic(
        out.with_suffix(".json"),
        dict(
            **info,
            threshold=threshold,
            min_area=area,
            tolerance=tolerance,
            count=len(rows),
        ),
    )
    return frame
