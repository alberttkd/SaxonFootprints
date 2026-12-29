# Test map

All tests are synthetic CPU tests. None needs a GPU, credentials or downloads. The real-data run is separate (`scripts/reproduce.py`, `reports/`).

Run: `.venv/Scripts/python.exe -m pytest -q`

| Behaviour | Test | What it checks |
|---|---|---|
| Alignment / rasterization | `test_end_to_end.py::test_rasterization_and_crs`; `test_geo.py::test_stitch` | A 1 m² footprint on a 0.2 m grid rasterizes to 25 pixels in the expected corner. The stitched probability keeps the source transform. Real-tile mask alignment is checked by the preprocessing QA, not a unit test. |
| CRS conversion | `test_rasterization_and_crs`; `test_end_to_end.py::test_cli_synthetic` | EPSG:25833 to 4326 and back still matches by objects. `grid()` rejects an EPSG:4326 raster. |
| Invalid / nodata handling | `test_stitch`; `test_masked_loss`; `test_coverage.py::test_invalid_support_or_threshold_rejected`; `test_cli_evaluate_rejects_bad_layers` | Nodata pixels stay -1 in the probability. Masked pixels get no gradient and an empty valid mask raises. Invalid or empty support, a zero threshold, self-intersecting layers and layers without CRS raise `ValueError`. |
| Split disjointness and distance | `test_geo.py::test_separation` | Overlap, shared IDs and a gap under 200 m each raise. A 200 m gap with no shared ID passes. Only `audit()` is unit tested. The full `split()` needs the real data and was checked by its manifest audit. |
| Shared building IDs | `test_separation` | Patches at 201 m with a common building ID raise. |
| Train-only augmentation | `test_coverage.py::test_batch_without_augmentation_is_untouched`, `test_augmentation_moves_image_and_mask_together`, `test_training_resumes_from_last_checkpoint` | Batch tests check normalization and paired transforms. The CPU resume fixture also checks the actual calls to batch, requiring augmentation for training IDs and disabling it for validation IDs. |
| Metric empty cases | `test_metrics.py::test_mask`; `test_coverage.py::test_empty_pixel_counts_are_undefined`; `test_empty_object_sets` | Empty or all-invalid counts give `None` ratios. Empty reference, empty prediction and both empty give `None` or 0 as defined, never a division error. |
| Polygon matching | `test_metrics.py::test_merge` | A merge counts as one TP, one FN and one merge. Area MAE is 1. |
| Minimum-area filter | `test_geo.py::test_stitch`; `test_coverage.py::test_vectorize_schema_and_minimum_area` | An area above every object leaves none. A 10 m² limit drops the 4 m² object and keeps the 36 m² one. |
| Output schema | `test_vectorize_schema_and_minimum_area`; `test_cli_synthetic` | Column list and order, EPSG:25833, layer `footprints`, area and perimeter equal the geometry, provenance fields, building IDs and the mask GeoTIFF are written. |
| Inference stitching | `test_stitch` | Windows across a seam give a uniform 0.5 and nodata stays -1. |
| CLI errors | `test_cli_synthetic`; `test_cli_evaluate_rejects_bad_layers`; `test_cli_rejects_unknown_option_and_missing_file`; `test_vectorize_rejects_bad_parameters` | Missing arguments, an unknown run, no subcommand, an unknown config option, bad layers and bad threshold, area or tolerance are rejected. |
| Checkpoint resume | `test_coverage.py::test_training_resumes_from_last_checkpoint`; `test_cli_synthetic` | Runs the unchanged `train()` on CPU with cuda patched out. It stops after epoch 1 and resumes. Epoch 1 is kept, not retrained. The scheduler state continues (1 to 2). `complete.json` is written. A different epoch count raises `Incompatible checkpoint`. |
| Plugin packaging | `test_coverage.py::test_plugin_zip_layout`; `test_plugin_packaging_rejects_missing_provider` | `scripts/package_plugin.py` runs in a temporary directory so the release ZIP is untouched. Every entry sits under `saxonfootprints/`, no bytecode, required files and metadata keys are present. Removing `provider.py` makes it fail. |
| End-to-end synthetic smoke | `test_cli_synthetic` | Synthetic. extract, then evaluate through the CLI. |
