"""Export the four local mod builds as a CurseForge modpack."""
import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
PROJECTS = {
    "region-meme": "RegionMeme",
    "beatjap": "Beatjap",
    "beatjap-music": "BeatjapMusic",
    "beatjapgun": "BeatjapGun",
}
VERSION = r"[A-Za-z0-9][A-Za-z0-9._+-]*"


def main_jar(project, name):
    properties = project / "gradle.properties"
    match = re.search(rf"^[ \t]*mod_version[ \t]*=[ \t]*({VERSION})[ \t]*$",
                      properties.read_text(encoding="utf-8"), re.MULTILINE)
    if not match:
        raise SystemExit(f"{properties} 中缺少有效的 mod_version")
    jar = project / "build" / "libs" / f"{name}-{match[1]}.jar"
    if not jar.is_file():
        raise SystemExit(f"缺少 {jar}，请先构建 {project.name}")
    return jar


def main():
    parser = argparse.ArgumentParser(description="从四个本地构建产物导出 RegionMemes 启动器 ZIP")
    parser.add_argument("--version", required=True, help="整合包版本号，例如 26.3-r16")
    args = parser.parse_args()
    if not re.fullmatch(VERSION, args.version):
        parser.error("版本号须以字母或数字开头，只能包含英文字母、数字和 . _ + -")

    jars = [main_jar(ROOT / project, name) for project, name in PROJECTS.items()]
    manifest = json.loads((ROOT / "modpack" / "manifest.json").read_text(encoding="utf-8"))
    manifest["version"] = args.version
    output = ROOT / "build" / "modpack" / f"RegionMemes-{args.version}.zip"
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp) / output.name
        with ZipFile(archive, "w") as pack:
            pack.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
            for jar in jars:
                pack.write(jar, f"overrides/mods/{jar.name}")
        archive.replace(output)
    print(output)


if __name__ == "__main__":
    main()
