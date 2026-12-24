"""Turns the raw ElevenLabs voices into the game's voices.

    python3 Tools/voices.py            all lines
    python3 Tools/voices.py sheru      one character

Reads Incoming/Voices/NAME_001.wav (or mp3, m4a, ogg) and the settings ChatGPT chose by ear in Audio/Settings/voices.json.
Writes Audio/Final/NAME_001.ogg and a copy in Game/Assets/Resources/Voices, where the game finds it by its name.
The raw files are never changed. Needs ffmpeg.
"""
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, FINAL = ROOT / "Incoming/Voices", ROOT / "Audio/Final"
GAME = ROOT / "Game/Assets/Resources/Voices"
RATE = 44100


def tempo(factor):
    """ffmpeg's atempo sounds best between 0.5 and 2, so bigger changes go in steps."""
    steps = []
    while not .5 <= factor <= 2:
        step = 2 if factor > 2 else .5
        steps.append(step)
        factor /= step
    return [f"atempo={s:.5f}" for s in steps + [factor]]


def chain(s):
    pitch = 2 ** (s.get("pitch", 0) / 12)
    parts = ["silenceremove=start_periods=1:start_threshold=-50dB", "areverse", "silenceremove=start_periods=1:start_threshold=-50dB", "areverse",
             f"aresample={RATE}", f"asetrate={RATE * pitch:.0f}", f"aresample={RATE}", *tempo(s.get("speed", 1) / pitch)]
    for band in s.get("eq", []):
        parts.append(f"equalizer=f={band['hz']}:t=o:w={band.get('width', 1)}:g={band['gain']}")
    room = s.get("reverb", 0)
    if room:
        parts.append(f"aecho=1:1:23|41|67:{.45 * room:.3f}|{.3 * room:.3f}|{.18 * room:.3f}")
    parts.append(f"loudnorm=I={s.get('loudness', -16)}:TP=-1.5:LRA=9")
    return ",".join(parts)


def main():
    settings = json.loads((ROOT / "Audio/Settings/voices.json").read_text(encoding="utf-8"))
    wanted = []
    for lines in ("all_lines.csv", "radio_lines.csv"):
        with open(ROOT / "Dialogue/Telugu" / lines, encoding="utf-8-sig") as f:
            wanted += [row["file"] for row in csv.DictReader(f)]
    raw = {p.stem.lower(): p for p in sorted(RAW.iterdir()) if p.suffix.lower() in (".wav", ".mp3", ".m4a", ".ogg")}
    only = sys.argv[1:]
    made, missing = 0, []
    for folder in (FINAL, GAME):
        folder.mkdir(parents=True, exist_ok=True)
    for name in wanted:
        who = re.sub(r"_\d+$", "", name)
        if only and who not in only:
            continue
        if name not in raw:
            missing.append(name)
            continue
        if who not in settings:
            sys.exit(f"voices.json has no settings for {who}")
        out = FINAL / f"{name}.ogg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw[name]), "-af", chain(settings[who]),
                        "-ac", "1", "-ar", str(RATE), "-c:a", "libvorbis", "-q:a", "4", str(out)], check=True)
        shutil.copy(out, GAME / out.name)
        made += 1
    print(f"{made} voices made, {len(missing)} not recorded yet: {' '.join(missing)}")
    odd = sorted(set(raw) - set(wanted))
    if odd:
        print("These file names match no line:", " ".join(odd))


if __name__ == "__main__":
    main()
