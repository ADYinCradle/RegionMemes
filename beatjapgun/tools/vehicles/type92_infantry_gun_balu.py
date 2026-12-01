"""Eighth Route Army captured finish on the shared Type 92 geometry."""

from pathlib import Path
from runpy import run_path

BASE = run_path(str(Path(__file__).with_name("type92_infantry_gun.py")))
SPEC = {
    **BASE["SPEC"],
    "zh_cn": "九二式步兵炮（八路军缴获）",
    "en_us": "Type 92 Battalion Gun (Captured)",
    "preview_subtitle": "EIGHTH ROUTE ARMY / CAPTURED FINISH",
    "seed": 920071,
}
build = BASE["build"]


def paint(sample, rng):
    return BASE["paint"](sample, rng, captured=True)
