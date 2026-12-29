"""Building extraction from Saxony orthophotos."""

import os

# Use bundled wheel databases inside this external Python process.
for _key in ("PROJ_LIB", "PROJ_DATA", "GDAL_DATA"):
    os.environ.pop(_key, None)
