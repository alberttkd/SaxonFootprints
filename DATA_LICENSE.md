# Provenance and reuse

Quelle: GeoSN, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0). [Official use terms](https://www.geodaten.sachsen.de/rechtsgrundlagen-und-nutzungsbedingungen-4509.html). Original sources are [DOP20 RGB](https://www.geodaten.sachsen.de/downloadbereich-dop-4826.html) and [Hausumringe](https://www.geodaten.sachsen.de/downloadbereich-hausumringe-4174.html). See data/manifests/download.json for archive URLs, retrieval dates and exact fingerprints.

Changes include cropping, display resampling, overlay, rasterization, spatial partitioning, statistical analysis, machine learning and polygonization. All derived images, predictions, samples, tables and maps should retain this attribution and a notice of adaptation. GeoSN has not endorsed this project. The original training archives are excluded from distribution.

The manuscript and repository cover also use GeoSN DGM1 and DOM1 surfaces and LoD2 geometry. We draped the photographs over the terrain and simulated lighting and vegetation. The location inset and rivers use [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) data. See [the rendering methods](docs/EDITORIAL.md) and [input manifest](data/manifests/relief.json). Source Sans 3 and Source Serif 4 retain their [SIL Open Font Licences](reports/atlas/fonts).

The MIT license covers original standalone code. The separate QGIS plugin is GPL-3.0-or-later under qgis_plugin/saxonfootprints/LICENSE because it imports PyQGIS directly. Python dependencies remain under their own licenses. Model redistribution is separate from software licensing. See MODEL_LICENSE.md.
