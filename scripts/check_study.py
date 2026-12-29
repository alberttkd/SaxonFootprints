"""Check the published study against the immutable v0.1.0 evidence."""

from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean


def read(name):
    return json.loads(Path(name).read_text(encoding="utf-8"))


def check():
    study = Path("README.md").read_text(encoding="utf-8")
    for link in re.findall(r"\]\(([^)#]+)", study):
        if not link.startswith("https://") and not Path(link).is_file():
            raise ValueError(f"Missing README target: {link}")
    frozen = read("reports/metrics/freeze.json")
    split = read("data/manifests/split.json")
    for name, signature in (
        ("data/manifests/split.json", frozen["split"]),
        ("data/manifests/download.json", split["source"]),
        ("docs/EXPERIMENT_PROTOCOL.md", split["protocol"]),
    ):
        if sha256(Path(name).read_bytes()).hexdigest() != signature:
            raise ValueError(f"Changed evidence: {name}")
    results = read("reports/metrics/summary.json")
    columns = (
        ("internal", "iou"),
        ("external", "iou"),
        ("external", "f1"),
        ("raw", "f1"),
        ("processed", "f1"),
    )
    for arm in ("E1", "E2"):
        runs = [results[arm + suffix] for suffix in ("", "_43", "_44")]
        cells = [
            f"{mean(run[key][metric] for run in runs):.4f}" for key, metric in columns
        ]
        row = next(
            line for line in study.splitlines() if line.startswith("| " + arm + " ")
        )
        if [x.strip() for x in row.split("|")[2:-1]] != cells:
            raise ValueError(f"Check README means for {arm}")
    print(
        "Verified local links, protocol, data manifest, split and ten published means."
    )


if __name__ == "__main__":
    check()
