"""Refresh the catalog from official audiobook playlists using curl."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import json
from pathlib import Path
import re
from shutil import which
from subprocess import run
from urllib.parse import urlencode, urlsplit


PLAYLISTS = (
    "https://www.12371.cn/special/xjptzglz/d1j/",
    "https://www.12371.cn/special/xjptzglz/d2j/",
    "https://www.12371.cn/special/xjptzglz/d3j/",
    "https://www.12371.cn/special/zglz4yp/",
    "https://www.12371.cn/special/zglz5/yp/",
)
PLAYBACK_API = "https://vdn.apps.cntv.cn/api/getHttpVideoInfo.do"
PLAYLIST_ROW = re.compile(
    r"""\[['"]((?:\\.|[^"'\r\n])*)['"],\s*['"]([a-f0-9]{32})['"]""",
    re.IGNORECASE,
)


def fetch_text(url):
    response = run(
        ["curl", "--fail", "--silent", "--show-error", "--location",
         "--max-time", "20", "--retry", "2", "--proto", "=https", url],
        check=True,
        capture_output=True,
    )
    return response.stdout.decode("utf-8")


def fetch_playlist(volume, source):
    entries = []
    for track, match in enumerate(PLAYLIST_ROW.finditer(fetch_text(source)), start=1):
        title, guid = match.groups()
        title = unescape(re.sub(r"<[^>]+>", "", title)).strip()
        entries.append({
            "volume": volume,
            "track": track,
            "title": title,
            "guid": guid,
            "source": source,
        })
    if not entries:
        raise ValueError(f"No tracks found in official playlist {source}")
    return entries


def fetch_playback(entry):
    url = f"{PLAYBACK_API}?{urlencode({'pid': entry['guid']})}"
    payload = json.loads(fetch_text(url))
    video = payload.get("video", {})
    chapters = video.get("chapters", [])
    if len(chapters) != 1:
        raise ValueError(f"Expected one audio file for {entry['guid']}")
    audio_url = chapters[0]["url"]
    audio = urlsplit(audio_url)
    if audio.scheme != "https" or not audio.path.lower().endswith(".mp3"):
        raise ValueError(f"Expected a public HTTPS MP3 for {entry['guid']}")
    duration = float(video["totalLength"])
    if not 0 < duration < float("inf"):
        raise ValueError(f"Invalid duration for {entry['guid']}")
    if duration.is_integer():
        duration = int(duration)
    return {**entry, "url": audio_url, "durationSeconds": duration}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("catalog.json")
    )
    args = parser.parse_args()
    if not which("curl"):
        parser.error("curl is required to refresh the catalog")

    entries = []
    for volume, source in enumerate(PLAYLISTS, start=1):
        entries.extend(fetch_playlist(volume, source))

    with ThreadPoolExecutor(max_workers=8) as executor:
        catalog = list(executor.map(fetch_playback, entries))
    args.output.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Wrote {len(catalog)} tracks to {args.output}")


if __name__ == "__main__":
    main()
