"""Build BeatJapGun fittings. Use --tier-palettes to write only tier assets and the comparison sheet."""

import argparse
from pathlib import Path
from runpy import run_path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
PROPS = run_path(str(TOOLS / "props_assets.py"))
WORKTREE = PROPS["WORKTREE"]
ASSETS = PROPS["ASSETS"]
ARMORY = PROPS["ARMORY"]
RENDERER = PROPS["PREVIEW"]
PREVIEWS = run_path(str(TOOLS / "preview_fittings.py"))
TIERS = ARMORY["TIERS"]
COLORS = {
    "outline": "#72d0d3",
    "detail": "#e7f5f2",
    "brass": "#ebcb81",
    "green": "#83cb93",
    "red": "#e37275",
}


def write_line_art(name, title, view_box, strokes):
    width, height = view_box
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"'
        ' fill="none" stroke-width="1" stroke-linecap="butt" stroke-linejoin="miter">',
        f"  <title>{escape(title)}</title>",
    ]
    for role, path in strokes:
        knockout = ' data-knockout="true"' if role == "outline" else ""
        lines.append(f'  <path{knockout} stroke="{COLORS[role]}" d="{path}"/>')
    lines.extend(("</svg>", ""))
    path = ASSETS / f"workshop/fittings/{name}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as output:
        output.write("\n".join(lines))


def write_fitting_tiers():
    specs = {path.stem: run_path(str(path)) for path in sorted((TOOLS / "fittings").glob("*.py"))}
    tiles = ARMORY["material_tiles"](ARMORY["load_specs"]())
    slots = ARMORY["material_slots"](tiles, PROPS["PROP_TILES"].items())
    for name, _, views in PREVIEWS["CARDS"]:
        variants = specs.get(name, {}).get("VARIANTS", {})
        suffixes = ("", *(f"_{variant}" for variant in variants))
        ARMORY["write_tier_family"](name, suffixes, slots, RENDERER, views[0][2])
        ARMORY["write_tier_item"](name, ARMORY["item_model"])


def write_tier_preview():
    gun_rows = [(spec.name, spec.name.replace("_", " ").title(), (29, 15, 0))
                for spec in ARMORY["load_specs"]()]
    fitting_rows = [(name, label, views[0][2]) for name, label, views in PREVIEWS["CARDS"]]
    margin, label_width, card_width, card_height, gap = 25, 155, 204, 65, 5
    width = 2 * margin + label_width + len(TIERS) * (card_width + gap) - gap
    height = 112 + 2 * 30 + (len(gun_rows) + len(fitting_rows)) * (card_height + gap) + margin
    sheet = Image.new("RGBA", (width, height), "#edeae1")
    draw = ImageDraw.Draw(sheet)
    ink, muted = "#27322e", "#4f5b54"
    title = ImageFont.load_default(size=26)
    heading = ImageFont.load_default(size=17)
    label_font = ImageFont.load_default(size=14)
    draw.text((margin, 20), "RegionMemes / Armory finishes", font=title, fill=ink)
    draw.line((margin, 59, width - margin, 59), fill="#a1a69a")
    captions = ("Factory", "Gold", "Diamond", "Netherite", "Nether Star")
    swatches = ("#646e72", "#b59449", "#4a6b7c", "#2c2a2e", "#26282b")
    for column, (caption, swatch) in enumerate(zip(captions, swatches)):
        x = margin + label_width + column * (card_width + gap)
        draw.rounded_rectangle((x + 9, 73, x + 25, 89), radius=3, fill=swatch)
        draw.text((x + 34, 82), caption, anchor="lm", font=heading, fill=ink)

    y = 112
    for section, rows in (("Guns", gun_rows), ("Fittings", fitting_rows)):
        draw.text((margin, y), section, font=heading, fill=muted)
        y += 30
        for name, label, angles in rows:
            draw.text((margin, y + card_height / 2), label, anchor="lm", font=label_font, fill=ink)
            for column, tier in enumerate(TIERS):
                x = margin + label_width + column * (card_width + gap)
                draw.rounded_rectangle((x, y, x + card_width - 1, y + card_height - 1), radius=5,
                                       fill="#dfe4dc", outline="#c6cec2")
                draw.rounded_rectangle((x + 160, y + 12, x + 199, y + 52), radius=4, fill="#cdd6cb")
                model = ARMORY["tier_name"](name, tier)
                faces = ARMORY["project_faces"](RENDERER, model, angles)
                x0, y0, x1, y1 = RENDERER["bounds"](faces)
                scale = min(150 / (x1 - x0), 53 / (y1 - y0), 4.7 if section == "Guns" else 9)
                image = ARMORY["raster_model"](RENDERER, faces, (316, 128), 2 * scale)
                sheet.alpha_composite(image.resize((158, 64), Image.Resampling.LANCZOS), (x + 1, y))
                with Image.open(ASSETS / f"textures/item/icons/{model}.png") as icon:
                    sheet.alpha_composite(icon.resize((32, 32), Image.Resampling.NEAREST), (x + 164, y + 16))
            y += card_height + gap

    output = WORKTREE / "_preview/gi-a1-tier-palettes.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tier-palettes", action="store_true",
                        help="Generate only tier assets and the comparison sheet.")
    args = parser.parse_args()
    if args.tier_palettes:
        write_fitting_tiers()
        write_tier_preview()
        return
    geometry = PROPS["Geometry"]()
    lang = {"zh_cn": {}, "en_us": {}}
    for path in sorted((TOOLS / "fittings").glob("*.py")):
        spec = run_path(str(path))
        name = path.stem
        chinese, english = spec["LABELS"]
        PROPS["write_model"](name, spec["build"](geometry), spec["MELEE"], item=True)
        for suffix, build in spec.get("VARIANTS", {}).items():
            PROPS["write_model"](f"{name}_{suffix}", build(geometry), spec["MELEE"], item=False)
        write_line_art(name, chinese, spec["VIEW_BOX"], spec["STROKES"])
        key = f"item.beatjapgun.{name}"
        lang["zh_cn"][key], lang["en_us"][key] = chinese, english
    PROPS["put"](WORKTREE / "_lang_fragment.json", lang)
    PREVIEWS["write_preview"](RENDERER, ASSETS, WORKTREE)
    write_fitting_tiers()


if __name__ == "__main__":
    main()
