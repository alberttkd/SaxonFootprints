import os
import json
import sys
import zipfile
from pathlib import Path
from qgis.core import (
    QgsApplication,
    Qgis,
    QgsProcessingContext,
    QgsProcessingFeedback,
    QgsVectorLayer,
    QgsRasterLayer,
    QgsFeature,
    QgsGeometry,
    QgsProcessingFeatureSourceDefinition,
)

root = Path.cwd()
tmp = root / "runs" / "QGIS Prüfung"
tmp.mkdir(exist_ok=True, parents=True)
with zipfile.ZipFile("release/v0.1.0/saxonfootprints-0.1.0.zip") as z:
    z.extractall(tmp)
sys.path.insert(0, str(tmp))
from saxonfootprints import classFactory  # noqa: E402

app = QgsApplication([], False)
app.setPrefixPath(os.environ["QGIS_PREFIX_PATH"], True)
app.initQgis()
print(Qgis.QGIS_VERSION, sys.version, flush=True)
plugin = classFactory(None)
plugin.initGui()
context = QgsProcessingContext()
feedback = QgsProcessingFeedback()
base = dict(PYTHON=str(root / ".venv/Scripts/python.exe"))


def call(key, output, **params):
    algo = app.processingRegistry().algorithmById("saxonfootprints:" + key)
    print(algo.displayName(), algo.parameterDefinitions(), flush=True)
    assert algo.shortHelpString()
    result, ok = algo.run(dict(**base, **params, OUTPUT=str(output)), context, feedback)
    print(ok, result, feedback.textLog(), flush=True)
    assert ok


ortho = dict(
    IMAGE=str(root / "runs/pilot/sample.tif"),
    MODEL=str(
        root / "runs" / (sys.argv[1] if len(sys.argv) > 1 else "pilot") / "best.pt"
    ),
    DEVICE=0,
)
call("predict", tmp / "ortho.tif", **ortho)
r = QgsRasterLayer(str(tmp / "ortho.tif"), "map")
assert r.isValid() and r.crs().authid() == "EPSG:25833"
call("extract", tmp / "houses.gpkg", **ortho, THRESHOLD=0.4, AREA=6, TOLERANCE=0.4)
v = QgsVectorLayer(str(tmp / "houses.gpkg"), "houses", "ogr")
assert v.isValid() and v.featureCount() > 0
support = QgsVectorLayer("Polygon?crs=EPSG:25833", "support", "memory")
feature = QgsFeature()
feature.setGeometry(QgsGeometry.fromRect(r.extent()))
assert support.dataProvider().addFeature(feature)
support.updateExtents()
call(
    "evaluate",
    tmp / "metrics.json",
    PRED=v,
    REF=QgsVectorLayer(
        str(root / "data/processed/dop20rgb_33382_5644_2_sn_tiff/reference.gpkg"),
        "hu",
        "ogr",
    ),
    SUPPORT=support,
    IOU=0.5,
)
context.temporaryLayerStore().addMapLayer(v)
v.selectByIds([next(v.getFeatures()).id()])
call(
    "evaluate",
    tmp / "selected.json",
    PRED=QgsProcessingFeatureSourceDefinition(v.id(), True),
    REF=v,
    SUPPORT=support,
    IOU=0.5,
)
metric = json.loads((tmp / "selected.json").read_text())
assert metric["tp"] + metric["fp"] + metric["excluded_pred"] == 1
plugin.unload()
assert not app.processingRegistry().providerById("saxonfootprints")
print("PASS", flush=True)
