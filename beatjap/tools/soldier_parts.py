"""Generate BeatJap soldier attachments and pose-matched headgear assets.

Run with Python -I. Pass --preview PREVIOUS_REF to compare with the old item
models stored at a Git revision before the headgear conversion.
"""

import argparse
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
PILOT = runpy.run_path(str(TOOLS / "skin_pilot.py"))
Equipment = PILOT["Equipment"]
palette = PILOT["palette"]
pixel_grid = PILOT["pixel_grid"]
save_texture = PILOT["save_texture"]
BEDROCK = PILOT["BEDROCK"]
HEAD_UV = PILOT["skin_uv"](4)["head"]

# Mount coordinates from the pilot: Y up, front at -Z, origin at the bone pivot.
# The adult Java armor head adds one player pixel on each side of the base cube.
HELMET_ORIGIN = (-5, -1, -5)
HELMET_SIZE = (10, 10, 10)
HEADGEAR_IDS = ("m35_helmet", "type90_helmet", "douli_hat")

STRAW = palette("01234", "51402b 795834 a87a41 c89c59 e2bc77")
GUO_PACK = palette("01234brRA", "3d3930 544c3a 6c624a 87795d a1906e 594032 422f27 78543d b49a69")
CN_POUCH = palette("01234aA", "39392b 53513a 706a4a 93865c b0a076 8a6b3f caac6c")
SHEATH = palette("01234rRLK", "241f1e 3d2f2a 524039 675246 8d7560 78312b a94536 cc6650 999183")

# Extend the palette table in the pilot's private runpy namespace.
PART_COLORS = PILOT["PART_COLORS"]
PART_COLORS.update({
    "m35_helmet": PART_COLORS["m35"],
    "type90_helmet": PART_COLORS["type90"],
    "douli_hat": STRAW,
    "backpack_guo": GUO_PACK,
    "ammo_pouch_cn": CN_POUCH,
    "dadao_sheath": SHEATH,
})

# The top and walls use contiguous tonal clusters like the iron and turtle
# armor layers. Lower transparent texels expose the soldier's skin.
STEEL_WALLS = {
    "m35_helmet": {
        "front": "23443321 34444432 23333321",
        "left": "23443321 34t43321 2tWt3321 ....2221",
        "right": "12334432 23444332 22332332 1122....",
        "back": "12333321 23333221 22222211 12221110",
    },
    "type90_helmet": {
        "front": "233A4321 34aAa332 23a2a321",
        "left": "23444321 34444432 23333321",
        "right": "12344432 23444332 12233321",
        "back": "12334321 23444321 22233321",
    },
}
STEEL_TOP = {
    "m35_helmet": """
        12222211 23333221 23444332 34444432
        34444332 34443321 23333221 12332210
    """,
    "type90_helmet": """
        12222211 23333321 23444332 34444432
        34444332 34443332 23333321 12332210
    """,
}


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def put_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    save_texture(image, path)


def armor_paint(name):
    atlas = Image.new("RGBA", (64, 32))
    if name == "douli_hat":
        panels = dict.fromkeys(("front", "right", "left", "back"), "23132312")
        panels["top"] = """
            12222221 23323332 23242332 22444422
            23244432 23242332 23323332 12222221
        """
    else:
        panels = {**STEEL_WALLS[name], "top": STEEL_TOP[name]}
    for side, pixels in panels.items():
        atlas.paste(pixel_grid(pixels, PART_COLORS[name]), HEAD_UV[side][:2])
    return atlas


def armor_cube(part, armor):
    # The pilot uses face UVs in Bedrock's direction and orientation conventions.
    # Reserve the top 16 rows for the shared vanilla head unwrap.
    part.atlas.paste(armor.crop((0, 0, 32, 16)), (0, 0))
    part.y = 17
    uv = {}
    for side, (u, v, end_u, end_v) in HEAD_UV.items():
        uv[BEDROCK[side]] = (
            {"uv": [end_u, end_v], "uv_size": [u - end_u, v - end_v]}
            if side == "bottom" else {"uv": [u, v], "uv_size": [end_u - u, end_v - v]}
        )
    part.bones[0]["cubes"].append({"origin": HELMET_ORIGIN, "size": HELMET_SIZE, "uv": uv})


def steel_part(name, armor):
    part = Equipment(name, "head")
    armor_cube(part, armor)
    if name == "m35_helmet":
        part.cube((-5.35, 4.76, -5.64), (10.7, .76, 5.9), "230130",
                  front="22333332211", left="222111", right="111222",
                  top="""12333332210 23333333221 23344433221
                         23333333221 22333332221 12333332210""")
        # The rolled back edge is one tilted sheet, with its fold painted in.
        part.bone("rear_flare", (0, 5.27, .12), (11, 0, 0))
        part.cube((-5.62, 3.98, -.09), (11.24, 1.57, 6.17), "222231",
                  left="333221 222110", right="122333 011222",
                  back="23333332221 12222221110",
                  top="""22333332221 23333333221 23344333221
                         23333333221 22333332221 12222221110""")
    else:
        part.cube((-5.24, 5.07, -5.26), (10.48, .64, 10.52), "231130",
                  front="2333332211", back="2222221111",
                  left="23333222111", right="11223333321")
    return part


def douli_part():
    part = Equipment("douli_hat", "head")
    # The woven ribs and three broad value bands suggest the shallow cone.
    # The lower binding also covers the perimeter of the vanilla helmet layer.
    part.cube((-8, 8.08, -7), (16, .96, 14), "211131",
              front="1222222222222221", back="1222222222222221",
              left="12222222222221", right="12222222222221",
              top="""
                  1222222222222221
                  2323323323323232
                  2332332332332332
                  2333232332323332
                  2333323443233332
                  2233334444333322
                  2223344444433222
                  2223344444433222
                  2333334444333332
                  2333323443233332
                  2333232332323332
                  2332332332332332
                  2323323323323232
                  1222222222222221
              """,
              bottom="""
                  1111111111111111 1222212222122221 1212222222221221
                  1221221221221221 1222122222212221 1122221111222211
                  1222211111122221 1222211111122221 1122221111222211
                  1222122222212221 1221221221221221 1212222222221221
                  1222212222122221 1111111111111111
              """)
    part.cube((-2.5, 8.92, -2.5), (5, 1.4, 5), "343441",
              front="34443", back="23332", right="33443", left="34433",
              top="34443 44443 44344 43444 34443")
    return part


def guo_backpack():
    part = Equipment("backpack_guo", "body")
    part.cube((-3.5, -10, 2.06), (7, 7.8, 3.05), "112230",
              back="""3333322 3333222 3323222 3322222
                      3222221 3222121 3222221 1111110""",
              right="443 433 433 432 332 332 321 110",
              left="432 332 332 322 322 221 221 110")
    part.cube((-3.63, -6.15, 4.85), (7.26, 4.0, .68), "221332",
              back="3444432 3434332 3333332 2232221", top="3444432")
    for x in (-2.27, 1.27):
        part.cube((x, -9.47, 5.12), (1, 7.4, .54), "bRrbrb",
                  back="R R b b A b r")
    return part


def cn_pouches():
    part = Equipment("ammo_pouch_cn", "body")
    for x in (-3.58, .72):
        part.cube((x, -10.8, -3.55), (2.86, 3.28, 1.53), "221230",
                  front="332 322 211", left="32 22 21", right="33 32 21")
        part.cube((x - .12, -8.64, -3.75), (3.1, 1.16, 1.82), "231340",
                  front="4A3", top="443 332")
    return part


def dadao_sheath():
    part = Equipment("dadao_sheath", "body")
    part.bone("back_slant", (0, -5, 2.8), (0, 0, -32))
    part.cube((-1.48, -12.3, 2.31), (2.96, 11.2, 1.18), "131231",
              back="332 342 343 342 332 332 332 332 332 322 110",
              left="2 3 3 3 3 3 3 3 2 2 1", right="3 4 4 3 3 3 3 3 3 2 1")
    part.cube((-1.58, -2.08, 2.25), (3.16, 1.03, 1.31), "012131", back="3K2")
    part.cube((-1.55, -12.53, 2.27), (3.1, .85, 1.25), "012120", back="221")
    part.cube((-.46, -1.13, 2.47), (.94, 3.3, .88), "132342", back="4 2 3")
    part.cube((-.57, 1.96, 2.40), (1.16, .57, 1.03), "122332", back="3")
    part.cube((.21, 1.16, 2.82), (1.35, .84, .73), "rRLrLr", back="L")
    part.cube((1.12, -2.44, 2.91), (1.03, 4, .46), "rRLrLr", back="L R R r")
    return part


def field_gear():
    ri_pack, ri_pouches, canteen = PILOT["make_field_gear"]()
    # Run the short cloth loop from the canteen's side tab back to the belt.
    canteen.cube((4.8, -8.35, 2.02), (.8, .82, 2.18), "aAaaAa",
                 top="A a", left="aa")
    return {
        "backpack_ri": ri_pack,
        "backpack_guo": guo_backpack(),
        "ammo_pouch_ri": ri_pouches,
        "ammo_pouch_cn": cn_pouches(),
        "canteen": canteen,
        "dadao_sheath": dadao_sheath(),
    }


def write_part(name, part):
    height = 32 if part.y + part.row_height < 32 else 64
    atlas = part.atlas.crop((0, 0, 64, height))
    put_json(ASSETS / f"geo/soldier_part/{name}.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": f"geometry.beatjap.{name}",
                "texture_width": atlas.width,
                "texture_height": atlas.height,
            },
            "bones": part.bones,
        }],
    })
    put_png(ASSETS / f"textures/entity/soldier_part/{name}.png", atlas)


# Hand-pixelled like vanilla inventory sprites, at 1:1 resolution.
ICONS = {
    "m35_helmet": """
        ................
        ................
        ................
        .....000000.....
        ...003333220....
        ..03444433220...
        ..034333t3220...
        .034333tWt3210..
        .0332222t23210..
        .0222211232210..
        02220000132210..
        0000....0132210.
        .........001110.
        ...........000..
        ................
        ................
    """,
    "type90_helmet": """
        ................
        ................
        .....000000.....
        ....03333220....
        ...0344443320...
        ..0344A4333220..
        ..034aAa333210..
        ..033a2a333210..
        .0333333222210..
        .0233222222110..
        .00001122222110.
        .....000000000..
        ................
        ................
        ................
        ................
    """,
    "douli_hat": """
        ................
        ................
        ................
        .......11.......
        ......1331......
        .....134331.....
        ....13434331....
        ...1343434331...
        ..13343434331...
        .1343434323231..
        .03333322222201.
        ..0011122222110.
        .....00000000...
        ................
        ................
        ................
    """,
}


def write_headgear(names=HEADGEAR_IDS):
    for name in names:
        armor = armor_paint(name)
        part = douli_part() if name == "douli_hat" else steel_part(name, armor)
        write_part(name, part)
        put_json(ASSETS / f"equipment/{name}.json", {
            "layers": {"humanoid": [{"texture": f"beatjap:{name}"}]},
        })
        put_png(ASSETS / f"textures/entity/equipment/humanoid/{name}.png", armor)
        put_png(ASSETS / f"textures/item/{name}.png", pixel_grid(ICONS[name], PART_COLORS[name]))
        put_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"beatjap:item/{name}"},
        })


def part_faces(name):
    path = ASSETS / f"geo/soldier_part/{name}.geo.json"
    geometry = json.loads(path.read_text(encoding="utf-8"))["minecraft:geometry"][0]
    with Image.open(ASSETS / f"textures/entity/soldier_part/{name}.png") as image:
        atlas = image.convert("RGBA")
    faces = []
    for bone in geometry["bones"]:
        for cube in bone["cubes"]:
            regions = {}
            for side, direction in BEDROCK.items():
                u, v = cube["uv"][direction]["uv"]
                w, h = cube["uv"][direction]["uv_size"]
                regions[side] = (min(u, u + w), min(v, v + h), max(u, u + w), max(v, v + h))
            for face in PILOT["cube_faces"](cube["origin"], cube["size"], atlas, regions):
                if "rotation" in bone:
                    points = tuple(PILOT["rotate_point"](p, bone["pivot"], bone["rotation"])
                                   for p in face.corners)
                    face = PILOT["Face"](points, face.texture, face.shade)
                faces.append(face)
    return faces


def previous_icons(ref):
    # Use the previous models and their actual GUI transforms, rendered into
    # 16px inventory cells with the existing maximum-quality sampling.
    soft = runpy.run_path(str(TOOLS / "headgear_soft.py"))

    def read(path):
        return subprocess.check_output(
            ["git", "show", f"{ref}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
        )

    icons = {}
    for name in HEADGEAR_IDS:
        model = json.loads(read(ASSETS / f"models/item/{name}.json"))
        texture = model["textures"]["materials"].split(":", 1)[1]
        with Image.open(BytesIO(read(ASSETS / f"textures/{texture}.png"))) as image:
            faces = soft["item_faces"](model, image.convert("RGBA"))

        def project(point):
            x, y, z = soft["item_point"](point, model["display"]["gui"])
            return x, -y, z

        icons[name] = soft["render"](faces, project, (16, 16), (8, 8), 1, 3)
    return icons


def write_preview(part_ids, old_icons):
    size = (1140, 1390)
    sheet = Image.new("RGBA", size, "#f1eee5")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=34)
    label = ImageFont.load_default(size=18)
    small = ImageFont.load_default(size=14)
    ink, muted, panel = "#272e29", "#526058", "#e2e4da"
    draw.text((28, 20), "RegionMemes / Soldier Equipment", font=title, fill=ink)
    draw.text((29, 66), "Attachments at rest / 45° and side profiles", font=label, fill=muted)
    draw.line((28, 99, 1112, 99), fill="#b4baae")

    for index, name in enumerate(part_ids):
        x = 28 + index % 3 * 364
        y = 113 + index // 3 * 174
        draw.text((x, y), name, font=label, fill=ink)
        faces = part_faces(name)
        yaw = 135 if name in {"backpack_ri", "backpack_guo", "canteen", "dadao_sheath"} else 45
        for col, (view, angle, pitch) in enumerate((("45°", yaw, 23), ("Side", 90, 0))):
            left = x + col * 177
            draw.rounded_rectangle((left, y + 27, left + 170, y + 159), radius=7, fill=panel)
            image = PILOT["render_centered"](faces, (170, 116), angle, pitch, 7.7)
            sheet.alpha_composite(image, (left, y + 27))
            draw.text((left + 85, y + 145), view, anchor="mt", font=small, fill=muted)

    draw.line((28, 646, 1112, 646), fill="#b4baae")
    draw.text((28, 661), "Fitting and inventory", font=title, fill=ink)
    positions = (28, 272, 516)
    for x, caption in zip(positions, ("Front", "Left side", "45°")):
        draw.text((x + 116, 708), caption, font=small, fill=muted, anchor="mt")
    for x, caption in ((842, "Previous"), (1028, "16 px sprite")):
        draw.text((x, 708), caption, font=small, fill=muted, anchor="mt")

    skin_dir = TOOLS / "skin_pilot/out"
    skins = ("central_soldier_64.png", "ri_private_64.png", "balu_soldier_64.png")
    captions = ("M35 steel helmet", "Type 90 steel helmet", "Bamboo rain hat")
    for i, (name, skin_name, caption) in enumerate(zip(HEADGEAR_IDS, skins, captions)):
        y = 732 + i * 215
        draw.text((28, y), caption, font=label, fill=ink)
        with Image.open(skin_dir / skin_name) as skin:
            head = list(PILOT["player_faces"](skin.convert("RGBA"), equipped=True, head_only=True))
        worn = [PILOT["Face"](tuple((x, yy - 24, z) for x, yy, z in face.corners),
                              face.texture, face.shade) for face in head]
        worn.extend(part_faces(name))
        for x, (yaw, pitch) in zip(positions, ((0, 0), (90, 0), (45, 18))):
            draw.rounded_rectangle((x, y + 26, x + 231, y + 196), radius=8, fill=panel)
            camera = PILOT["Camera"](yaw, pitch, 10.55, (116, 123))
            sheet.alpha_composite(PILOT["render"](worn, (232, 170), camera), (x, y + 26))

        with Image.open(ASSETS / f"textures/item/{name}.png") as icon:
            for x, sprite in ((842, old_icons[name]), (1028, icon.convert("RGBA"))):
                top = y + 62
                draw.rectangle((x - 48, top, x + 47, top + 95), fill="#c5c9bd", outline="#9ea89a")
                zoomed = sprite.resize((80, 80), Image.Resampling.NEAREST)
                sheet.alpha_composite(zoomed, (x - 40, top + 8))
    output = ROOT / "_preview/soldier_parts.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)
    print(output.relative_to(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", metavar="PREVIOUS_REF", help="build the fitting and comparison sheet")
    args = parser.parse_args()
    old = previous_icons(args.preview) if args.preview else None
    write_headgear()
    gear = field_gear()
    for name, part in gear.items():
        write_part(name, part)
    if old is not None:
        write_preview((*HEADGEAR_IDS, *gear), old)


if __name__ == "__main__":
    main()
