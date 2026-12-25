"""Makes a video with sound from the pictures of the game's -auctiontest (Game/Assets/Scripts/Auction/AuctionTest.cs).

Usage: python Tools/auction_video.py FOLDER OUT.mp4
"""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOUNDS = ROOT / "Game/Assets/Resources/Auction"
VOICES = SOUNDS.parent / "Voices"
folder, out = Path(sys.argv[1]), sys.argv[2]
count = len(list(folder.glob("*.jpg")))
end = count / 30
rows = [(int(r["picture"]) / 30, r["sound"], float(r["loud"]), float(r["from"])) for r in csv.DictReader((folder / "sounds.csv").open())]
inputs, parts, names = [], [], []
music = [r for r in rows if r[1].startswith("music_")]


def quieter(loud, at):
    """The music's loudness: it steps back while somebody speaks, as in the game."""
    spoken = []
    for start, name, _, _ in rows:
        if (VOICES / f"{name}.ogg").exists():
            seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(VOICES / f"{name}.ogg")], capture_output=True, text=True, check=True).stdout)
            spoken.append(f"between(t,{start - at:.2f},{start - at + seconds:.2f})")
    return f"'{loud}*if({'+'.join(spoken)},0.4,1)':eval=frame" if spoken else loud


def add(file, at, loud, start=0., seconds=None, loop=False):
    if not file.exists():
        return
    i = len(names) + 1
    inputs.extend((["-stream_loop", "-1"] if loop else []) + ["-ss", str(start)] + (["-t", str(seconds)] if seconds else []) + ["-i", str(file)])
    fade = f",afade=t=out:st={max(0, seconds - .4)}:d=0.4" if seconds else ""
    parts.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume={loud}{fade},adelay={int(at * 1000)}:all=1[a{i}]")
    names.append(f"[a{i}]")


add(SOUNDS / "crowd.ogg", 0, .35, 0, end, True)
for n, (at, name, loud, start) in enumerate(music):
    stop = music[n + 1][0] if n + 1 < len(music) else end
    add(SOUNDS / f"{name}.ogg", at, quieter(.45, at), start, stop - at, True)
for at, name, loud, _ in rows:
    if not name.startswith("music_"):
        add(next((f for f in (SOUNDS / f"{name}.ogg", VOICES / f"{name}.ogg") if f.exists()), SOUNDS.parent / f"Music/{name}.ogg"), at, loud)
graph = ";".join(parts) + f";{''.join(names)}amix=inputs={len(names)}:normalize=0,alimiter=limit=0.95[a]"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", str(folder / "%05d.jpg"), *inputs, "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
                "-t", str(end), "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
print(out, round(end, 1), "seconds")
