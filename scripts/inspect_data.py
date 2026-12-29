from pathlib import Path
import zipfile
import shutil
import pyogrio
import rasterio

for p in sorted(Path("data/raw").glob("*.zip"), key=lambda p: p.stat().st_mtime):
    with zipfile.ZipFile(p) as z:
        for name in z.namelist():
            if Path(name).name != name:
                raise ValueError(name)
            f = p.parent / name
            if not f.exists() or f.stat().st_size != z.getinfo(name).file_size:
                with z.open(name) as a, f.open("wb") as b:
                    shutil.copyfileobj(a, b)
            if f.suffix == ".tif":
                with rasterio.open(f) as ds:
                    print(
                        f,
                        ds.crs,
                        ds.transform,
                        ds.shape,
                        ds.colorinterp,
                        ds.nodata,
                        flush=True,
                    )
            elif f.suffix in [".txt", ".xml", ".prj"]:
                print(f, f.read_bytes()[:1200], flush=True)
for p in Path("data/raw").glob("*.shp"):
    info = pyogrio.read_info(p)
    print(info["crs"], info["fields"], info["features"], flush=True)
