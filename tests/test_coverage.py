"""Training, geospatial and QGIS packaging regressions."""

import json
import random
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import rasterio as rio
import torch
from shapely import box, Polygon

from saxonfootprints import train as T
from saxonfootprints.cli import command
from saxonfootprints.inference import vectorize
from saxonfootprints.metrics import counts, objects, scores

ROOT = Path(__file__).resolve().parents[1]


# train-only augmentation ---------------------------------------------------


def make_cache():
    rng = np.random.default_rng(0)
    cache = {}
    for i in range(3):
        y = (rng.random((16, 16)) > 0.5).astype("uint8")
        y[0, :4] = 255
        x = np.where(y == 1, 255, 0).astype("uint8")
        x = np.stack([x, x, x])
        cache[i] = (torch.from_numpy(x), torch.from_numpy(y))
    return cache


def test_batch_without_augmentation_is_untouched(monkeypatch):
    monkeypatch.setattr(torch.Tensor, "cuda", lambda self: self, raising=False)
    cache = make_cache()
    random.seed(1)
    for _ in range(20):
        x, y = T.batch(cache, [0, 1])
        assert torch.equal(y, torch.stack([cache[0][1], cache[1][1]]))
        want = torch.stack([cache[0][0], cache[1][0]]).float() / 127.5 - 1
        assert torch.equal(x, want)


def test_augmentation_moves_image_and_mask_together(monkeypatch):
    monkeypatch.setattr(torch.Tensor, "cuda", lambda self: self, raising=False)
    cache = make_cache()
    original = torch.stack([cache[0][1], cache[1][1]])
    changed = brightness = 0
    for seed in range(40):
        random.seed(seed)
        x, y = T.batch(cache, [0, 1], True)
        valid = y != 255
        # Brightness jitter cannot flip the sign of +-1 pixels, so the image
        # foreground must still coincide with the (transformed) mask.
        assert torch.equal((x[:, 0] > 0)[valid], (y == 1)[valid])
        assert x.min() >= -1 and x.max() <= 1
        changed += not torch.equal(y, original)
        brightness += not torch.all(x[:, 0].abs()[valid] == 1)
    assert changed > 10 and brightness > 10


# plugin packaging ------------------------------------------------------------


def package(tmp_path):
    shutil.copytree(
        ROOT / "qgis_plugin",
        tmp_path / "qgis_plugin",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "package_plugin.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )


def test_plugin_zip_layout(tmp_path):
    done = package(tmp_path)
    assert done.returncode == 0, done.stderr
    with zipfile.ZipFile(tmp_path / "release/v0.1.0/saxonfootprints-0.1.0.zip") as z:
        names = z.namelist()
        assert all(n.startswith("saxonfootprints/") for n in names)
        assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
        assert {
            "saxonfootprints/" + f
            for f in ("__init__.py", "metadata.txt", "provider.py")
        } <= set(names)
        meta = dict(
            line.split("=", 1)
            for line in z.read("saxonfootprints/metadata.txt").decode().splitlines()
            if "=" in line
        )
    assert {"name", "qgisMinimumVersion", "version", "author", "description"} <= set(
        meta
    )
    assert meta["version"] == "0.1.0"


def test_plugin_packaging_rejects_missing_provider(tmp_path):
    shutil.copytree(
        ROOT / "qgis_plugin",
        tmp_path / "qgis_plugin",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (tmp_path / "qgis_plugin/saxonfootprints/provider.py").unlink()
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "package_plugin.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert done.returncode != 0 and "AssertionError" in done.stderr


# empty metric cases ------------------------------------------------------------


def test_empty_pixel_counts_are_undefined():
    c = counts([1, 0], [1, 1], np.array([False, False]))
    assert list(c) == [0, 0, 0, 0]
    assert all(scores(c)[k] is None for k in ("precision", "recall", "iou", "f1"))


def test_empty_object_sets():
    s = box(0, 0, 10, 10)
    both = objects([], [], s)
    assert both["precision"] is None and both["recall"] is None and both["f1"] is None
    assert both["bias"] is None and both["mean_iou"] is None and both["matches"] == []
    no_pred = objects([box(1, 1, 2, 2)], [], s)
    assert (
        no_pred["recall"] == 0 and no_pred["precision"] is None and no_pred["fn"] == 1
    )
    no_ref = objects([], [box(1, 1, 2, 2)], s)
    assert no_ref["precision"] == 0 and no_ref["recall"] is None and no_ref["fp"] == 1


# invalid geometry --------------------------------------------------------------

BOWTIE = Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])


def test_invalid_support_or_threshold_rejected():
    assert not BOWTIE.is_valid
    with pytest.raises(ValueError):
        objects([box(0, 0, 1, 1)], [box(0, 0, 1, 1)], BOWTIE)
    with pytest.raises(ValueError):
        objects([], [], box(0, 0, 1, 1), threshold=0)
    with pytest.raises(ValueError):
        objects([], [], Polygon())


def test_cli_evaluate_rejects_bad_layers(tmp_path):
    good = tmp_path / "good.gpkg"
    gpd.GeoDataFrame(geometry=[box(0, 0, 1, 1)], crs=25833).to_file(good)
    bad = tmp_path / "bad.gpkg"
    gpd.GeoDataFrame(geometry=[BOWTIE], crs=25833).to_file(bad)
    nocrs = tmp_path / "nocrs.gpkg"
    gpd.GeoDataFrame(geometry=[box(0, 0, 1, 1)]).to_file(nocrs)
    out = tmp_path / "m.json"
    for layer in (bad, nocrs):
        with pytest.raises(ValueError):
            command(["evaluate", str(layer), str(good), str(good), str(out)])
        with pytest.raises(ValueError):
            command(["evaluate", str(good), str(layer), str(good), str(out)])
    assert not out.exists()


def test_cli_rejects_unknown_option_and_missing_file(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("vectorize:\n  nonsense: 1\n")
    with pytest.raises(ValueError):
        command(["--config", str(cfg), "vectorize", "a.tif", "b.gpkg"])
    with pytest.raises(SystemExit):
        command(["train", "not-a-run"])
    with pytest.raises(SystemExit):
        command([])


# output schema, minimum area, parameters ----------------------------------------


def probability(tmp_path):
    data = np.zeros((100, 100), dtype="float32")
    data[10:20, 10:20] = 0.9  # 4 m2
    data[50:80, 50:80] = 0.9  # 36 m2
    prob = tmp_path / "prob.tif"
    with rio.open(
        prob,
        "w",
        driver="GTiff",
        height=100,
        width=100,
        count=1,
        crs=25833,
        dtype="float32",
        transform=rio.transform.from_origin(382000, 5644000, 0.2, 0.2),
    ) as dst:
        dst.write(data, 1)
    Path(str(prob) + ".json").write_text('{"image":"tile","model":"abc"}')
    return prob


def test_vectorize_schema_and_minimum_area(tmp_path):
    prob = probability(tmp_path)
    out = tmp_path / "all.gpkg"
    vectorize(prob, out)
    frame = gpd.read_file(out, layer="footprints")
    assert list(frame.columns) == [
        "building_id",
        "area_m2",
        "perimeter_m",
        "mean_prob",
        "source_tile",
        "model_version",
        "inference_date",
        "geometry",
    ]
    assert frame.crs.to_epsg() == 25833 and len(frame) == 2
    assert sorted(frame.area_m2.round(6)) == [4.0, 36.0]
    assert np.allclose(frame.area, frame.area_m2) and np.allclose(
        frame.length, frame.perimeter_m
    )
    assert frame.mean_prob.round(6).eq(0.9).all()
    assert set(frame.source_tile) == {"tile"} and set(frame.model_version) == {"abc"}
    assert sorted(frame.building_id) == [1, 2]
    assert (out.with_suffix(".mask.tif")).exists()
    kept = tmp_path / "kept.gpkg"
    vectorize(prob, kept, 0.5, 10)
    only = gpd.read_file(kept, layer="footprints")
    assert len(only) == 1 and only.area_m2.iloc[0] == pytest.approx(36)


def test_vectorize_rejects_bad_parameters(tmp_path):
    prob = probability(tmp_path)
    for kw in (dict(threshold=1.5), dict(area=-1), dict(tolerance=-1)):
        with pytest.raises(ValueError):
            vectorize(prob, tmp_path / "x.gpkg", **kw)


# training checkpoint resume -------------------------------------------------------


def test_training_resumes_from_last_checkpoint(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TRAIN_UNTIL", str(1e18))
    (tmp_path / "runs").mkdir()
    (tmp_path / "data/manifests").mkdir(parents=True)
    (tmp_path / "docs").mkdir()
    download = tmp_path / "data/manifests/download.json"
    protocol = tmp_path / "docs/EXPERIMENT_PROTOCOL.md"
    download.write_text("{}")
    protocol.write_text("protocol")
    (tmp_path / "data/manifests/split.json").write_text(
        json.dumps(
            dict(
                source=T.digest(download),
                protocol=T.digest(protocol),
                groups=dict(E1=["a", "b"], validation=["c"]),
            )
        )
    )
    rng = np.random.default_rng(0)
    cache = {
        k: (
            torch.from_numpy(rng.integers(0, 255, (3, 64, 64), dtype="uint8")),
            torch.from_numpy((rng.random((64, 64)) > 0.5).astype("uint8")),
        )
        for k in "abc"
    }
    # CI has no GPU: run the unchanged training code on CPU.
    monkeypatch.setattr(torch.Tensor, "cuda", lambda self: self, raising=False)
    monkeypatch.setattr(torch.nn.Module, "cuda", lambda self: self, raising=False)
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda *a: "cpu")
    monkeypatch.setattr(torch.cuda, "max_memory_allocated", lambda *a: 0)
    real_zeros = torch.zeros
    monkeypatch.setattr(
        torch, "zeros", lambda *a, **k: real_zeros(*a, **{**k, "device": "cpu"})
    )
    monkeypatch.setattr(
        T.gpd, "read_file", lambda *a: pd.DataFrame(dict(id=["a", "b", "c"]))
    )
    monkeypatch.setattr(T, "load", lambda rows: cache)
    real_batch = T.batch
    observed = set()

    def checked_batch(cache, ids, augment=False):
        assert set(ids) == ({"a", "b"} if augment else {"c"})
        observed.add(augment)
        return real_batch(cache, ids, augment)

    monkeypatch.setattr(T, "batch", checked_batch)
    monkeypatch.setattr(torch.backends.cudnn, "benchmark", False)

    stop = tmp_path / "runs/STOP"
    real_atomic = T.atomic

    def stop_after_first_epoch(path, data):
        real_atomic(path, data)
        if Path(path).name == "curves.json":
            stop.write_text("")

    monkeypatch.setattr(T, "atomic", stop_after_first_epoch)
    T.train("E1", 2)
    run = tmp_path / "runs/E1"
    first = torch.load(run / "last.pt", weights_only=True)
    assert observed == {True, False}
    assert len(first["curves"]) == 1 and not (run / "complete.json").exists()

    stop.unlink()
    monkeypatch.setattr(T, "atomic", real_atomic)
    T.train("E1", 2)
    done = json.loads((run / "complete.json").read_text())
    last = torch.load(run / "last.pt", weights_only=True)
    assert done["epoch"] == 2 and len(last["curves"]) == 2
    # Epoch 1 was kept, not retrained; epoch 2 continued the scheduler state.
    assert last["curves"][0] == first["curves"][0]
    assert last["curves"][1]["epoch"] == 2
    assert (
        last["scheduler"]["last_epoch"] == 2 and first["scheduler"]["last_epoch"] == 1
    )

    with pytest.raises(ValueError, match="Incompatible"):
        T.train("E1", 3)
