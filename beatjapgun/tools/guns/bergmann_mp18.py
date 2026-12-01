"""Bergmann with a straight side magazine, based on the MP28/II silhouette."""

from pathlib import Path
from runpy import run_path


SPEC = {"registered": False, "gui_scale": .64, "blank_mark": 5}

# The MP28/II's 32-inch overall length at the Type 38 / Zhongzheng scale.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -3.8
BUTT = round(MUZZLE + 32 * 25.4 * UNITS_PER_MM, 3)
JACKET_FRONT = -3.48
JACKET_REAR = 2.10
AXIS_Y = 10.02


def jacket(g):
    """Use eight flat facets and stepped round cutouts around the model jacket."""
    parts = []
    facets = (
        (1, False, 0), (-1, False, 0), (1, True, 0), (-1, True, 0),
        (1, False, 45), (-1, False, 45), (1, False, -45), (-1, False, -45),
    )
    for sign, sideways, angle in facets:
        rotation = {"origin": [8, AXIS_Y, 0], "axis": "z", "angle": angle} if angle else None

        def panel(u0, u1, z0, z1, inner=.71, outer=.86, tile="steel"):
            radial_low, radial_high = sorted((sign * inner, sign * outer))
            if sideways:
                start = [8 + radial_low, AXIS_Y + u0, z0]
                end = [8 + radial_high, AXIS_Y + u1, z1]
            else:
                start = [8 + u0, AXIS_Y + radial_low, z0]
                end = [8 + u1, AXIS_Y + radial_high, z1]
            parts.append(g.box([round(n, 4) for n in start],
                               [round(n, 4) for n in end], tile, rotation))

        web = JACKET_FRONT
        centers = (-2.63, -1.53, -.43, .67, 1.77) if angle else (-2.91, -1.79, -.67, .45, 1.57)
        for z in centers:
            panel(-.357, .357, web, z - .26)
            for front, back, radius in ((-.26, -.15, .15), (-.15, .15, .25), (.15, .26, .15)):
                panel(-.357, -radius, z + front, z + back)
                panel(radius, .357, z + front, z + back)
            web = z + .26
        panel(-.357, .357, web, JACKET_REAR)
        panel(-.385, .385, JACKET_FRONT - .15, JACKET_FRONT + .13, .57, .93, "blued")
        panel(-.385, .385, JACKET_REAR - .08, JACKET_REAR + .24, .62, .93, "blued")
    return parts


def build(g):
    wood = "walnut"
    body = [
        # Full wooden stock, with a short fore-end under the tubular receiver.
        *g.stock(10.80, BUTT - .11, 5.38, 8.99, wood),
        *g.rounded_strip(2.47, 11.92, 7.80, 9.54, 2.06, wood),
        g.tilted_strip(10.72, 13.01, 7.47, 8.89, 1.72, wood, [8, 8.48, 10.72], 22.5),
        g.strip(2.28, 2.55, 8.10, 9.43, 1.72, wood),
        g.strip(16.42, 17.14, 5.81, 6.03, .69, "blued"),
        # Perforated jacket over a shadowed core, with a small muzzle collar.
        *jacket(g),
        *g.rounded_strip(JACKET_FRONT - .10, 2.18, 9.76, 10.28, .51, "black"),
        *g.rounded_strip(MUZZLE, JACKET_FRONT - .07, 9.66, 10.38, .65, "blued"),
        g.strip(MUZZLE, MUZZLE + .015, 9.91, 10.13, .23, "black"),
        g.strip(-3.29, -2.72, 10.84, 11.02, .55, "blued"),
        g.strip(-3.15, -2.91, 11.00, 11.38, .25, "steel"),
        # Receiver, right-side charging handle and tangent rear sight.
        *g.rounded_strip(2.05, 10.45, 9.25, 10.91, 1.75, "blued"),
        *g.rounded_strip(10.20, 10.76, 9.18, 10.94, 1.82, "steel"),
        g.strip(3.98, 7.53, 9.79, 10.18, .040, "black", 8.886),
        g.strip(6.80, 7.17, 9.82, 10.15, 1.02, "steel", 9.23),
        g.box([9.57, 9.69, 6.62], [10.02, 10.30, 7.31], "blued"),
        g.strip(7.22, 9.46, 10.86, 11.07, .77, "blued"),
        g.strip(7.55, 9.01, 11.04, 11.19, .42, "steel"),
        g.strip(8.70, 9.22, 11.16, 11.43, .67, "blued"),
        # Straight box magazine projects to the left, across the receiver.
        g.box([6.23, 9.36, 2.48], [8.16, 10.66, 4.27], "blued"),
        g.box([5.91, 9.44, 2.67], [6.43, 10.58, 4.10], "steel"),
        g.box([2.35, 9.58, 2.76], [6.17, 10.42, 3.99], "blued"),
        g.box([2.43, 10.42, 2.89], [5.86, 10.47, 3.87], "inset"),
        g.box([2.18, 9.51, 2.68], [2.47, 10.51, 4.07], "steel"),
        g.strip(7.82, 10.86, 7.67, 7.89, 1.28, "blued"),
        *g.guard(8.28, 6.48, 2.40),
        g.tilted_strip(9.29, 9.57, 6.91, 7.72, .26, "steel", [8, 7.7, 9.43], 22.5),
    ]
    extension = [
        g.box([.15, 9.58, 2.76], [2.31, 10.42, 3.99], "blued"),
        g.box([.01, 9.49, 2.66], [.29, 10.52, 4.09], "steel"),
    ]
    return body, extension, g.optic()


def workshop_svg():
    # WorkshopDrawing accepts absolute path commands, so use cubics for the vents.
    vents = " ".join(
        f"M{x-5} {y} C{x-5} {y-7} {x+5} {y-7} {x+5} {y} "
        f"C{x+5} {y+7} {x-5} {y+7} {x-5} {y} Z"
        for y, start in ((76, 480), (90, 490))
        for x in range(start, start + 121, 25)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 192" width="640" height="192" fill="none" stroke-width="3.3333" stroke-linecap="butt" stroke-linejoin="miter">
  <title>伯格曼冲锋枪「花机关」 · 工坊侧视</title>
  <g id="guide">
    <path stroke="#72d0d3" opacity="0.29" d="M12 155 H629 M627 43 V165"/>
  </g>
  <g id="body">
    <path stroke="#72d0d3" d="M20 102 Q18 97 24 96 L75 91 Q105 88 133 90 L167 94 Q185 97 201 91 L228 84 H412 L437 88 L458 95 L452 109 H260 Q246 109 229 120 L214 125 Q199 124 184 119 Q170 115 150 121 L61 144 L26 149 Q21 150 21 145 Z"/>
    <path stroke="#72d0d3" d="M34 103 Q91 93 136 98 M64 136 L147 115 Q173 107 190 114 M234 106 Q257 101 285 101 H418 M433 100 L447 104"/>
    <path stroke="#e7f5f2" d="M26 97 L29 145 L25 149 M220 88 V78 Q220 70 230 68 H407 L417 64 H446 L456 68 M436 97 L421 97 M456 97 L469 98 H595 L606 95 H618 V73 H607 L596 69 H469 L456 68 M618 78 H625 V90 H618 M466 69 V98 M604 72 V95"/>
    <path stroke="#e7f5f2" d="M226 72 V84 M234 69 V84 M241 75 H404 M243 68 L249 60 H268 L281 67 M248 60 L253 54 H261 L266 59 M590 69 L593 63 L595 57 H600 L602 65 L606 70"/>
    <path stroke="#e7f5f2" d="M239 116 Q238 132 249 135 H265 Q278 134 282 111 M257 112 Q252 121 258 127 M395 69 L364 42 L370 33 L384 31 L423 60 L417 67 M373 41 L411 69 M370 36 L381 34 L387 39 L374 44"/>
    <path stroke="#72d0d3" d="{vents}"/>
    <path stroke="#e37275" d="M297 81 H330 M259 103 H271 M411 76 H426"/>
    <path stroke="#83cb93" d="M333 86 H386 M447 75 V88 M559 96 H581"/>
    <path stroke="#ebcb81" d="M58 128 L70 125 Q75 124 75 128 Q75 132 70 133 L59 136 Q54 135 58 128 Z M255 56 H261 M595 59 H600 M443 72 V78"/>
  </g>
  <g id="fittings" display="none">
    <image id="buddy_portrait" href="fittings/buddy_portrait.svg" x="49" y="117" width="46.67" height="53.33"/>
    <image id="extended_magazine" href="fittings/extended_magazine.svg" x="340" y="16" width="40" height="40"/>
    <image id="scope" href="fittings/scope.svg" x="245" y="35" width="83.33" height="26.67"/>
    <image id="calibration_screw" href="fittings/calibration_screw.svg" x="580" y="69" width="46.67" height="23.33"/>
    <image id="quick_release" href="fittings/quick_release.svg" x="408" y="76" width="43.33" height="26.67"/>
  </g>
</svg>
'''


def generate():
    """Regenerate just this spec using the shared generator and existing atlas."""
    source = Path(__file__).resolve()
    tools = source.parents[1]
    generator = run_path(str(tools / "armory_assets.py"))
    specs = generator["load_specs"]()
    spec = next(spec for spec in specs if spec.name == source.stem)
    assets = generator["ASSETS"]
    geometry = generator["Geometry"](generator["material_tiles"](specs))
    generator["write_body"](spec, geometry)
    generator["sprite"](spec.name + "_blank", spec.blank_mark)
    (assets / "workshop" / f"{spec.name}.svg").write_text(workshop_svg(), encoding="utf-8", newline="\n")
    generator["put"](tools.parents[1] / "_lang_fragment.json", {
        "zh_cn": {
            "item.beatjapgun.bergmann_mp18": "伯格曼冲锋枪「花机关」",
            "item.beatjapgun.bergmann_mp18_blank": "花机关枪身毛坯",
        },
        "en_us": {
            "item.beatjapgun.bergmann_mp18": "Bergmann MP18/MP28",
            "item.beatjapgun.bergmann_mp18_blank": "Bergmann Receiver Blank",
        },
    })


if __name__ == "__main__":
    generate()
