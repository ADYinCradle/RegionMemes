"""Render the transcribed melodies to the mod's optional background tracks."""

import argparse
from array import array
from fractions import Fraction
from functools import cache
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import wave


PROJECT = Path(__file__).resolve().parents[1]
RESOURCES = PROJECT / "src" / "main" / "resources"
SCORES = PROJECT / "tools" / "bgm"
ASSETS = RESOURCES / "assets" / "governance_bgm"
SAMPLE_RATE = 44_100


@cache
def render_note(midi, frames):
    frequency = 440 * 2 ** ((midi - 69) / 12)
    attack = min(round(0.025 * SAMPLE_RATE), frames // 4)
    release = min(round(0.075 * SAMPLE_RATE), frames // 3)
    phase_step = math.tau * frequency / SAMPLE_RATE
    samples = array("f")
    for index in range(frames):
        phase = phase_step * index
        envelope = min(1.0, index / max(1, attack), (frames - index - 1) / max(1, release))
        swell = 0.9 + 0.1 * math.sin(math.tau * 3.8 * index / SAMPLE_RATE)
        lead = math.sin(phase) + 0.20 * math.sin(2 * phase) + 0.11 * math.sin(3 * phase)
        octave = 0.17 * math.sin(phase / 2)
        samples.append(envelope * swell * (lead + octave))
    return samples


def render_score(score, output):
    tokens = [
        token
        for line in score.read_text(encoding="utf-8").splitlines()
        for token in line.partition("#")[0].split()
    ]
    tempo, *notes = tokens
    frames_per_beat = Fraction(SAMPLE_RATE * 60, int(tempo))
    dry = array("f")
    elapsed = Fraction(0)
    for token in notes:
        pitch, length = token.split(":")
        elapsed += Fraction(length)
        frames = round(frames_per_beat * elapsed) - len(dry)
        if frames <= 0:
            raise ValueError(f"Invalid note duration {token} in {score.name}")
        dry.extend((array("f", [0.0]) * frames) if pitch == "r" else render_note(int(pitch), frames))

    dry.extend(array("f", [0.0]) * round(SAMPLE_RATE * 0.36))
    first_echo = round(SAMPLE_RATE * 0.077)
    second_echo = round(SAMPLE_RATE * 0.154)
    pcm = array("h")
    for index, value in enumerate(dry):
        if index >= first_echo:
            value += 0.14 * dry[index - first_echo]
        if index >= second_echo:
            value += 0.06 * dry[index - second_echo]
        pcm.append(round(value * 8700))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    return len(pcm) / SAMPLE_RATE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    manifest = RESOURCES / "governance_records" / "bgm_tracks.txt"
    tracks = manifest.read_text(encoding="utf-8").split()
    if not tracks or len(set(tracks)) != len(tracks):
        parser.error("The BGM manifest must contain distinct track IDs.")

    sound_ids = {}
    output = ASSETS / "sounds" / "bgm"
    output.mkdir(parents=True, exist_ok=True)
    for track in tracks:
        wav = io.BytesIO()
        length = render_score(SCORES / f"{track}.txt", wav)
        ogg = subprocess.run(
            [args.ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin",
             "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "5", "-f", "ogg", "pipe:1"],
            input=wav.getvalue(),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
        (output / f"{track}.ogg").write_bytes(ogg)
        sound_ids[f"bgm.{track}"] = {"sounds": [{"name": f"governance_bgm:bgm/{track}", "stream": True}]}
        print(f"{track}: {length:.2f}s", flush=True)
    (ASSETS / "sounds.json").write_text(json.dumps(sound_ids, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
