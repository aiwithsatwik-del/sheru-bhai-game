"""Cuts the five ElevenLabs takes of the auction (one per character, all lines with pauses between them) into the game's voice files.

    python3 Tools/auction_voices.py FOLDER      FOLDER holds host.mp3, sheru.mp3, tiger.mp3, kaal.mp3 and panther.mp3

Writes Audio/Final/ID.ogg and a copy in Game/Assets/Resources/Voices, where the game finds a line by its id.
Who speaks with which voice stands in Dialogue/Telugu/voices_cast.csv. Needs ffmpeg.
"""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINAL, GAME = ROOT / "Audio/Final", ROOT / "Game/Assets/Resources/Voices"
RATE = 44100
# take: (id before the number, semitones, [(line number, from, to) in seconds])
TAKES = {
    "host": ("auction_", 0, [(1, 0, 2.95), (2, 3.95, 7.3), (3, 8.05, 11.85), (4, 12.6, 14.2), (5, 14.9, 16.3), (6, 16.75, 19.1), (7, 19.75, 22.7), (8, 23.1, 25.6), (9, 26.2, 29.2)]),
    "sheru": ("auction_sheru_", -1.5, [(1, 0, 1.4), (2, 2.4, 4.9), (3, 5.7, 7.7), (4, 8.6, 10.4), (5, 11.0, 12.9), (6, 13.25, 14.3), (7, 14.8, 17.6)]),
    "tiger": ("auction_tiger_", 0, [(1, 0, 1.95), (2, 3.3, 6.45), (3, 7.3, 10.4), (4, 11.4, 13.36)]),
    "kaal": ("auction_kaal_", -3, [(1, 0, 2.6), (2, 3.55, 6.5), (3, 7.05, 10.8)]),
    "panther": ("auction_panther_", 0, [(1, 0, 2.1), (2, 3.0, 6.3), (3, 6.6, 9.44)]),
}
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04"


def cut(job):
    take, name, semitones, start, end = job
    pitch = 2 ** (semitones / 12)
    parts = [f"atrim={start}:{end}", "asetpts=N/SR/TB", "highpass=f=70", TRIM, "areverse", TRIM, "afade=t=in:d=0.03", "areverse"]
    if semitones:
        parts += [f"asetrate={RATE * pitch:.0f}", f"aresample={RATE}", f"atempo={1 / pitch:.5f}"]
    parts += ["loudnorm=I=-16:TP=-1.5:LRA=9", f"aresample={RATE}"]
    out = FINAL / f"{name}.ogg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(take), "-af", ",".join(parts), "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", str(out)], check=True)
    shutil.copy(out, GAME / out.name)
    seconds = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)], capture_output=True, text=True, check=True).stdout
    return f"{name} {float(seconds):.2f} s"


def main():
    folder = Path(sys.argv[1])
    FINAL.mkdir(parents=True, exist_ok=True)
    GAME.mkdir(parents=True, exist_ok=True)
    jobs = [(folder / f"{take}.mp3", f"{prefix}{n:03}", tone, a, b) for take, (prefix, tone, lines) in TAKES.items() for n, a, b in lines]
    with ThreadPoolExecutor(4) as pool:
        print("\n".join(pool.map(cut, jobs)))


if __name__ == "__main__":
    main()
