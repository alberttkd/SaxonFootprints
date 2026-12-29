from saxonfootprints.inference import stitch, vectorize, grid
from saxonfootprints.splits import audit
import numpy as np
import rasterio as rio
import geopandas as gpd
import torch
from shapely import box
import pytest


class Constant(torch.nn.Module):
    def forward(self, x):
        return x[:, 0] * 0


def test_stitch(tmp_path):
    p = tmp_path / "test.tif"
    prob = tmp_path / "prob.tif"
    transform = rio.transform.from_origin(382000, 5644000, 0.2, 0.2)
    a = np.ones((3, 200, 1000), dtype=np.uint8)
    a[:, :, 0] = 0
    with rio.open(
        p,
        "w",
        driver="GTiff",
        height=200,
        width=1000,
        count=3,
        crs=25833,
        dtype="uint8",
        nodata=0,
        transform=transform,
    ) as dst:
        dst.write(a)
    with rio.open(p) as src:
        grid(src)
        stitch(src, Constant(), "cpu", prob, tmp_path)
    with rio.open(prob) as src:
        assert src.transform == transform
        assert np.all(src.read(1)[:, 1:] == 0.5)
        assert np.all(src.read(1)[:, 0] == -1)
    (tmp_path / "prob.tif.json").write_text('{"image":"test","model":"synthetic"}')
    assert len(vectorize(prob, tmp_path / "empty.gpkg", 0.6)) == 0
    assert len(vectorize(prob, tmp_path / "filtered.gpkg", 0.5, 9000)) == 0
    frame = vectorize(prob, tmp_path / "objects.gpkg", 0.5)
    assert len(frame) == 1 and frame.mean_prob.iloc[0] == 0.5


def test_separation():
    def g(x, i):
        return gpd.GeoDataFrame(
            dict(ids=[i]), geometry=[box(x, 0, x + 1, 1)], crs=25833
        )

    a = g(0, "[1]")
    for b in [g(0, "[]"), g(200, "[]"), g(201, "[1]")]:
        with pytest.raises(ValueError):
            audit(a, b, True)
    assert audit(a, g(201, "[]"), True)["min_m"] == 200
