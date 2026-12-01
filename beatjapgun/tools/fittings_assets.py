"""Build the new BeatJapGun fittings without regenerating the existing armory."""

from pathlib import Path
from runpy import run_path
from xml.sax.saxutils import escape


TOOLS = Path(__file__).resolve().parent
PROPS = run_path(str(TOOLS / "props_assets.py"))
WORKTREE = PROPS["WORKTREE"]
ASSETS = PROPS["ASSETS"]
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


def main():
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
    run_path(str(TOOLS / "preview_fittings.py"))["write_preview"](PROPS["PREVIEW"], ASSETS, WORKTREE)


if __name__ == "__main__":
    main()
