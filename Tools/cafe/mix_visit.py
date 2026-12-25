"""Conform the recorded event log to the original café stems. No generated dialogue."""
import csv
from pathlib import Path
import subprocess
import sys
import wave
import numpy as np

root = Path(__file__).resolve().parents[2]
audio = root / "Game/Assets/Resources/Cafe/Foley"
take = Path(sys.argv[1])
voices = Path(sys.argv[2]) if len(sys.argv)>2 else root / "Incoming/Voices"
rows = list(csv.DictReader((take/"timeline.csv").open(encoding="utf-8-sig")))
rate = 48000
duration = int(rows[-1]["frame"])/24
samples = round(duration*rate)
bed = np.zeros((samples, 2), np.float32)
dialogue = np.zeros_like(bed)
gain = np.ones(samples, np.float32)
def seconds(row):
    return int(row["frame"])/24

def cue(key):
    return next((seconds(r) for r in rows if key in (r["phase"],r["cue"],r["shot"])), duration)

def apply(when, stem, volume, length=None, offset=0, spoken=False, fade=.06):
    start = round(when*rate)
    n = max(0,min(samples-start, round((length or duration)*rate)))
    if not n or start<0:return
    file = voices/(stem+".wav") if spoken else audio/(stem+".ogg")
    if not file.exists():return
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(file),"-ar",str(rate),"-ac","2","-f","f32le","-"])
    clip = np.frombuffer(raw, dtype="<f4").reshape(-1,2)
    if not len(clip):return
    if length and not spoken:
        clip = np.tile(clip,(1+int((n+offset*rate)/len(clip)),1))
    clip = clip[round(offset*rate):][:n].copy()
    n = len(clip)
    if not n:return
    w = min(round(rate*fade),n//2)
    if w:
        ramp = np.linspace(0,1,w,dtype="f")[:,None]
        clip[:w]*=ramp
        clip[-w:]*=ramp[::-1]
    level = min(volume/max(.0001,np.sqrt(np.mean(clip**2))), .93/max(.0001,np.max(abs(clip))))
    if spoken:
        lo,hi=max(0,start-7200), min(samples,start+n+19200)
        gain[lo:hi] = np.minimum(gain[lo:hi],np.interp(np.arange(lo,hi),[lo,start,start+n,hi],[1,.41,.41,1]))
    (dialogue if spoken else bed)[start:start+n] += clip*level

outside,tip,meal = cue("0"),cue("host_013"),cue("meal")
apply(0,"room",.018,outside,fade=.6)
apply(outside,"crowd",.025,duration-outside,fade=.9)
# Keep the musical accent on payment even when a different order shortens the meal.
join = max(1,tip-4)
apply(0,"score",.054,min(60,join+1),fade=1)
if join>59:apply(58,"score",.037,join-56,29,fade=1.8)
apply(join,"score",.086,min(22,duration-join),65.5,fade=1.1)
apply(join+20,"score",.049,duration-join-20,85.5,fade=2)
for t in [cue("welcome")-1.4,cue("host_006"),cue("host_010")-4.6,outside-6]:
    apply(t,"steps",.032)
for i in range(10):
    apply(cue("menu")+1+i*.458,"confirm",.029,.18,fade=.018)
apply(cue("chef_002")-.35,"cook",.057,5.7,fade=.32)
apply(cue("host_010")-.62,"cup",.076)
for i in range(3):
    apply(meal+2.03+i*2.625,"cup",.042)
apply(cue("bill"),"confirm",.034)
apply(tip-.17,"confirm",.085)
apply(outside-3.8,"door",.076)
apply(outside-.14,"drift",.11)
for j in [4,6,8,10,13,15]:
    apply(cue(str(j))-.28,"click",.044)
for r,nxt in zip(rows,rows[1:]):
    if r["cue"]:
        apply(seconds(r),r["cue"],.16,seconds(nxt)-seconds(r),spoken=True,fade=.016)
bed[-rate*2:]*=np.linspace(1,0,rate*2,dtype="f")[:,None]
master = bed*gain[:,None]+dialogue
peak=np.abs(master).max()
with wave.open(str(take/"mix.wav"),"wb") as out:
    out.setparams((2,2,rate,0,"NONE",""))
    out.writeframes((master*(30200/max(peak,.74))).astype("<i2").tobytes())
print("seconds",duration,"payment",tip,"street",outside,"peak",peak)
