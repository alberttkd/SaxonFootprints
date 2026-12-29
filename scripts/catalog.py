"""Generate candidate URLs from GeoSN's published batch mapping without executing remote JS."""

from pathlib import Path
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone

BASE = "https://www.geodaten.sachsen.de/"
sources = {
    "batch": "batch-download-4719.html",
    "hu": "downloadbereich-hausumringe-4174.html",
    "dop": "downloadbereich-dop-4826.html",
    "terms": "rechtsgrundlagen-und-nutzungsbedingungen-4509.html",
}
sites = {
    "Stadt Freiberg": (384, 5644, 4),
    "Stadt Chemnitz": (354, 5632, 4),
    "Stadt Pirna": (426, 5648, 1),
    "Kurort Seiffen/Erzgeb.": (390, 5612, 1),
}


def expand(values, step=1):
    return {
        start + i * step
        for start, n in zip(values[::2], values[1::2], strict=True)
        for i in range(n)
    }


def fetch(url, path, probe=False):
    args = [
        "curl.exe",
        "-fsS",
        "--max-time",
        "30",
        "--proto",
        "=https",
        "-o",
        str(path),
        "-w",
        "%{http_code}",
    ]
    if probe:
        args += ["--range", "0-3", "--max-filesize", "4"]
    response = subprocess.check_output([*args, url], text=True)
    data = path.read_bytes()
    if probe and (response != "206" or data != bytes.fromhex("504b0304")):
        raise ValueError(url)
    return data


def main():
    root = Path("runs/catalog")
    root.mkdir(exist_ok=True, parents=True)
    pages = {}
    record = {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "sources": {},
        "candidates": [],
    }
    for key, suffix in sources.items():
        data = fetch(BASE + suffix, root / (key + ".html"))
        record["sources"][key] = {
            "url": BASE + suffix,
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        pages[key] = data.decode()

    def config(key):
        return json.JSONDecoder().raw_decode(
            pages["batch"].split("batchConfig." + key + "=")[1]
        )[0]

    mapping = config("mapping")
    product = config("products")["DOP_RGB"]
    if product["packagesize"] != 2000:
        raise ValueError("Unexpected grid")
    prefix = re.search(
        r"https://geocloud\.landesvermessung\.sachsen\.de/public.php/dav/files/",
        pages["batch"],
    )[0]
    hu = re.search(re.escape(prefix) + r"[A-Za-z0-9]+/hu_sn_shape.zip", pages["hu"])[0]
    fetch(hu, root / "hu.magic", True)
    record["footprints"] = hu
    for name, (cx, cy, n) in sites.items():
        (m,) = [v for v in mapping.values() if v["d_nm"] == name]
        cells = {
            (k // 10000 // 2 * 2, k % 10000 // 2 * 2) for k in expand(m["grid_id"])
        }
        cells -= {divmod(k, 10000) for k in expand(product["computed_not_existing"], 2)}
        order = sorted(
            cells, key=lambda p: ((p[0] + 1 - cx) ** 2 + (p[1] + 1 - cy) ** 2, p)
        )
        for x, y in order[:n]:
            file = (
                product["filename"]
                .replace("$Rechtswert$", str(x))
                .replace("$Hochwert$", str(y))
            )
            url = prefix + product["share_id"] + "/" + file
            fetch(url, root / (file + ".magic"), True)
            record["candidates"].append(
                dict(
                    site=name, url=url, bbox_m=[1000 * z for z in (x, y, x + 2, y + 2)]
                )
            )
            print(name, file, flush=True)
    (root / "candidates.json").write_text(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
