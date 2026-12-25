"""Makes a video with sound from the pictures of the game's -auctiontest (Game/Assets/Scripts/Auction/AuctionTest.cs).

Usage: python Tools/auction_video.py FOLDER OUT.mp4
"""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOUNDS = ROOT / "Game/Assets/Resources/Auction"
folder, out = Path(sys.argv[1]), sys.argv[2]
count = len(list(folder.glob("*.jpg")))
end = count / 30
rows = [(int(r["picture"]) / 30, r["sound"], float(r["loud"]), float(r["from"])) for r in csv.DictReader((folder / "sounds.csv").open())]
inputs, parts, names = [], [], []
music = [r for r in rows if r[1].startswith("music_")]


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
    add(SOUNDS / f"{name}.ogg", at, .45, start, stop - at, True)
for at, name, loud, _ in rows:
    if not name.startswith("music_"):
        add(SOUNDS / f"{name}.ogg" if (SOUNDS / f"{name}.ogg").exists() else SOUNDS.parent / f"Music/{name}.ogg", at, loud)
graph = ";".join(parts) + f";{''.join(names)}amix=inputs={len(names)}:normalize=0,alimiter=limit=0.95[a]"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", str(folder / "%05d.jpg"), *inputs, "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
                "-t", str(end), "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
print(out, round(end, 1), "seconds")
