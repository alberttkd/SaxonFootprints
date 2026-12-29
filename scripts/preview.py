"""Typeset the repository cover and the street plate from the manuscript assets."""

from pathlib import Path
import typst

for name in ("cover", "street"):
    src = Path("docs/media") / (name + ".typ")
    typst.compile(
        str(src),
        output=str(src.with_suffix(".png")),
        format="png",
        root=".",
        font_paths=["reports/atlas/fonts"],
        ppi=144,
    )
