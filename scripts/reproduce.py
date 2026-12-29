"""Execute the offline demo using the current project interpreter and a private kernelspec."""

import json
import os
import sys
import tempfile
from pathlib import Path
import nbformat
from nbclient import NotebookClient

root = Path.cwd()
p = root / "notebooks/01_reproduce_demo.ipynb"
nb = nbformat.read(p, as_version=4)
(root / "runs/notebook").mkdir(exist_ok=True, parents=True)
with tempfile.TemporaryDirectory(dir=root / "runs") as tmp:
    k = Path(tmp) / "kernels/saxon"
    k.mkdir(parents=True)
    (k / "kernel.json").write_text(
        json.dumps(
            dict(
                argv=[
                    sys.executable,
                    "-m",
                    "ipykernel_launcher",
                    "-f",
                    "{connection_file}",
                ],
                display_name="SaxonFootprints",
                language="python",
            )
        )
    )
    os.environ["JUPYTER_PATH"] = tmp
    os.environ["JUPYTER_CONFIG_DIR"] = tmp
    os.environ["IPYTHONDIR"] = tmp
    os.environ["MPLCONFIGDIR"] = tmp
    NotebookClient(
        nb,
        timeout=240,
        kernel_name="saxon",
        resources={"metadata": {"path": str(root)}},
    ).execute()
    nbformat.write(nb, root / "runs/notebook/executed.ipynb")
print("Executed all cells")
