from .preprocess import OUT
from .acquisition import atomic, digest
import numpy as np
import pandas as pd
import geopandas as gpd
from pathlib import Path
import json
import hashlib
import shapely as sh


def ids(frame):
    return {i for row in frame.ids for i in json.loads(row)}


def audit(train, test, separated):
    union = sh.union_all(test.geometry)
    overlap = float(train.intersection(union).area.sum())
    shared = len(ids(train) & ids(test))
    dist = float(train.distance(union).min())
    if overlap > 0.001 or (separated and (shared or dist < 200)):
        raise ValueError((overlap, shared, dist))
    return dict(shared_m2=overlap, shared_ids=shared, min_m=dist)


def split():
    paths = sorted(
        OUT.glob("*/qa.json"), key=lambda p: json.loads(p.read_text())["block"]
    )
    if len(paths) != 10:
        raise ValueError("Missing QA")
    boxes = [sh.box(*json.loads(p.read_text())["bounds"]) for p in paths]
    if sh.union_all(boxes).area != 40000000:
        raise ValueError("Duplicate coverage")
    frames = [gpd.read_file(p.parent / "windows.gpkg") for p in paths]
    refs = [
        set(gpd.read_file(p.parent / "reference.gpkg").OI.astype(str)) for p in paths
    ]
    df = pd.concat(frames, ignore_index=True)
    df["rank"] = df.id.map(lambda x: hashlib.sha256(("42:" + x).encode()).hexdigest())
    df = df.sort_values("rank")

    def away(f, blocks):
        banned = set.union(*(refs[b] for b in blocks))
        poly = sh.union_all([boxes[b] for b in blocks])
        return f[
            (f.distance(poly) >= 200)
            & f.ids.map(lambda x: not banned.intersection(json.loads(x)))
        ]

    dev = away(df[(df.valid == 1) & (df.block < 8)], [8, 9])
    val = dev[dev.block.isin([3, 7])].groupby("block").head(96)
    pool = away(dev, [3, 7])
    test = pool[pool.block.isin([0, 4])].groupby("block").head(64)
    if len(test) != 128 or len(val) != 192:
        raise ValueError("Insufficient held-out patches")
    pool = pool.drop(test.index).copy()
    pool["bin"] = np.where(pool.fraction == 0, 0, np.where(pool.fraction <= 0.1, 1, 2))
    clean = away(pool, [0, 4])
    a, b = [], []
    for (city, group), part in clean.groupby(["region", "bin"]):
        n = min(128, len(part))
        a.extend(pool[(pool.region == city) & (pool.bin == group)].head(n).index)
        b.extend(part.head(n).index)
    if not a or len(a) != len(b):
        raise ValueError("Unmatched pools")
    groups = dict(
        E1=df.loc[a],
        E2=df.loc[b],
        validation=val,
        internal=test,
        external=df[df.block >= 8],
    )
    checks = {}
    for k in ["E1", "E2", "internal", "validation"]:
        for target in ["internal", "validation", "external"]:
            if k == target or (k == "validation" and target == "internal"):
                continue
            checks[k + "_" + target] = audit(
                groups[k], groups[target], (k, target) != ("E1", "internal")
            )
    for name, g in groups.items():
        df[name] = df.index.isin(g.index)
    summary = {
        name: dict(
            n=len(g),
            mean_fg=float(g.fraction.mean()),
            blocks=sorted(map(int, g.block.unique())),
        )
        for name, g in groups.items()
    }
    dst = Path("data/manifests/split.json")
    payload = dict(
        seed=42,
        source=digest(Path("data/manifests/download.json")),
        protocol=digest(Path("docs/EXPERIMENT_PROTOCOL.md")),
        groups={k: list(g.id) for k, g in groups.items()},
        checks=checks,
        summary=summary,
    )
    if dst.exists() and json.loads(dst.read_text()) != payload:
        raise ValueError("Frozen split differs")
    df.to_file(OUT / "manifest.gpkg", driver="GPKG")
    atomic(dst, payload)
    print(summary, checks, flush=True)


if __name__ == "__main__":
    split()
