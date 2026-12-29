import json
import hashlib
import subprocess
import zipfile
import time
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse
import re
from urllib.request import Request, urlopen


def fetch(url, tmp):
    offset = tmp.stat().st_size if tmp.exists() else 0
    total = None
    while total is None or offset < total:
        for attempt in range(3):
            try:
                req = Request(
                    url, headers={"Range": f"bytes={offset}-{offset + 16777215}"}
                )
                with urlopen(req, timeout=60) as response:
                    a, b, n = map(
                        int,
                        re.fullmatch(
                            r"bytes (\d+)-(\d+)/(\d+)",
                            response.headers["Content-Range"],
                        ).groups(),
                    )
                    if (
                        a != offset
                        or n > 1200000000
                        or total not in (None, n)
                        or b - a >= 16777216
                    ):
                        raise ValueError("Invalid byte range")
                    data = response.read(16777217)
                    if len(data) != b - a + 1:
                        raise IOError("Short range")
                with tmp.open("ab") as f:
                    f.write(data)
                total, offset = n, b + 1
                print(offset, total, flush=True)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(4 ** (attempt + 1))


def digest(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def atomic(p, d):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2), encoding="utf8")
    os.replace(tmp, p)


def download():
    root = Path("data/raw")
    root.mkdir(exist_ok=True, parents=True)
    index = json.loads(Path("docs/candidates.json").read_text())
    manifest = Path("data/manifests/download.json")
    manifest.parent.mkdir(exist_ok=True)
    records = json.loads(manifest.read_text()) if manifest.exists() else {}
    for site in [dict(url=index["footprints"], site="Saxony"), *index["candidates"]]:
        url = site["url"]
        if not url.startswith(
            "https://geocloud.landesvermessung.sachsen.de/public.php/dav/files/"
        ):
            raise ValueError(url)
        dest = root / Path(urlparse(url).path).name
        key = dest.stem
        if key in records and dest.exists() and digest(dest) == records[key]["sha256"]:
            continue
        tmp = dest.with_suffix(".part")
        print(key, flush=True)
        for attempt in range(3):
            try:
                fetch(url, tmp)
                with zipfile.ZipFile(tmp) as z:
                    if (
                        sum(i.file_size for i in z.infolist()) > 6000000000
                        or z.testzip()
                    ):
                        raise ValueError("Invalid archive")
                    names = z.namelist()
                    suffix = ".shp" if key == "hu_sn_shape" else ".tif"
                    if not any(n.lower().endswith(suffix) for n in names):
                        raise ValueError(names[:8])
                break
            except (subprocess.CalledProcessError, zipfile.BadZipFile):
                tmp.unlink(missing_ok=True)
                if attempt == 2:
                    raise
                time.sleep(4 ** (attempt + 1))
        checksum = digest(tmp)
        if key in records:
            if checksum != records[key]["sha256"]:
                raise ValueError(
                    f"{key} has changed at GeoSN. Preserve the frozen manifest and obtain the recorded vintage."
                )
            os.replace(tmp, dest)
            receipts = Path("runs/receipts")
            receipts.mkdir(exist_ok=True, parents=True)
            atomic(
                receipts / (key + ".json"),
                dict(retrieved=datetime.now(timezone.utc).isoformat(), sha256=checksum),
            )
            continue
        os.replace(tmp, dest)
        records[key] = dict(
            **site,
            provider="GeoSN",
            license="dl-de/by-2-0",
            path=dest.as_posix(),
            retrieved=datetime.now(timezone.utc).isoformat(),
            sha256=digest(dest),
            bytes=dest.stat().st_size,
            members=names,
        )
        atomic(manifest, records)
        print(names[:6], flush=True)


if __name__ == "__main__":
    download()
