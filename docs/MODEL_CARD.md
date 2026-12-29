# SaxonFootprints 0.1.0

## Use

Binary semantic segmentation of visible building areas against Saxon cadastral footprints. Intended for teaching, spatial validation and preliminary visual mapping on correctly georeferenced 20 cm RGB8 orthophotos. Unsuitable for boundary certification, ownership decisions, automatic cadastral amendment or statewide generalization. Scores are uncalibrated. The model has no instance head.

## Training

The U-Net decoder uses four bilinear upsampling and skip stages with a randomly initialized ResNet-18 encoder. No pretrained file is used. RGB normalization is x / 127.5 - 1. Binary logits feed equally weighted masked BCE and soft Dice. Each arm uses 610 patches of 512 pixels square in Freiberg and Chemnitz, batch 2 and CUDA AMP. Seeds 42, 43 and 44 share one split. AdamW starts at 0.0003 with cosine decay. Selection uses foreground validation IoU at 0.5, maximum 40 epochs, patience seven. Only training data receive rotations, reflections and mild brightness/contrast changes. See ../reports/training for curves and hashes. Training time including pilot was 4,116.015 seconds.

| Run | Best epoch | Validation IoU | Internal IoU | External IoU | Object F1 after processing |
|---|---:|---:|---:|---:|---:|
| E1 42 | 21 | 0.6321 | 0.6042 | 0.4741 | 0.1813 |
| E2 42 | 22 | 0.6488 | 0.6523 | 0.5717 | 0.2586 |
| E1 43 | 21 | 0.6187 | 0.5841 | 0.5388 | 0.1956 |
| E2 43 | 28 | 0.6699 | 0.6390 | 0.5379 | 0.2276 |
| E1 44 | 35 | 0.6404 | 0.6424 | 0.5692 | 0.2282 |
| E2 44 | 12 | 0.6064 | 0.5654 | 0.4103 | 0.1657 |

## Inference and caveats

E2 seed 42 was designated for the demo before test evaluation. Use inference.json for each model's settings. Probabilities use 512 windows and 384 stride with a final edge-aligned window, nonzero Hann taper, zero padding in normalized space for short dimensions, and nodata -1. Processed vectors remove components below 6 m² and simplify with the validation-selected tolerance. No reference is used in inference. Adjacent buildings may merge. Small structures, tree cover, road surfaces, shadows and temporal offsets can contribute to errors. Reported geometry statistics condition on successful matches.

The configuration and model hashes are in reports/metrics/freeze.json. Load only trusted state dictionaries with weights_only=True. The expected model keys are config, model and epoch. Retain GeoSN attribution. See ../MODEL_LICENSE.md for distribution limits.
