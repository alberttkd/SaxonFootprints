"""Audit the printed tables against the archived run, then typeset."""

import csv
import json
from pathlib import Path
import typst

R = Path("reports")
M = R / "metrics"


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def records(p):
    with p.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def verify_examples(source, models, metrics):
    street = records(R / "atlas/street.csv")
    keys = {(r["run"], int(r["unit"])) for r in street}
    if len(street) != 30 or keys != {(k, n) for k in models for n in range(1, 6)}:
        raise ValueError("Check Figure 1 coverage of runs and units")
    if any(r["matched"] != "False" or float(r["iou"]) >= 0.50 for r in street):
        raise ValueError("Check individual matches in Figure 1")
    closest = max(street, key=lambda r: float(r["iou"]))
    unit = next(r for r in street if r["run"] == "E2" and r["unit"] == "2")
    if (closest["run"], closest["unit"], unit["best_iou_id"]) != ("E2_44", "2", "1254"):
        raise ValueError("Check Figure 1 identifiers")
    area = float(unit["area_m2"])
    intersection = float(unit["intersection_m2"])
    excess = float(unit["predicted_m2"]) - intersection
    clearing = {r["landmark"]: r for r in records(R / "atlas/clearing.csv")}
    rect, circle = clearing["north rectangle"], clearing["circle"]
    if (
        int(rect["positive"])
        or float(rect["coverage"])
        or not 0 < float(circle["coverage"]) < 0.5
    ):
        raise ValueError("Check Figure 10 omission classes")
    for label in (
        f"Of the {area:.1f} m² inside building 2, polygon 1254 covers {intersection:.1f} m²",
        f"{excess:.1f} m² outside",
        f"coverage is {intersection / area:.1%} and IoU is {intersection / (area + excess):.3f}",
        f"{float(closest['iou']):.3f} IoU, for building 2",
        f"{int(rect['pixels']):,} pixel centres",
        f"highest score was {float(rect['peak']):.3f}",
        f"{circle['positive']} of its {int(circle['pixels']):,} pixels",
    ):
        if label not in source:
            raise ValueError("Check manuscript evidence for " + label)
    for run, d in metrics.items():
        raw, final = d["raw"], d["processed"]
        if final["f1"] <= raw["f1"] or raw["tp"] - final["tp"] != {
            "E2": 1,
            "E2_43": 2,
        }.get(run, 0):
            raise ValueError("Check polygon processing summary for " + run)


def verify(source):
    models = read(M / "freeze.json")["models"]
    metrics = read(M / "summary.json")
    jobs = read(R / "training/timing.json")
    pixels = {(r["run"], r["region"]): r for r in records(M / "pixels.csv")}
    omissions = records(R / "atlas/omissions.csv")
    if len(models) != 6 or len(omissions) != 12:
        raise ValueError("Incomplete paired evaluation")
    verify_examples(source, models, metrics)
    for key, cfg in models.items():
        name, _, seed = key.partition("_")
        seed = int(seed or 42)

        def row(*values):
            expected = (
                "(" + ",".join(json.dumps(x) for x in (name, seed, *values)) + ")"
            )
            if expected not in source:
                raise ValueError("Check manuscript row " + expected)

        history = read(R / "training" / key / "curves.json")
        best = max(history, key=lambda r: r["iou"])
        seconds = sum(j["elapsed"] for j in jobs if j["name"] == key)
        row(
            len(history),
            best["epoch"],
            format(best["iou"], ".3f"),
            format(cfg["threshold"], ".2f"),
            round(seconds),
        )

        def rate(v):
            return format(float(v), ".3f").removeprefix("0")

        row(
            *(
                rate(pixels[key, s]["iou"])
                for s in ("internal", "Pirna", "Seiffen", "external")
            ),
            *(rate(pixels[key, "external"][m]) for m in ("precision", "recall", "f1")),
        )
        d = metrics[key]["processed"]
        row(
            rate(metrics[key]["raw"]["f1"]),
            rate(d["f1"]),
            *(d[k] for k in ("tp", "fp", "fn", "splits", "merges")),
        )
        row(
            format(d["error_m2"], "+.2f"),
            format(d["abs_m2"], ".2f"),
            format(d["distance_m"], ".2f"),
            rate(d["iou"]),
            rate(d["iou_quartiles"][1]),
        )
        a, b, c = (
            sum(int(r[field]) for r in omissions if r["run"] == key)
            for field in ("no_intersection", "partial", "majority")
        )
        if a + b + c != d["fn"] or f'#bar("{name}   {seed}",{a},{b},{c})' not in source:
            raise ValueError("Check omission totals " + key)


def render():
    src = R / "SaxonFootprints.typ"
    verify(src.read_text(encoding="utf8"))
    pdf = typst.compile(
        str(src), root=".", font_paths=["reports/atlas/fonts"], timestamp=1798502400
    )
    src.with_suffix(".pdf").write_bytes(pdf)


if __name__ == "__main__":
    render()
