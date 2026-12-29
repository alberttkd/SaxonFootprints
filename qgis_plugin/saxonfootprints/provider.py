"""QGIS only. No imports from the external ML environment."""

import os
from pathlib import Path
import subprocess
import tempfile
from qgis.core import (
    Qgis,
    QgsApplication,
    QgsProcessingAlgorithm,
    QgsProcessingProvider,
    QgsProcessingException,
    QgsProcessingParameterFile,
    QgsProcessingParameterFileDestination,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterNumber,
    QgsProcessingParameterEnum,
)

LABELS = {
    "extract": "Extract Building Footprints",
    "predict": "Generate Probability Raster",
    "evaluate": "Evaluate Building Footprints",
}


class Algorithm(QgsProcessingAlgorithm):
    def __init__(self, key):
        super().__init__()
        self.key = key

    def name(self):
        return self.key

    def displayName(self):
        return LABELS[self.key]

    def createInstance(self):
        return Algorithm(self.key)

    def shortHelpString(self):
        return (
            "Choose the trusted external environment's python.exe with saxonfootprints installed. "
            "Prediction requires RGB8 GeoTIFF at 0.20 m in EPSG:25833 and a trusted model. "
            "Extraction writes a probability raster, mask and metadata alongside the GeoPackage. "
            "Evaluation reprojects polygons to EPSG:25833 and excludes objects touching the boundary of the support polygon. "
            "IoU matching is one to one. Use the same support for all comparisons."
        )

    def initAlgorithm(self, config=None):
        def number(key, label, value, maximum=1):
            self.addParameter(
                QgsProcessingParameterNumber(
                    key,
                    label,
                    QgsProcessingParameterNumber.Type.Double,
                    value,
                    False,
                    0,
                    maximum,
                )
            )

        self.addParameter(
            QgsProcessingParameterFile("PYTHON", "Trusted external Python executable")
        )
        if self.key == "evaluate":
            for key, desc in [
                ("PRED", "Predicted footprints"),
                ("REF", "Reference footprints"),
                ("SUPPORT", "Evaluation support"),
            ]:
                self.addParameter(
                    QgsProcessingParameterFeatureSource(
                        key, desc, [Qgis.ProcessingSourceType.VectorPolygon]
                    )
                )
            number("IOU", "Minimum polygon IoU", 0.5)
            ext = "JSON (*.json)"
        else:
            self.addParameter(
                QgsProcessingParameterFile("IMAGE", "RGB orthophoto", extension="tif")
            )
            self.addParameter(
                QgsProcessingParameterFile(
                    "MODEL", "Trusted checkpoint", extension="pt"
                )
            )
            self.addParameter(
                QgsProcessingParameterEnum(
                    "DEVICE", "Device", ["cpu", "cuda"], defaultValue=0
                )
            )
            ext = "GeoTIFF (*.tif)"
            if self.key == "extract":
                number("THRESHOLD", "Building threshold", 0.5)
                number("AREA", "Minimum area (m²)", 6, 1e9)
                number("TOLERANCE", "Simplification tolerance (m)", 0, 10)
                ext = "GeoPackage (*.gpkg)"
        self.addParameter(
            QgsProcessingParameterFileDestination("OUTPUT", "Result", ext)
        )

    def processAlgorithm(self, parameters, context, feedback):
        def file(key):
            path = Path(self.parameterAsFile(parameters, key, context))
            if not path.is_absolute() or not path.is_file():
                raise QgsProcessingException("Missing local file: " + key)
            return str(path)

        def number(key):
            return str(self.parameterAsDouble(parameters, key, context))

        exe = file("PYTHON")
        if Path(exe).name.lower() not in ("python.exe", "python", "python3"):
            raise QgsProcessingException("Choose the external Python interpreter.")
        args = [exe, "-I", "-m", "saxonfootprints.cli", self.key]
        out = self.parameterAsFileOutput(parameters, "OUTPUT", context)
        if self.key == "evaluate":
            for key in ["PRED", "REF", "SUPPORT"]:
                path = self.parameterAsCompatibleSourceLayerPath(
                    parameters,
                    key,
                    context,
                    ["gpkg", "shp", "geojson"],
                    "gpkg",
                    feedback,
                )
                if not path:
                    raise QgsProcessingException("Cannot export " + key)
                args.append(path)
            args += ["--iou", number("IOU")]
        else:
            args += [
                file("IMAGE"),
                file("MODEL"),
                "--device",
                ["cpu", "cuda"][self.parameterAsEnum(parameters, "DEVICE", context)],
            ]
            if self.key == "extract":
                for key in ("THRESHOLD", "AREA", "TOLERANCE"):
                    args += ["--" + key.lower(), number(key)]
        if out in args:
            raise QgsProcessingException("Choose a separate output.")
        args.append(out)
        feedback.setProgress(5)
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("PYTHON", "QGIS", "GDAL", "PROJ", "QT_"))
        }
        if os.name == "nt":
            env["PATH"] = (
                str(Path(exe).parent)
                + os.pathsep
                + str(Path(os.environ["SystemRoot"]) / "System32")
            )
        with tempfile.TemporaryDirectory() as work:
            with subprocess.Popen(
                args,
                env=env,
                cwd=work,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ) as proc:
                while True:
                    try:
                        log = proc.communicate(timeout=0.3)[0].decode("utf8", "replace")
                        break
                    except subprocess.TimeoutExpired:
                        if feedback.isCanceled():
                            proc.terminate()
                            proc.wait()
                            raise QgsProcessingException("Cancelled")
                if proc.returncode or not Path(out).is_file():
                    raise QgsProcessingException(
                        "External process failed. " + log[-1600:]
                    )
        feedback.pushInfo(log[-500:])
        feedback.setProgress(100)
        return {"OUTPUT": out}


class Provider(QgsProcessingProvider):
    def id(self):
        return "saxonfootprints"

    def name(self):
        return "SaxonFootprints"

    def loadAlgorithms(self):
        for key in LABELS:
            self.addAlgorithm(Algorithm(key))


class Plugin:
    def initGui(self):
        self.provider = Provider()
        if not QgsApplication.processingRegistry().addProvider(self.provider):
            raise QgsProcessingException("Provider already registered")

    def unload(self):
        QgsApplication.processingRegistry().removeProvider(self.provider)
