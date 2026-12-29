# Reproduction guide

Run PowerShell from the project root. Use trusted Python 3.12 and uv. All experiment commands write relative to the project root. Never run two trainers. The Windows host needs space for downloaded wheels, GIS archives, uncompressed images, probability products and checkpoints. The original run used about 11 GB for data (5.9 GB), runs (4.9 GB) and the release bundle (0.35 GB), excluding virtual environments, wheel caches and temporary files, so allow clearly more free space. CUDA training was run on a 6 GB RTX 3050 Laptop GPU with torch 2.8.0+cu128. The driver version was not recorded in the repository.

## CPU demo

```powershell
$env:UV_CACHE_DIR = "$PWD/.cache"
uv venv --python 3.12 .cpu
uv pip install --python .cpu/Scripts/python.exe torch==2.8.0+cpu torchvision==0.23.0+cpu --index https://download.pytorch.org/whl/cpu
uv pip install --python .cpu/Scripts/python.exe -e ".[demo,test,report]"
.cpu/Scripts/saxon doctor
.cpu/Scripts/python -m pytest -q
.cpu/Scripts/python scripts/fetch_demo.py
.cpu/Scripts/saxon reproduce
```

The notebook expects a local bundle under release/v0.1.0 containing at least sample.tif, E2.pt and inference.json. It checks the weights and runs on CPU. The helper retrieves the two files from the tagged release and reads the model settings from the checkout. The 512-square sample is the crop from the pilot script. The GPU environment supports the CPU notebook too.

## CUDA install and full experiment

Use a fresh clone reserved for retraining. The published validation choices are tied to the six original checkpoint hashes. Before starting any new fit in this fresh clone, archive the original metrics directory as shown below. This lets the experiment freeze the new models on validation before test inference. Keep the original checkout untouched for verification.

The tested Windows dependency snapshot is requirements-win.txt. The CPU wheel index and CUDA wheel index are distinct. These commands recreate an isolated editable project.

```powershell
$env:UV_CACHE_DIR = "$PWD/.cache"
if (Test-Path runs) { throw "Use a fresh clone for retraining" }
Rename-Item -LiteralPath reports/metrics -NewName published-metrics
New-Item -ItemType Directory -Path reports/metrics
uv venv --python 3.12 .venv
uv pip install torch==2.8.0+cu128 torchvision==0.23.0+cu128 --index https://download.pytorch.org/whl/cu128
uv pip install -r requirements-win.txt --index https://download.pytorch.org/whl/cu128
uv pip install --no-deps -e .
.venv/Scripts/saxon doctor
.venv/Scripts/python scripts/smoke.py
.venv/Scripts/python -m pytest -q
.venv/Scripts/saxon download
.venv/Scripts/saxon prepare
.venv/Scripts/saxon qa
.venv/Scripts/saxon split
```

Examine reports/coverage.png and data/manifests/qa.json before proceeding. Check timestamps, grid, reference coverage and the spatial exclusions in data/manifests/split.json. The original host used the catalog script to identify candidate archives. The frozen manifest keeps the exact hashes. Do not silently substitute later vintages or regenerate a different split as an identical experiment. When starting from an existing checkout keep data/manifests files byte-identical across operating systems. Full commands below are for a fresh run, not for overwriting existing results.

```powershell
.venv/Scripts/saxon train pilot --epochs 6
.venv/Scripts/python scripts/pilot_demo.py
foreach ($run in 'E1','E2','E1_43','E2_43','E1_44','E2_44') {
    .venv/Scripts/saxon train $run --epochs 40
    if ($LASTEXITCODE -ne 0) { throw "Verify $run before continuing" }
}
.venv/Scripts/python -m saxonfootprints.experiment
.venv/Scripts/python scripts/audit_results.py
.venv/Scripts/python scripts/figures.py
```

The job runner charges elapsed wall time to runs/ledger.json including startup and interrupted work. Create runs/STOP to request cancellation. Inspect the ledger, checkpoint hashes and process identity before clearing that flag and repeating an interrupted command. A completed training run cannot be silently overwritten. No account is needed for local reproduction with the data.

The experiment module validates the checkpoint hashes and split, independently selects validation parameters for each model, writes reports/metrics/freeze.json and then evaluates the tests. Re-running this command with the same files regenerates test outputs. Never reuse the directory for different models. Figures use true geographic extents. Review local observations in reports/observations.md before reusing them in a new report.

## Rebuild the published report

In the original checkout, use `.cpu/Scripts/saxon report`. The report compiler verifies the printed tables against the archived outputs. For the [map and Blender workflow](EDITORIAL.md) see the illustration notes. The [QGIS harness](QGIS.md) requires the full data, checkpoint and installed QGIS runtime. Rebuild the plugin with `.cpu/Scripts/saxon package-plugin`.

Run a new experiment in a separate checkout. Its metrics and training times can differ from those in the manuscript. The report compiler intentionally rejects mismatches. The release packaging script is for maintainers with all original runs, the sample, and the final manuscripts in place.

## Inference only

Use a separate output directory. The threshold and tolerance below are the frozen E2 seed 42 configuration. Do not apply these to another checkpoint without checking its settings.

```powershell
$bundle = 'release/v0.1.0'
.cpu/Scripts/saxon predict "$bundle/sample.tif" "$bundle/E2.pt" "$bundle/local.tif" --device cpu
.cpu/Scripts/saxon vectorize "$bundle/local.tif" "$bundle/local.gpkg" --threshold 0.4 --area 6 --tolerance 0.4
```

The probability GeoTIFF has nodata -1. Its companion JSON records image and checkpoint provenance. Keep it alongside the raster when vectorizing. Binary masks use 0, 1 and 255 for invalid. The GeoPackage includes building_id, area_m2, perimeter_m, mean_prob, source_tile, model_version and inference_date. Evaluation needs three polygon layers in the order prediction, reference, support, followed by a JSON output path. Multi-layer files should be exported as separate single-layer inputs. The CLI accepts --config before the subcommand. Command-line options take precedence over YAML.
