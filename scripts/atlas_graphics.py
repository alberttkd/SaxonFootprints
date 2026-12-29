"""All panels read frozen GIS layers, predictions or reported counts. No fitting."""

import json
from pathlib import Path
import saxonfootprints  # noqa: F401
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from matplotlib.collections import PatchCollection
import numpy as np
import geopandas as gpd
import rasterio as rio
from rasterio.windows import from_bounds

A = Path("reports/atlas")
M = Path("reports/metrics")
D = Path("data/processed")
for f in (A / "fonts").glob("*.otf"):
    fm.fontManager.addfont(str(f))
ink = "#182c32"
soft = "#667678"
pale = "#d4d9d4"
red = "#bc491c"
blue = "#006574"
amber = "#ffb448"
sky = "#62d9f4"
plt.rcParams.update(
    {
        "font.family": "Source Sans 3",
        "font.size": 9,
        "text.color": ink,
        "axes.edgecolor": pale,
        "axes.labelcolor": ink,
        "xtick.color": soft,
        "ytick.color": soft,
        "axes.spines.top": False,
        "axes.spines.left": False,
        "axes.spines.right": False,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "svg.hashsalt": "pirna",
        "svg.fonttype": "path",
        "axes.titleweight": 600,
        "axes.titlelocation": "left",
    }
)


def read(f):
    return json.loads(Path(f).read_text(encoding="utf-8"))


def save(fig, key):
    fig.savefig(A / (key + ".svg"), transparent=True, metadata={"Date": None}, dpi=305)
    plt.close(fig)


def label(ax, s):
    ax.text(0, 1.035, s, transform=ax.transAxes, weight=600, fontsize=10)


def scale(ax, x, y, w, c="white"):
    ax.plot([x, x + w], [y, y], lw=2, color=c)
    ax.text(x, y + w * 0.13, f"{w:g} m", color=c, fontsize=8, weight=600, va="bottom")


def layer(tile, rect, ax):
    left, b, r, t = rect
    with rio.open("data/raw/" + tile.removesuffix("_tiff") + ".tif") as ds:
        win = from_bounds(*rect, ds.transform)
        rgb = ds.read(window=win).transpose(1, 2, 0)
    ax.imshow(rgb, extent=(left, r, b, t))
    ax.set(xlim=(left, r), ylim=(b, t))
    ax.axis("off")


def case():
    tile = "dop20rgb_33424_5646_2_sn_tiff"
    g = gpd.read_file(D / tile / "reference.gpkg")
    p = gpd.read_file(Path("runs/E2") / tile / "processed.gpkg")
    target = p[p.building_id == 1254]
    refs = g[g.intersects(target.geometry.item())].copy()
    refs["north"] = refs.centroid.y
    refs = refs.sort_values("north", ascending=False)
    rect = (425008, 5646968, 425064, 5647070)
    fig, axes = plt.subplots(1, 3, figsize=(6.55, 4.0))
    fig.subplots_adjust(left=0.002, right=0.998, bottom=0.01, top=0.9, wspace=0.048)
    for i, ax in enumerate(axes):
        layer(tile, rect, ax)
        label(
            ax, ["a    Orthophoto", "b    Five reference units", "c    Polygon 1254"][i]
        )
        if i == 1:
            refs.plot(ax=ax, facecolor="#133e5090", edgecolor="white", linewidth=0.9)
            for k, pt in enumerate(refs.centroid):
                ax.text(
                    pt.x,
                    pt.y,
                    str(k + 1),
                    ha="center",
                    va="center",
                    color="white",
                    weight=600,
                    fontsize=9,
                )
        if i == 2:
            target.plot(ax=ax, facecolor="#ff76298c", edgecolor="#ffd29a", linewidth=1)
        if i == 0:
            scale(ax, 425012, 5646972, 20)
    save(fig, "case")


def location():
    root = Path("data/raw/relief")
    countries = gpd.read_file(
        next(root.glob("ne*admin*.zip")), bbox=(5, 47, 16, 56)
    ).to_crs(25833)
    state = countries[countries.name == "Sachsen"]
    rivers = gpd.read_file(
        next(root.glob("ne*rivers*.zip")), bbox=(11, 50, 16, 52)
    ).to_crs(25833)
    fig = plt.figure(figsize=(6.55, 2.95))
    ax = fig.add_axes([0.22, 0.01, 0.78, 0.98])
    state.plot(ax=ax, facecolor="#edede6", edgecolor="#818b81", linewidth=0.7)
    rivers.clip(state).plot(ax=ax, linewidth=0.7, color="#7faab6")
    ax.set(xlim=(245000, 520000), ylim=(5540000, 5743000))
    ax.axis("off")
    for x, y, name, dx, dy, group in [
        (354, 5632, "Chemnitz", -40, -11, 0),
        (384, 5644, "Freiberg", -34, 16, 0),
        (425, 5647, "Pirna", 17, 13, 1),
        (389, 5611, "Seiffen", 15, -15, 1),
    ]:
        c = [blue, red][group]
        ax.plot([x * 1000, (x + dx) * 1000], [y * 1000, (y + dy) * 1000], lw=0.65, c=c)
        ax.scatter(
            x * 1000,
            y * 1000,
            s=37,
            marker=["s", "o"][group],
            color=c,
            edgecolor="white",
            lw=0.8,
            zorder=3,
        )
        ax.text(
            (x + dx) * 1000,
            (y + dy + 3) * 1000,
            name,
            ha="center",
            va="bottom",
            fontsize=9,
            weight=600,
            color=c,
        )
    ax.text(307000, 5708000, "S A X O N Y", fontsize=8, color=soft)
    ax.text(415000, 5572000, "C Z E C H I A", fontsize=7.6, color=soft)
    ax.plot([270000, 320000], [5566000] * 2, color=ink, lw=1.6)
    ax.text(295000, 5570000, "50 km", ha="center", fontsize=8)
    ax.text(480000, 5570000, "N ↑", fontsize=9)
    ax = fig.add_axes([0, 0.27, 0.25, 0.68])
    countries[countries.admin == "Germany"].dissolve().plot(
        ax=ax, color="#d8dcd5", edgecolor=soft, lw=0.4
    )
    state.plot(ax=ax, color=ink)
    ax.axis("off")
    ax.text(0.5, -0.05, "Germany", ha="center", transform=ax.transAxes, fontsize=8.5)
    save(fig, "location")


def sampling():
    df = gpd.read_file(D / "manifest.gpkg")
    fig, axes = plt.subplots(1, 4, figsize=(6.55, 2.13))
    fig.subplots_adjust(left=0.002, right=0.998, top=0.92, bottom=0.14, wspace=0.06)
    for i, ax in enumerate(axes):
        sub = df[df.block.between(4 * (i // 2), 4 * (i // 2) + 3)]
        left, bot = sub.total_bounds[:2]
        ax.add_patch(
            Rectangle(
                (left, bot), 4000, 4000, facecolor="#eeeee9", edgecolor=pale, lw=0.5
            )
        )
        for key, c in [
            (("E1", "E2")[i % 2], blue),
            ("internal", red),
            ("validation", "#8173a0"),
        ]:
            patches = [
                Rectangle((g.bounds[0], g.bounds[1]), 102.4, 102.4)
                for g in sub[sub[key]].geometry
            ]
            ax.add_collection(
                PatchCollection(patches, facecolor=c, edgecolor="white", lw=0.13)
            )
        ax.axvline(left + 2000, color=ink, lw=0.45)
        ax.axhline(bot + 2000, color=ink, lw=0.45)
        ax.set(xlim=(left, left + 4000), ylim=(bot, bot + 4000), aspect="equal")
        ax.axis("off")
        label(ax, ("Freiberg", "Chemnitz")[i // 2] + "   /   " + ("E1", "E2")[i % 2])
    for i, (name, col) in enumerate(
        [
            ("Training", blue),
            ("Internal test", red),
            ("Validation", "#8173a0"),
            ("Unused", "#deded7"),
        ]
    ):
        fig.text(
            0.036 + i * 0.248,
            0.045,
            "■  " + name,
            color=col if i < 3 else soft,
            fontsize=8.5,
        )
    save(fig, "sampling")


def sites():
    for k, (code, title) in enumerate([("424_5646", "pirna"), ("388_5610", "forest")]):
        tile = "dop20rgb_33" + code + "_2_sn_tiff"
        folder = Path("runs/E2") / tile
        ref = gpd.read_file(D / tile / "reference.gpkg")
        pred = gpd.read_file(folder / "processed.gpkg")
        with rio.open(folder / "probability.tif") as ds:
            left, b, r, t = ds.bounds
            rect = (
                (424886, 5646898.2, 425090.8, 5647103)
                if not k
                else (388683, 5610946.2, 388887.8, 5611151)
            )
            win = from_bounds(*rect, ds.transform)
            prob = ds.read(1, window=win)
        with rio.open(D / tile / "mask.tif") as ds:
            y = ds.read(1, window=win) == 1
        fig, axes = plt.subplots(1, 3, figsize=(6.55, 2.45))
        fig.subplots_adjust(left=0.002, right=0.998, top=0.87, bottom=0, wspace=0.04)
        x0, y0, x1, y1 = rect
        for j, ax in enumerate(axes):
            label(
                ax,
                ["a    Cadastre", "b    Model outline", "c    Pixel disagreement"][j],
            )
            layer(tile, rect, ax)
            if j < 2:
                frame = [ref, pred][j].cx[x0:x1, y0:y1]
                frame.boundary.plot(
                    ax=ax, color=["#ffedbd", "#fafdfc"][j], linewidth=0.64
                )
            if not j:
                scale(ax, x0 + 12, y0 + 10, 50)
            if j == 2:
                a = np.zeros((*prob.shape, 4))
                a[(prob >= 0.4) & ~y] = [1, 0.51, 0.116, 0.94]
                a[(prob < 0.4) & y] = [0.16, 0.79, 1, 0.97]
                ax.imshow(a, extent=(x0, x1, y0, y1))
        save(fig, title + "_crop")
        fig, ax = plt.subplots(figsize=(3.18, 3.18))
        fig.subplots_adjust(0, 0, 1, 1)
        with rio.open("data/raw/" + tile.removesuffix("_tiff") + ".tif") as ds:
            rgb = ds.read(out_shape=(3, 1200, 1200))
            ax.imshow(
                rgb.mean(0),
                cmap="gray",
                vmin=0,
                vmax=255,
                extent=(left, r, b, t),
                alpha=0.34,
            )
        diag = np.load(Path("runs/edition") / code / "diagnostic.npz")
        valid = diag["valid"]
        hit = diag["paired"]
        covered = diag["high"] >= 0.5
        for mask, col in [
            (hit, blue),
            (valid & ~hit & covered, red),
            (valid & ~hit & ~covered, "#4f4b49"),
        ]:
            ref[mask].plot(ax=ax, color=col, edgecolor=col, lw=0.18)
        ax.add_patch(
            Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=1, ec="black")
        )
        ax.set(xlim=(left, r), ylim=(b, t))
        ax.axis("off")
        scale(ax, left + 90, b + 85, 500, ink)
        save(fig, title + "_plan")


def training():
    fig, axes = plt.subplots(1, 2, figsize=(6.55, 2.3))
    fig.subplots_adjust(left=0.065, bottom=0.18, top=0.83, right=0.97, wspace=0.22)
    for j, ax in enumerate(axes):
        for suffix, style in zip(["", "_43", "_44"], ["-", "--", ":"]):
            for name, col in [("E1", blue), ("E2", red)]:
                d = read(Path("reports/training") / (name + suffix) / "curves.json")
                vals = [x[["loss", "iou"][j]] for x in d]
                ax.plot(range(1, 1 + len(vals)), vals, style, c=col, lw=1.1)
                if j:
                    ax.scatter(
                        1 + np.argmax(vals),
                        max(vals),
                        s=16,
                        color=col,
                        edgecolors="white",
                        lw=0.45,
                        zorder=4,
                    )
        ax.set(
            xlim=(0, 40), xticks=[0, 10, 20, 30, 40], ylim=[(0.2, 0.7), (0.2, 0.7)][j]
        )
        ax.grid(axis="y", lw=0.45, color=pale)
        label(ax, ["a    Training loss", "b    Validation IoU"][j])
    save(fig, "learning")


def differences():
    d = read(M / "summary.json")
    fig, axes = plt.subplots(3, 1, figsize=(6.55, 3.95))
    fig.subplots_adjust(left=0.117, bottom=0.09, top=0.91, right=0.934, hspace=0.71)
    for i, (ax, key, title) in enumerate(
        zip(
            axes,
            ["internal", "external", "processed"],
            [
                "Internal foreground IoU",
                "External foreground IoU",
                "External object F1 after processing",
            ],
        )
    ):
        n = "f1" if i == 2 else "iou"
        ax.set(
            xlim=(-19, 19),
            ylim=(-0.55, 2.55),
            yticks=[0, 1, 2],
            yticklabels=["44", "43", "42"],
            xticks=[-15, -10, -5, 0, 5, 10, 15],
        )
        ax.axvline(0, color=ink, lw=0.8)
        ax.grid(axis="x", c=pale, lw=0.45)
        for j, suffix in enumerate(["_44", "_43", ""]):
            val = 100 * (d["E2" + suffix][key][n] - d["E1" + suffix][key][n])
            c = red if val > 0 else blue
            ax.plot([0, val], [j, j], c=c, lw=2)
            ax.scatter(val, j, s=34, color=c, zorder=3, marker="o" if val > 0 else "s")
            ax.text(
                val + (0.68 if val > 0 else -0.68),
                j,
                f"{val:+.2f}".replace("-", "−"),
                ha="left" if val > 0 else "right",
                va="center",
                color=c,
                fontsize=8.4,
                weight=600,
            )
        ax.text(0, 1.12, title, transform=ax.transAxes, weight=600, fontsize=10)
        ax.text(
            1,
            1.12,
            f"Mean   {np.mean([100 * (d['E2' + s][key][n] - d['E1' + s][key][n]) for s in ('', '_43', '_44')]):+.2f} pp",
            ha="right",
            transform=ax.transAxes,
            fontsize=9,
        )
        if i < 2:
            ax.tick_params(labelbottom=False)
    save(fig, "differences")


if __name__ == "__main__":
    case()
    location()
    sampling()
    sites()
    training()
    differences()
