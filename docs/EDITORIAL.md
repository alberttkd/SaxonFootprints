# Five buildings, one polygon

The print source is reports/SaxonFootprints.typ. The PDF has 17 pages. The markdown companion retains tabular values for readers using a text editor.

## Rebuild from analysis.zip

Extract the archive into an empty folder. From that folder run

```powershell
python -m pip install typst==0.15.2
python scripts/report.py
```

This checks all 24 model rows in Tables 1–4 and the six coverage bars against the archived logs, configuration and counts. Editing the wording or layout requires neither the training hardware nor the raw imagery. PDF binary identity can depend on system fonts and compiler platform. The included Adobe [Source Serif 4](https://github.com/adobe-fonts/source-serif) and [Source Sans 3](https://github.com/adobe-fonts/source-sans) files carry their own OFL notices.

## Rebuild the spatial illustrations

Use the full repository with the original evaluation outputs described in REPRODUCTION.md. The GitHub source archive already includes the manuscript, fonts and plates. Use the original experiment directory to rebuild the GIS figures. The following commands assume the project Python environment is active, the ten input tiles and predictions are present and Blender 5.1.2 is on PATH.

```powershell
python scripts/atlas_sources.py
python scripts/atlas_mesh.py
python scripts/atlas_diagnostics.py
python scripts/atlas_graphics.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/atlas_blender.py -- row pirna forest
python scripts/report.py
```

The acquisition script checks file hashes against data/manifests/relief.json. A provider update can prevent exact reconstruction. Retain the original archives locally. The frozen illustrations remain usable independently.

## What was observed and what was simulated

Quelle: GeoSN, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0). [Official supply catalogue](https://www.geodaten.sachsen.de/batch-download-4719.html) and [elevation products](https://www.geodaten.sachsen.de/digitale-hoehenmodelle-3994.html). The location inset and rivers use [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) 1:10 million layers for orientation only. Spatial operations use ETRS89 / UTM 33N in metres. LoD2 height metadata specify EPSG:7837. A 20 cm sampling interval does not establish absolute positional accuracy.

The 248 m Pirna view highlights the five reference units intersected by processed E2 polygon 1254. The orange overlay is a projection of their plan geometry. See reports/atlas/row.json for identifiers and intersection scores. The orthophoto supplies ground colour. Exterior roof and wall faces come from the GeoSN building model. Cropping and exterior rings can omit edge faces and courtyard detail. Cycles simulates illumination at 20 samples with seed 42. The cover uses schematic crowns estimated from surface height above terrain. The two 2 km views use smoothed surface relief outside buffered building masks on a 2 m grid. Heights have no vertical exaggeration.

The 2023 LoD2 product draws on older observations in Pirna (2017) and Seiffen (2022). Terrain and surface dates are 30 November and 18 December 2024 in Pirna and 23 April 2022 near Seiffen. Some differences from the 2024 photographs are inevitable. Neither elevation nor simulated vegetation entered training or accuracy assessment.

## Additional analysis

The street example was chosen after scoring. For all six fits, atlas_diagnostics.py retains the original assignment and edge exclusions, then measures each unmatched reference's largest fractional overlap with any single eligible prediction. Zero, positive below half, and at least half are mutually exclusive. In the last group the script checks whether even the best IoU fell below 0.50. Coverage alone cannot establish why the model missed a building. The 12 site-by-run rows in reports/atlas/omissions.csv reuse two sites and cannot support inference across Saxony.

The post-hoc check in [street.csv](../reports/atlas/street.csv) keeps Figure 1b's north-to-south numbering and uses each footprint's highest-IoU candidate in each run. Its coverage column refers to that candidate specifically. The diagnostic in Figure 11 instead maximises coverage. In [clearing.csv](../reports/atlas/clearing.csv), pixel centres inside the two reference polygons select scores from the E2 seed 42 raster before processing. The coverage and IoU columns refer to the processed layer. These two examples illustrate different errors within the original evaluation.

## Editorial references

The opening follows one numbered footprint through the paper. Rules 6–8 of [Mensh and Kording](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1005619) informed the order of the argument. Two primary studies help make the limits of the maps explicit. [Map-Repair](https://arxiv.org/pdf/2007.12470#page=1) distinguishes alignment from changes over time. [Girard et al.](https://doi.org/10.1109/CVPR46437.2021.00583) discuss adjoining buildings on pages 1–2 and the edge loss on page 4. Their [supplement, section 2.1](https://openaccess.thecvf.com/content/CVPR2021/supplemental/Girard_Polygonal_Building_Extraction_CVPR_2021_supplemental.pdf#page=3) motivates the proposed follow-up. Neither paper supplies measurements for Saxony.

The manuscript moves from one measured example to the paired experiment and returns to that example in the discussion. This follows the context, content and conclusion structure discussed in [Ten simple rules for structuring papers](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1005619). Panel lettering, direct labels, contrasting lines and restrained map colour draw on [Nature's figure specifications](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/) and [NASA Earth Observatory's discussion of colour](https://science.nasa.gov/blogs/earth-matters/2013/08/19/subtleties-of-color-part-4-of-6/). These are editorial influences. The scientific references and evidence locations appear on page 16.

## Reading layout

[Practical Typography](https://practicaltypography.com/typography-in-ten-minutes.html) informed the choice to start with body text. The [U.S. Web Design System](https://designsystem.digital.gov/components/typography/) provides guidance on measure and leading adapted here to A4. The interior sets Source Serif 4 at 12 pt with a ragged right margin, 26 mm side margins, neutral headings and separate figure captions. Pages 8 and 9 show the sites, page 10 interprets them and page 11 defines coverage. The colour key stays with the data.
