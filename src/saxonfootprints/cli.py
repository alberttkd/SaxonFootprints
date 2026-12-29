import argparse
import json
import sys
from pathlib import Path
import subprocess
import yaml


def evaluate(prediction, reference, support, out, iou=0.5):
    import geopandas as gpd
    from .metrics import objects
    from .acquisition import atomic

    layers = []
    for path in (reference, prediction, support):
        g = gpd.read_file(path)
        if g.crs is None:
            raise ValueError("Missing CRS")
        if (
            not g.is_valid.all()
            or not g.geom_type.isin(["Polygon", "MultiPolygon"]).all()
        ):
            raise ValueError("Valid polygons required")
        layers.append(g.to_crs(25833).geometry.values)
    import shapely

    m = objects(layers[0], layers[1], shapely.union_all(layers[2]), iou)
    atomic(Path(out), dict(crs="EPSG:25833", threshold=iou, **m))


def command(args):
    p = argparse.ArgumentParser(prog="saxon")
    p.add_argument("--config", type=Path)
    sub = p.add_subparsers(dest="action", required=True)
    for k in (
        "doctor",
        "download",
        "qa",
        "prepare",
        "split",
        "report",
        "package-plugin",
        "reproduce",
    ):
        sub.add_parser(k)
    t = sub.add_parser("train")
    t.add_argument(
        "run", choices=["pilot", "E1", "E2", "E1_43", "E2_43", "E1_44", "E2_44"]
    )
    t.add_argument("--epochs", type=int, default=40)
    for action in ("predict", "extract", "vectorize", "evaluate"):
        a = sub.add_parser(action)
        if action in ("predict", "extract"):
            a.add_argument("image")
            a.add_argument("weights")
            a.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
        if action == "vectorize":
            a.add_argument("prob")
        if action in ("vectorize", "extract"):
            a.add_argument("--threshold", type=float, default=0.5)
            a.add_argument("--area", type=float, default=0)
            a.add_argument("--tolerance", type=float, default=0)
        if action == "evaluate":
            for k in ["prediction", "reference", "support"]:
                a.add_argument(k)
            a.add_argument("--iou", type=float, default=0.5)
        a.add_argument("out")
    ns = p.parse_args(args)
    if ns.config:
        opts = yaml.safe_load(ns.config.read_text())[ns.action]
        if set(opts) - {"threshold", "area", "tolerance", "device", "iou", "epochs"}:
            raise ValueError("Unknown configuration option")
        sub.choices[ns.action].set_defaults(**opts)
        ns = p.parse_args(args)
    kw = vars(ns)
    action = kw.pop("action")
    kw.pop("config")
    if action == "doctor":
        import torch
        import rasterio

        print(
            json.dumps(
                dict(
                    torch=torch.__version__,
                    cuda=torch.cuda.is_available(),
                    rasterio=rasterio.__version__,
                )
            )
        )
    elif action == "download":
        from .acquisition import download

        download()
    elif action == "prepare":
        from .preprocess import run

        run()
    elif action == "split":
        from .splits import split

        split()
    elif action == "train":
        subprocess.run(
            [sys.executable, "orchestration/job.py", ns.run, str(ns.epochs)], check=True
        )
    elif action == "evaluate":
        evaluate(**kw)
    elif action in ("predict", "vectorize", "extract"):
        from .inference import predict, vectorize

        if action == "predict":
            predict(**kw)
        elif action == "vectorize":
            vectorize(**kw)
        else:
            prob = Path(ns.out).with_suffix(".prob.tif")
            predict(ns.image, ns.weights, prob, ns.device)
            vectorize(prob, ns.out, ns.threshold, ns.area, ns.tolerance)
    else:
        script = {
            "qa": "qa_map",
            "package-plugin": "package_plugin",
            "report": "report",
            "reproduce": "reproduce",
        }[action]
        subprocess.run([sys.executable, f"scripts/{script}.py"], check=True)
    print(json.dumps(dict(action=action, status="ok")))


def main():
    try:
        command(sys.argv[1:])
    except Exception as exc:
        print(json.dumps(dict(status="error", error=str(exc))), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
