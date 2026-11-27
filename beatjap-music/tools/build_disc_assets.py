"""Transcode an official audiobook catalog and generate native jukebox resources."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4
import zlib


PROJECT = Path(__file__).resolve().parents[1]
MOD_ID = "governance_records"
SAMPLE_RATE = 44_100
VOLUMES = "一二三四五"
PALETTES = [
    ((137, 41, 56), (232, 123, 130), (255, 222, 184)),
    ((52, 87, 135), (111, 169, 228), (224, 245, 255)),
    ((46, 102, 75), (108, 184, 133), (224, 249, 194)),
    ((144, 82, 45), (233, 162, 76), (255, 237, 169)),
    ((93, 59, 133), (167, 128, 211), (250, 222, 252)),
]


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def png_chunk(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))


def write_disc_texture(path, volume):
    shadow, label, highlight = PALETTES[volume - 1]
    rows = bytearray()
    for y in range(16):
        rows.append(0)  # Unfiltered PNG scanline.
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            radius = dx * dx + dy * dy
            if radius > 54 or radius < 0.6:
                rows.extend((0, 0, 0, 0))
                continue

            if radius > 42:
                color = (71, 69, 86) if dx + dy < -2 else (17, 16, 25)
            elif radius > 15:
                groove = int(radius ** 0.5 * 2) % 2
                color = (31 + 12 * groove, 29 + 10 * groove, 42 + 12 * groove)
                if dx + dy < -4 and groove:
                    color = (67, 64, 84)
            else:
                color = label if dx + dy < 0 else shadow
                if y == 9 and 5 <= x < 5 + volume:
                    color = highlight
            rows.extend((*color, 255))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(rows))
        + png_chunk(b"IEND", b"")
    )


def ogg_duration(path):
    last_granule = 0
    last_page = False
    with path.open("rb") as audio:
        while header := audio.read(27):
            if len(header) != 27 or header[:4] != b"OggS":
                raise ValueError(f"Invalid Ogg page in {path.name}")
            granule = int.from_bytes(header[6:14], "little", signed=True)
            last_granule = max(last_granule, granule)
            segments = audio.read(header[26])
            if len(segments) != header[26] or len(audio.read(sum(segments))) != sum(segments):
                raise ValueError(f"Truncated Ogg page in {path.name}")
            last_page = bool(header[5] & 4)
    if not last_granule or not last_page:
        raise ValueError(f"Incomplete Ogg stream in {path.name}")
    return last_granule / SAMPLE_RATE


def track_id(track):
    return f"music_disc_volume_{track['volume']:02d}_track_{track['track']:03d}"


@contextmanager
def work_directory(parent):
    # Inherit project access permissions when Windows tools reopen generated files.
    path = parent.resolve() / f".record-work-{uuid4().hex}"
    path.relative_to(PROJECT)
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path)


def transcode(track, cache, ffmpeg):
    url = track["url"]
    if urlsplit(url).scheme != "https":
        raise ValueError(f"Expected an HTTPS audio URL for {track_id(track)}")
    stem = sha256(url.encode()).hexdigest()
    ogg = cache / f"{stem}.ogg"
    if not ogg.is_file():
        with work_directory(cache) as work:
            original = work / "original.mp3"
            converted = work / "converted.ogg"
            request = Request(url, headers={"Referer": track["source"], "User-Agent": "Mozilla/5.0"})
            with urlopen(request, timeout=40) as response, original.open("wb") as destination:
                shutil.copyfileobj(response, destination)
                size = response.headers.get("Content-Length")
                if size is not None and int(size) != destination.tell():
                    raise ValueError(f"Incomplete download for {track_id(track)}")
            subprocess.run(
                [ffmpeg, "-hide_banner", "-loglevel", "error", "-xerror", "-nostdin", "-i", str(original),
                 "-map", "0:a:0", "-map_metadata", "-1", "-ac", "1", "-ar", str(SAMPLE_RATE),
                 "-c:a", "libvorbis", "-q:a", "4", str(converted)],
                check=True,
            )
            converted.replace(ogg)
    duration = ogg_duration(ogg)
    expected = track.get("durationSeconds")
    if expected is not None and abs(duration - expected) > max(3, expected * 0.02):
        raise ValueError(f"{track_id(track)} has {duration:.2f}s of audio, expected {expected:.2f}s")
    return ogg, duration


def generate(root, tracks, audio):
    assets = root / "assets" / MOD_ID
    data = root / "data" / MOD_ID / "jukebox_song"
    ids = []
    sounds = {}
    zh_cn = {}
    en_us = {}
    sources = [
        "# 播音来源",
        "",
        "音频来源为共产党员网《习近平谈治国理政》有声书，按篇收录官方播音。",
        "游戏内音频转码为单声道 Ogg Vorbis，保留该篇的完整内容和顺序。",
        "共产党员网的转载说明要求准确转载、注明信息来源及非商业使用。",
        "",
        "https://www.12371.cn/gjgx/",
        "",
    ]
    for volume in sorted({track["volume"] for track in tracks}):
        name = f"disc_volume_{volume:02d}"
        write_disc_texture(assets / "textures" / "item" / f"{name}.png", volume)
        write_json(assets / "models" / "item" / f"{name}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"{MOD_ID}:item/{name}"},
        })

    for track, (ogg, duration) in zip(tracks, audio, strict=True):
        record_id = track_id(track)
        ids.append(record_id)
        volume = track["volume"]
        item_key = f"item.{MOD_ID}.{record_id}"
        song_key = f"jukebox_song.{MOD_ID}.{record_id}"
        zh_cn[item_key] = f"《习近平谈治国理政》第{VOLUMES[volume - 1]}卷唱片 · {track['track']:03d}"
        en_us[item_key] = f"The Governance of China, Volume {volume} · Disc {track['track']:03d}"
        zh_cn[song_key] = track["title"]
        en_us[song_key] = track["title"]
        audio_path = assets / "sounds" / f"{record_id}.ogg"
        audio_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ogg, audio_path)
        sounds[record_id] = {"sounds": [{"name": f"{MOD_ID}:{record_id}", "stream": True}]}
        write_json(data / f"{record_id}.json", {
            "sound_event": f"{MOD_ID}:{record_id}",
            "description": {"translate": song_key},
            "length_in_seconds": round(duration, 3),
            "comparator_output": volume,
        })
        write_json(assets / "items" / f"{record_id}.json", {
            "model": {"type": "minecraft:model", "model": f"{MOD_ID}:item/disc_volume_{volume:02d}"},
        })
        sources.append(f"- 第{VOLUMES[volume - 1]}卷 {track['track']:03d}｜{track['title']}｜{track['source']}")

    write_json(assets / "sounds.json", sounds)
    write_json(assets / "lang" / "zh_cn.json", zh_cn)
    write_json(assets / "lang" / "en_us.json", en_us)
    registry = root / MOD_ID / "tracks.txt"
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text("\n".join(ids) + "\n", encoding="utf-8")
    (root / "AUDIO-SOURCES.md").write_text("\n".join(sources) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    tracks = sorted(json.loads(args.catalog.read_text(encoding="utf-8")),
                    key=lambda track: (track["volume"], track["track"]))
    if not tracks or len({track_id(track) for track in tracks}) != len(tracks):
        parser.error("The catalog must contain tracks with unique volume/track pairs.")
    if not all(1 <= track["volume"] <= len(VOLUMES) and track["track"] > 0 for track in tracks):
        parser.error("Each track must have a valid volume and a positive playlist number.")

    cache = PROJECT / "build" / "disc-audio-cache"
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(transcode, track, cache, args.ffmpeg) for track in tracks]
        audio = []
        for track, job in zip(tracks, jobs, strict=True):
            media = job.result()
            audio.append(media)
            print(f"{track_id(track)}: {media[1]:.2f}s", flush=True)

    output = PROJECT / "src" / "main" / "generated"
    with work_directory(output.parent) as work:
        staging = work / "generated"
        previous = work / "previous"
        generate(staging, tracks, audio)
        if output.exists():
            output.rename(previous)
        try:
            staging.rename(output)
        except OSError:
            if previous.exists():
                previous.rename(output)
            raise
    print(f"Generated {len(tracks)} discs in {output}", flush=True)


if __name__ == "__main__":
    main()
