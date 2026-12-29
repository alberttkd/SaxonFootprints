from saxonfootprints.models import UNet, loss
from saxonfootprints.cli import command
from saxonfootprints.inference import restore
from saxonfootprints.preprocess import grid
from saxonfootprints.metrics import objects
import torch
import rasterio as rio
import numpy as np
import geopandas as gpd
import pytest
from shapely import box
from rasterio.features import rasterize
import json


def test_masked_loss():
    x = torch.zeros(1, 2, 2, requires_grad=True)
    mask = torch.tensor([[[True, False], [True, True]]])
    loss(x, torch.ones_like(x), mask).backward()
    assert x.grad[0, 0, 1] == 0
    with pytest.raises(ValueError):
        loss(x, x, ~torch.ones_like(mask))


def test_rasterization_and_crs():
    frame = gpd.GeoSeries([box(382000, 5643999, 382001, 5644000)], crs=25833)
    back = frame.to_crs(4326).to_crs(25833)
    arr = rasterize(
        back,
        out_shape=(10, 10),
        transform=rio.transform.from_origin(382000, 5644000, 0.2, 0.2),
    )
    assert arr.sum() == 25 and arr[:5, :5].all()
    assert objects(frame, back, box(381999, 5643998, 382002, 5644001))["tp"] == 1


def test_cli_synthetic(tmp_path):
    torch.set_num_threads(2)
    torch.manual_seed(42)
    model = UNet()
    weights = tmp_path / "synthetic.pt"
    optim = torch.optim.AdamW(model.parameters())
    v = model(torch.randn(2, 3, 64, 64)).mean()
    v.backward()
    optim.step()
    torch.save(
        dict(
            model=model.state_dict(),
            optimizer=optim.state_dict(),
            epoch=1,
            config=dict(architecture="UNet-R18", normalization="x/127.5-1"),
        ),
        weights,
    )
    restored = restore(weights, "cpu")
    resumed = torch.optim.AdamW(restored.parameters())
    resumed.load_state_dict(torch.load(weights, weights_only=True)["optimizer"])
    assert len(resumed.state) == len(optim.state) > 0
    with torch.no_grad():
        restored.head.weight.zero_()
        restored.head.bias.fill_(1)
    torch.save(
        dict(
            model=restored.state_dict(),
            config=dict(architecture="UNet-R18", normalization="x/127.5-1"),
        ),
        weights,
    )
    img = tmp_path / "Prüfung 1.tif"
    for crs in [4326, 25833]:
        with rio.open(
            img,
            "w",
            driver="GTiff",
            height=32,
            width=32,
            count=3,
            crs=crs,
            dtype="uint8",
            transform=rio.transform.from_origin(382000, 5644000, 0.2, 0.2),
        ) as src:
            src.write(np.ones((3, 32, 32), dtype="uint8"))
        if crs == 4326:
            with rio.open(img) as src, pytest.raises(ValueError):
                grid(src)
    out = tmp_path / "pred.gpkg"
    command(["extract", str(img), str(weights), str(out)])
    g = gpd.read_file(out)
    assert len(g) == 1 and g.area.iloc[0] == pytest.approx(40.96)
    support = tmp_path / "support.gpkg"
    gpd.GeoDataFrame(geometry=g.buffer(1), crs=25833).to_file(support)
    m = tmp_path / "metrics.json"
    command(["evaluate", str(out), str(out), str(support), str(m)])
    assert json.loads(m.read_text())["f1"] == 1
    with pytest.raises(SystemExit):
        command(["predict"])
