"""Retrieve context layers only. The six trained models never consume elevation."""

from pathlib import Path
import json
import zipfile
import shutil
import datetime
from saxonfootprints.acquisition import fetch, digest, atomic
from urllib.request import urlopen

root = Path("data/raw/relief")
root.mkdir(parents=True, exist_ok=True)
manifest = Path("data/manifests/relief.json")
d = json.loads(manifest.read_text()) if manifest.exists() else {}
catalog = (
    urlopen("https://www.geodaten.sachsen.de/batch-download-4719.html", timeout=30)
    .read()
    .decode()
)
products = json.JSONDecoder().raw_decode(catalog.split("batchConfig.products=")[1])[0]
for tile in ["424_5646", "388_5610"]:
    for k in ["DGM1_TIFF_2km", "LoD2_CityGML", "DOM1_TIFF_2km"]:
        p = products[k]
        x, y = tile.split("_")
        name = p["filename"].replace("$Rechtswert$", x).replace("$Hochwert$", y)
        url = (
            "https://geocloud.landesvermessung.sachsen.de/public.php/dav/files/"
            + p["share_id"]
            + "/"
            + name
        )
        f = root / name
        if not f.exists():
            tmp = f.with_suffix(".part")
            fetch(url, tmp)
            tmp.replace(f)
        hashed = digest(f)
        if name in d and d[name]["sha256"] != hashed:
            raise ValueError(name)
        with zipfile.ZipFile(f) as z:
            print(name, z.namelist()[:6], flush=True)
            if z.testzip() or sum(i.file_size for i in z.infolist()) > 1000000000:
                raise ValueError(name)
            for i in z.infolist():
                if i.is_dir():
                    continue
                with z.open(i) as a, (root / Path(i.filename).name).open("wb") as b:
                    shutil.copyfileobj(a, b)
        d.setdefault(
            name,
            dict(
                url=url,
                sha256=hashed,
                retrieved=datetime.datetime.now(datetime.UTC).isoformat(),
                product=k,
                provider="GeoSN",
                license="dl-de/by-2-0",
            ),
        )
        atomic(manifest, d)
for category, name in [
    ("cultural", "admin_1_states_provinces"),
    ("physical", "rivers_lake_centerlines"),
]:
    f = root / ("ne_10m_" + name + ".zip")
    url = f"https://naturalearth.s3.amazonaws.com/10m_{category}/{f.name}"
    if not f.exists():
        tmp = f.with_suffix(".part")
        fetch(url, tmp)
        tmp.replace(f)
    sha = digest(f)
    if f.name in d and d[f.name]["sha256"] != sha:
        raise ValueError(f.name)
    d.setdefault(
        f.name,
        dict(
            url=url,
            sha256=sha,
            retrieved=datetime.datetime.fromtimestamp(
                f.stat().st_mtime, datetime.UTC
            ).isoformat(),
            product=name,
            provider="Natural Earth",
            license="public domain",
        ),
    )
    atomic(manifest, d)
