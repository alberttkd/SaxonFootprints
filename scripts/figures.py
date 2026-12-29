from saxonfootprints.preprocess import OUT
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import geopandas as gpd
import rasterio as rio
from rasterio.windows import Window
import json

R = Path("reports")
M = R / "metrics"
F = R / "figures"
F.mkdir(exist_ok=True, parents=True)
colors = ["#087777", "#c55634"]
ink = "#132e43"
plt.rcParams.update(
    {
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": ink,
        "text.color": ink,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "figure.facecolor": "white",
        "axes.edgecolor": "#b3c4c7",
    }
)


def read(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def finish(fig, key):
    fig.savefig(F / (key + ".png"), dpi=180, bbox_inches="tight")
    plt.close(fig)


def maps():
    df = gpd.read_file(OUT / "manifest.gpkg")
    sites = ["Freiberg", "Chemnitz", "Pirna", "Seiffen"]
    fig, ax = plt.subplots(figsize=(9, 4.2), layout="constrained")
    for n, (name, group) in enumerate(df.groupby("region")):
        x, y = group.total_bounds[:2] / 1000
        for _, block in group.groupby("block"):
            a, b = block.total_bounds[:2] / 1000
            ax.add_patch(
                mpatches.Rectangle(
                    (a, b),
                    2,
                    2,
                    facecolor=colors[int(block.block.min() >= 8)],
                    ec="white",
                )
            )
        ax.text(
            x + 1.5,
            y - 2.5,
            "Seiffen" if "Seiffen" in name else name.replace("Stadt ", ""),
            ha="center",
        )
    ax.set(
        xlim=(342, 435),
        ylim=(5603, 5655),
        aspect="equal",
        xlabel="Easting (km)    /    ETRS89, UTM 33N",
        ylabel="Northing (km)",
    )
    ax.grid(alpha=0.15)
    ax.legend(
        handles=[
            mpatches.Patch(color=c, label=k)
            for c, k in zip(colors, ["Development", "External"])
        ],
        loc="lower right",
        frameon=False,
    )
    finish(fig, "area")
    fig, axes = plt.subplots(2, 2, figsize=(8, 7.7), layout="constrained")
    keys = ["E1", "internal", "validation"]
    for row in [0, 1]:
        subset = df[df.block.between(4 * row, 4 * row + 3)]
        for col in [0, 1]:
            keys[0] = ["E1", "E2"][col]
            ax = axes[row, col]
            subset.plot(ax=ax, color="#edeff2", edgecolor="white", linewidth=0.1)
            for k, c in zip(keys, [colors[0], colors[1], "#8673ac"]):
                subset[subset[k]].plot(
                    ax=ax, color=c, edgecolor="white", linewidth=0.12
                )
            ax.set_title(sites[row] + "    /    " + keys[0])
            ax.set_aspect("equal")
            ax.ticklabel_format(useOffset=False, style="plain")
            ax.tick_params(labelsize=7)
            ax.set_xticks(
                np.arange(subset.total_bounds[0], subset.total_bounds[2], 1000)
            )
            ax.set_yticks(
                np.arange(subset.total_bounds[1], subset.total_bounds[3], 1000)
            )
    fig.legend(
        handles=[
            mpatches.Patch(color=c, label=k)
            for c, k in zip(
                [colors[0], colors[1], "#8673ac", "#edeff2"],
                ["Train", "Internal test", "Validation", "Unused"],
            )
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, -0.05),
        ncol=4,
        frameon=False,
    )
    finish(fig, "splits")


def curves():
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    for key, c in zip(["E1", "E2"], colors):
        for suffix in ["", "_43", "_44"]:
            data = read(Path("runs") / (key + suffix) / "curves.json")
            for ax, k in zip(axes, ["loss", "iou"]):
                ax.plot(
                    [m["epoch"] for m in data],
                    [m[k] for m in data],
                    color=c,
                    label=key if not suffix else None,
                    alpha=0.55 if suffix else 1,
                    lw=1 if suffix else 2,
                )
                ax.set_xlabel("Epoch")
                ax.grid(axis="y", alpha=0.2)
    axes[0].set_title("Training loss")
    axes[1].set_title("Validation foreground IoU")
    axes[1].legend(frameon=False)
    finish(fig, "training")


def comparison():
    summary = read(M / "summary.json")
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), layout="constrained")
    for ax, k, title in zip(
        axes,
        ["internal", "external", "processed"],
        ["Internal IoU", "External IoU", "External object F1"],
    ):
        for i, suffix in enumerate(["", "_43", "_44"]):
            a, b = [
                summary[n + suffix][k]["f1" if k == "processed" else "iou"]
                for n in ("E1", "E2")
            ]
            ax.plot([a, b], [i, i], lw=2, c="#cad5da")
            ax.scatter([a, b], [i, i], s=56, c=colors, zorder=3)
        ax.set_yticks([0, 1, 2], ["42", "43", "44"])
        ax.set_title(title)
        ax.set_ylim(2.6, -0.6)
        ax.grid(axis="x", alpha=0.2)
        ax.xaxis.set_major_locator(plt.MaxNLocator(4))
    axes[0].set_ylabel("Training seed")
    finish(fig, "comparison")


def examples():
    cfg = read(M / "freeze.json")["models"]["E2"]
    for block, code, label in [(8, "pirna", "Pirna"), (9, "seiffen", "Seiffen")]:
        qa = next(read(p) for p in OUT.glob("*/qa.json") if read(p)["block"] == block)
        tile = qa["tile"]
        folder = Path("runs/E2") / tile
        ref = gpd.read_file(OUT / tile / "reference.gpkg")
        pred = gpd.read_file(folder / "processed.gpkg")
        matches = read(M / ("E2_" + tile + ".json"))["processed"]["matches"]
        pred["matched"] = pred.index.isin([m["pred"] for m in matches])
        ref["matched"] = ref.index.isin([m["ref"] for m in matches])
        with (
            rio.open(OUT / tile / "mask.tif") as dst,
            rio.open(folder / "probability.tif") as prob,
            rio.open(Path("data/raw") / (tile.removesuffix("_tiff") + ".tif")) as src,
        ):
            # Centre the example on the reference centroid nearest the tile centre.
            centre = ref.geometry.centroid
            idx = centre.distance(sh_point(src.xy(5000, 5000))).idxmin()
            r, c = src.index(centre[idx].x, centre[idx].y)
            window = Window(
                max(0, min(c - 512, 8976)), max(0, min(r - 512, 8976)), 1024, 1024
            )
            x, b, u, t = src.window_bounds(window)
            rgb = src.read(window=window).transpose(1, 2, 0)
            p = prob.read(1, window=window) >= cfg["threshold"]
            y = dst.read(1, window=window) == 1
            err = np.zeros((1024, 1024, 4))
            err[p & ~y] = [0.97, 0.34, 0.15, 0.85]
            err[y & ~p] = [0.14, 0.65, 0.99, 0.9]
            fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), layout="constrained")
            for ax, title in zip(
                axes, ["Reference outlines", "E2 processed footprints", "Pixel errors"]
            ):
                ax.imshow(rgb, extent=(x, u, b, t))
                ax.set_title(title)
                ax.axis("off")
            ref.cx[x:u, b:t].boundary.plot(ax=axes[0], color="#f9de72", linewidth=0.75)
            for ok, color in [(True, "#61ffda"), (False, "#fb724e")]:
                subset = pred[pred.matched == ok].cx[x:u, b:t]
                if len(subset):
                    subset.boundary.plot(ax=axes[1], color=color, linewidth=0.9)
            axes[2].imshow(err, extent=(x, u, b, t))
            for ax in axes:
                ax.set(xlim=(x, u), ylim=(b, t))
            axes[0].plot([x + 8, x + 58], [b + 9, b + 9], c="white", lw=3)
            axes[0].text(
                x + 8,
                b + 13,
                "50 m",
                color="white",
                bbox=dict(facecolor=ink, alpha=0.8, pad=1),
            )
            fig.suptitle(
                f"{label}    /    SW {x:.1f} E, {b:.1f} N    /    EPSG:25833    /    {qa['dates'][0]}",
                fontsize=10,
            )
            finish(fig, code)
            fig, axes = plt.subplots(1, 2, figsize=(8, 4), layout="constrained")
            for ax, frame, title in zip(axes, [ref, pred], ["Reference", "Predicted"]):
                frame.plot(ax=ax, color=np.where(frame.matched, "#2b8a83", "#d76542"))
                lft, bot, right, top = src.bounds
                ax.set(xlim=(lft, right), ylim=(bot, top))
                ax.set_title(label + "   /   " + title)
                ax.axis("off")
            finish(fig, code + "_matches")


def sh_point(xy):
    from shapely import Point

    return Point(*xy)


if __name__ == "__main__":
    maps()
    if (M / "summary.json").exists():
        curves()
        comparison()
        examples()
