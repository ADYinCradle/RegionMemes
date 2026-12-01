"""Regenerate the BeatJap steel helmet assets with Python -I."""

from pathlib import Path
from runpy import run_path


def main():
    generator = run_path(str(Path(__file__).with_name("soldier_parts.py")))
    generator["write_headgear"](("m35_helmet", "type90_helmet"))


if __name__ == "__main__":
    main()
