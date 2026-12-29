"""Retrieve only the example inputs, validating both files before use."""

from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen
from tempfile import NamedTemporaryFile
from shutil import copyfileobj

BASE = "https://github.com/alberttkd/SaxonFootprints/releases/download/v0.1.0/"
SAMPLE = "b7711b751ee04ea03a5bcb858f94bbb3d7b6c37d065a3847c4612a97b9da3957"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release/v0.1.0"


def fetch(name, expected):
    target = OUT / name
    if target.exists():
        if sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Existing file differs from v0.1.0: {target}")
        return
    with NamedTemporaryFile(dir=OUT, delete=False) as temp:
        path = Path(temp.name)
    try:
        with urlopen(BASE + name, timeout=120) as response, path.open("wb") as stream:
            copyfileobj(response, stream)
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected download for {name}")
        path.rename(target)
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    models = json.loads((ROOT / "reports/metrics/freeze.json").read_text())["models"]
    OUT.mkdir(exist_ok=True, parents=True)
    fetch("sample.tif", SAMPLE)
    fetch("E2.pt", models["E2"]["model"])
    config = OUT / "inference.json"
    if config.exists() and json.loads(config.read_text()) != models:
        raise ValueError("Existing inference settings differ from this checkout.")
    if not config.exists():
        config.write_text(json.dumps(models, indent=2))
    print(
        "Verified E2 seed 42 and Freiberg sample. See MODEL_LICENSE.md and DATA_LICENSE.md."
    )
