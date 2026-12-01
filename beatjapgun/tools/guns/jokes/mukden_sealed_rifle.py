"""A polished Liao Type 13 with its muzzle seal and swing tag attached."""

from pathlib import Path
from runpy import run_path


SPEC = {"registered": False, "gui_scale": .48}
MATERIALS = {"walnut": "lacquered_walnut", "blued": "polished_blue", "steel": "polished_steel"}
LIAO13 = run_path(str(Path(__file__).resolve().parents[1] / "liao13_rifle.py"))


def build(g):
    body, _, _ = LIAO13["build"](g)
    muzzle = LIAO13["MUZZLE"]
    tag_pivot = [8.9, 5.94, 18.78]
    tag_angle = -12
    tag_rotation = {"origin": tag_pivot, "axis": "x", "angle": tag_angle}
    tag = g.box([8.85, 3.06, 17.32], [8.95, 5.33, 20.01], "paper", tag_rotation)
    g.paint_faces(tag, "mukden_tag", "east", "west")
    body += [
        # A return fold runs over the face of the muzzle and down the fore-end.
        g.strip(muzzle - .035, muzzle + 1.36, 9.63, 10.45, .90, "seal_red"),
        g.strip(muzzle - .06, muzzle + .02, 9.63, 10.45, .79, "seal_red"),
        g.tilted_strip(muzzle + .11, muzzle + 1.78, 9.61, 9.72, .68, "seal_red",
                       [8, 9.65, muzzle + .36], -17),
        g.strip(muzzle + 1.21, muzzle + 1.35, 10.44, 10.46, .73, "paper"),
        # The string passes through the stock swivel and the eye of the tag.
        g.box([8.19, 5.95, 18.68], [8.96, 6.33, 18.86], "cord"),
        g.tilted_strip(18.69, 18.85, 5.02, 6.12, .15, "cord", tag_pivot, tag_angle, 8.9),
        tag,
    ]
    return body, [], []
