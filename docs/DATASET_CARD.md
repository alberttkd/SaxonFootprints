# Saxony DOP20 and building outlines

Quelle: GeoSN, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0). Images and vectors were cropped, rasterized, mapped and used for model training. The [download manifest](../data/manifests/download.json) records official URLs and retrieval timestamps. The [QA manifest](../data/manifests/qa.json) links tiles to their extent, flight date, valid pixels, intersecting features, geometry repairs, timing and archive hash.

## Coverage and timing

GeoSN RGB GeoTIFFs have three 8-bit channels in red, green, blue order. All ten DOP tiles were 10,000 by 10,000 pixels at 0.20 m in ETRS89 / UTM zone 33N. Coordinate order is easting then northing in metres. Unique gross and raster-valid coverage are both 40 km². Each full tile contributes 361 nonoverlapping 512-square windows for indexing. Development windows cover 30.283 km² across eight tiles. Selected training covers 6.396 km² per arm. Full external mosaics include their residual strips.

| Blocks | Locality | DOP date | HU feature intersections |
|---|---|---|---:|
| 0–3 | Freiberg | 2024-04-06 | 6,163 |
| 4–7 | Chemnitz | 2025-04-20 | 11,808 |
| 8 | Pirna | 2024-03-19 | 3,433 |
| 9 | Seiffen vicinity | 2024-04-07 | 167 |

The statewide shapefile is dated 2026-10-22 by filename. All source geometries used here were valid. Intersection counts can duplicate edge objects. The study treats the difference between flight dates and that release as a source of uncertainty. Exact individual survey dates, independent positional accuracy and cadastral currency for individual buildings are unavailable. The map shows a rural external site dominated by vegetation and a denser urban river corridor. The sampling frame cannot represent all of Saxony.

## Processing

The acquisition code validates byte ranges, ZIP contents and SHA-256. Preprocessing performs bounding box reads using the shapefile spatial index, retains original OI values, repairs invalid polygons if present and burns the union into a single binary mask at pixel centres. No positive reference area cutoff is imposed. Invalid observations use value 255. No additional atmospheric correction, shadow exclusion or resampling was applied. All 1,000,000,000 pixels were valid according to the source masks. Effective resolution, local relief and object displacement may differ from nominal sampling.

The GeoPackage manifest has 3,610 rows with window geometry, affine coefficients, tile, row and column, dates, source IDs, building fraction, valid fraction, rank and group membership. The 722 external index windows do not truncate the full geographic evaluation. See [the split](../data/manifests/split.json). The archive URLs are live and may later supply different vintages. Retain the verified files privately to reproduce the experiment. No statewide archive is distributed.
