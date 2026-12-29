import json
import os
import random
import time
import sys
from pathlib import Path
import numpy as np
import rasterio as rio
from rasterio.windows import Window
import geopandas as gpd
import torch
from .models import UNet, loss
from .acquisition import digest, atomic
from .preprocess import OUT
from .metrics import scores


def load(rows):
    cache = {}
    for tile, part in rows.groupby("tile"):
        path = Path("data/raw") / (tile.removesuffix("_tiff") + ".tif")
        with rio.open(path) as src, rio.open(OUT / tile / "mask.tif") as mask:
            for r in part.itertuples():
                w = Window(r.col, r.row, 512, 512)
                cache[r.id] = (
                    torch.from_numpy(src.read(window=w)),
                    torch.from_numpy(mask.read(1, window=w)),
                )
    return cache


def batch(cache, ids, augment=False):
    x, y = [torch.stack(t).cuda() for t in zip(*(cache[i] for i in ids))]
    x = x.float() / 127.5 - 1
    if augment:
        k = random.randrange(4)
        x, y = [t.rot90(k, (-2, -1)) for t in (x, y)]
        if random.random() < 0.5:
            x, y = x.flip(-1), y.flip(-1)
        x = (x * random.uniform(0.9, 1.1) + random.uniform(-0.05, 0.05)).clamp(-1, 1)
    return x, y


def train(name, epochs):
    seed = int(name.split("_")[1]) if "_" in name else 42
    t0 = time.monotonic()
    run = Path("runs") / name
    run.mkdir(exist_ok=True)
    split = Path("data/manifests/split.json")
    spec = json.loads(split.read_text())
    groups = spec["groups"]
    data_hash = digest(Path("data/manifests/download.json"))
    if data_hash != spec["source"] or spec["protocol"] != digest(
        Path("docs/EXPERIMENT_PROTOCOL.md")
    ):
        raise ValueError("Fingerprint mismatch")
    config = dict(
        run=name,
        epochs=epochs,
        seed=seed,
        split=digest(split),
        source=data_hash,
        architecture="UNet-R18",
        normalization="x/127.5-1",
        torch=str(torch.__version__),
        gpu=torch.cuda.get_device_name(),
        lr=0.0003,
        batch=2,
    )
    torch.manual_seed(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    model = UNet().cuda()
    opt = torch.optim.AdamW(model.parameters(), lr=0.0003)
    sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    scaler = torch.amp.GradScaler("cuda")
    last = run / "last.pt"
    curves = []
    best = -1
    if last.exists():
        state = torch.load(last, map_location="cpu", weights_only=True)
        if state["config"] != config:
            raise ValueError("Incompatible checkpoint")
        for obj, key in [
            (model, "model"),
            (opt, "optimizer"),
            (sch, "scheduler"),
            (scaler, "scaler"),
        ]:
            obj.load_state_dict(state[key])
        curves, best = state["curves"], state["best"]
    pilot = name == "pilot"
    ids = (
        sorted(set(groups["E1"]) & set(groups["E2"]))[:8]
        if pilot
        else groups[name.split("_")[0]]
    )
    val = ids if pilot else groups["validation"]
    if not ids:
        raise ValueError("No training patches")
    rows = gpd.read_file(OUT / "manifest.gpkg")
    cache = load(rows[rows.id.isin(ids + val)])
    for epoch in range(len(curves), epochs):
        if curves and len(curves) - 1 - np.argmax([v["iou"] for v in curves]) >= 7:
            break
        start = time.monotonic()
        random.seed(seed + epoch)
        order = random.sample(ids, len(ids))
        model.train()
        losses = []
        for i in range(0, len(ids), 2):
            if Path("runs/STOP").exists() or time.time() >= float(
                os.environ["TRAIN_UNTIL"]
            ):
                return
            x, y = batch(cache, order[i : i + 2], not pilot)
            opt.zero_grad(set_to_none=True)
            with torch.autocast("cuda"):
                v = loss(model(x), y, y != 255)
            if not torch.isfinite(v):
                raise ValueError("Nonfinite loss")
            scaler.scale(v).backward()
            scaler.step(opt)
            scaler.update()
            losses.append(v.item())
        sch.step()
        model.eval()
        total = torch.zeros(4, dtype=torch.long, device="cuda")
        with torch.inference_mode():
            for i in range(0, len(val), 2):
                x, y = batch(cache, val[i : i + 2])
                pred = model(x) >= 0
                total += torch.bincount((2 * y.long() + pred)[y != 255], minlength=4)
        m = scores(total.tolist())
        if m["iou"] is None:
            raise ValueError("Undefined IoU")
        curves.append(
            dict(
                epoch=epoch + 1,
                loss=float(np.mean(losses)),
                seconds=time.monotonic() - start,
                elapsed=time.monotonic() - t0,
                vram=torch.cuda.max_memory_allocated(),
                **m,
            )
        )
        print(curves[-1], flush=True)
        weights = dict(config=config, model=model.state_dict(), epoch=epoch + 1)
        if m["iou"] > best:
            best = m["iou"]
            torch.save(weights, run / "best.tmp")
            os.replace(run / "best.tmp", run / "best.pt")
        torch.save(
            dict(
                **weights,
                best=best,
                curves=curves,
                optimizer=opt.state_dict(),
                scheduler=sch.state_dict(),
                scaler=scaler.state_dict(),
            ),
            run / "last.tmp",
        )
        os.replace(run / "last.tmp", last)
        atomic(run / "curves.json", curves)
    atomic(
        run / "complete.json",
        dict(
            config=config, best=best, epoch=len(curves), sha256=digest(run / "best.pt")
        ),
    )


if __name__ == "__main__":
    train(sys.argv[1], int(sys.argv[2]))
