from pathlib import Path
import zipfile

base = Path("qgis_plugin/saxonfootprints")
target = Path("release/v0.1.0/saxonfootprints-0.1.0.zip")
target.parent.mkdir(exist_ok=True, parents=True)
with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
    for f in sorted(base.iterdir()):
        if f.is_file() and f.suffix in [".py", ".txt", ""]:
            z.write(f, f.relative_to(base.parent))
with zipfile.ZipFile(target) as z:
    assert not z.testzip()
    assert {
        "saxonfootprints/" + f for f in ["__init__.py", "metadata.txt", "provider.py"]
    } <= set(z.namelist())
print(target)
