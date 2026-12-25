"""Makes the sounds and the music of the auction house from nothing but numbers, so nobody else owns any of it.

Usage: python Tools/auction_sounds.py [name ...]      writes Game/Assets/Resources/Auction/NAME.ogg (needs numpy, scipy and ffmpeg)
"""
import os
import subprocess
import sys

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Game", "Assets", "Resources", "Auction")
R = 44100
rng = np.random.default_rng(7)
t_ = lambda s: np.arange(int(s * R)) / R


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=R, output="sos"), x)


def low(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=R, output="sos"), x)


def high(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=R, output="sos"), x)


def hall(x, seconds=1.7, wet=.3, bright=5200):
    """The room: two different echoes for the two ears."""
    n = t_(seconds)
    ears = []
    for _ in range(2):
        tail = rng.standard_normal(len(n)) * np.exp(-n * 6.9 / seconds)
        tail[:int(.012 * R)] = 0
        for _ in range(9):                                  # first walls
            tail[int(rng.uniform(.012, .075) * R)] += rng.choice([-1, 1]) * 9
        tail = low(tail, bright)
        ears.append(tail / np.sqrt((tail ** 2).sum()))
    x = np.atleast_2d(x)
    x = np.vstack([x, x]) if len(x) == 1 else x
    dry = np.pad(x, ((0, 0), (0, len(n) - 1)))
    return dry * (1 - wet * .5) + np.stack([fftconvolve(x[i], ears[i]) for i in range(2)]) * wet * 1.6


def add(track, sound, at, pan=0., gain=1.):
    i = int(at * R)
    n = min(len(sound), track.shape[1] - i)
    if n > 0 and i >= 0:
        track[0, i:i + n] += sound[:n] * gain * np.cos((pan + 1) * np.pi / 4) * 1.41
        track[1, i:i + n] += sound[:n] * gain * np.sin((pan + 1) * np.pi / 4) * 1.41


def loop(x, seconds, fade):
    """Cuts a piece that goes round without a click: the end fades into what came before the start."""
    n, f = int(seconds * R), int(fade * R)
    y = x[:, f:f + n].copy()
    u = np.linspace(0, 1, f)
    y[:, -f:] = y[:, -f:] * np.sqrt(1 - u) + x[:, :f] * np.sqrt(u)
    return y


# ------------------------------------------------------------ people

VOWELS = [(730, 1090, 2440), (530, 1840, 2480), (270, 2290, 3010), (570, 840, 2410), (300, 870, 2240), (660, 1720, 2410), (490, 1350, 1690)]


def ring(x, f, wide):
    r = np.exp(-np.pi * wide / R)
    return lfilter([1 - r], [1, -2 * r * np.cos(2 * np.pi * f / R), r * r], x)


def voice(seconds, pitch, tract):
    """Somebody talking, without words: throat pulses through a changing mouth."""
    out = np.zeros(int(seconds * R))
    at = rng.uniform(0, .4)
    while at < seconds - .5:
        for _ in range(rng.integers(3, 11)):                # one phrase
            d = rng.uniform(.1, .24)
            n = t_(d)
            f = pitch * (1 + .14 * rng.standard_normal() + .1 * np.sin(n * 9 + rng.uniform(0, 6)))
            pulse = ((np.cumsum(f) / R) % 1)
            src = (np.where(pulse < .6, np.sin(np.pi * pulse / .6) ** 2, 0) - .3) + rng.standard_normal(len(n)) * .08
            src = np.diff(src, prepend=0) * 6
            m = VOWELS[rng.integers(len(VOWELS))]
            y = sum(ring(src, q * tract, 90 + 50 * k) * (1, .7, .35)[k] for k, q in enumerate(m))
            y *= np.sin(np.pi * np.linspace(0, 1, len(n))) ** .6 * rng.uniform(.5, 1)
            if rng.random() < .35:                          # an s or sh in front
                s = band(rng.standard_normal(int(.07 * R)), 3000, 7500) * np.hanning(int(.07 * R)) * .1
                i = int(at * R)
                out[i:i + len(s)] += s[:len(out[i:i + len(s)])]
            i = int(at * R)
            out[i:i + len(y)] += y[:len(out[i:i + len(y)])]
            at += d * rng.uniform(.8, 1.15)
            if at > seconds - .5:
                break
        at += rng.uniform(.3, 1.8)
    return out / (np.abs(out).max() + 1e-9)


def crowd():
    x = np.zeros((2, int(14 * R)))
    for _ in range(34):
        man = rng.random() < .6
        v = voice(14, rng.uniform(95, 150) if man else rng.uniform(175, 240), 1 if man else 1.15)
        far = rng.uniform(.25, 1)
        add(x, low(v, 900 + 2600 * far), 0, rng.uniform(-.9, .9), far)
    return loop(hall(x, 1.9, .5, 3000), 11, 1.5), .3


def clap():
    n = t_(.05)
    f = rng.uniform(800, 2300)
    y = band(rng.standard_normal(len(n)), f * .7, min(f * 1.7, 9000)) * np.exp(-n * rng.uniform(110, 220))
    y += .35 * high(rng.standard_normal(len(n)), 3000) * np.exp(-n * 600)
    return y / np.abs(y).max()


def applause(seconds=9, people=70, start=.5, stop=3.2, whistles=True):
    x = np.zeros((2, int(seconds * R)))
    for _ in range(people):
        at, end, rate = rng.uniform(0, start), seconds - rng.uniform(.2, stop), rng.uniform(3.2, 5.4)
        mine, pan, far = clap(), rng.uniform(-.9, .9), rng.uniform(.25, 1)
        while at < end:
            add(x, mine, at, pan, far * rng.uniform(.7, 1) * min(1, (end - at) * 1.2))
            at += 1 / rate * rng.uniform(.9, 1.1)
    if whistles:
        for at in (1.1, 2.9):
            n = t_(.55)
            f = 1900 + 900 * np.sin(np.pi * np.linspace(0, 1, len(n))) ** 2
            add(x, np.sin(2 * np.pi * np.cumsum(f) / R) * np.hanning(len(n)), at, rng.uniform(-.6, .6), .5)
        for _ in range(9):
            n = t_(.8)
            f = rng.uniform(180, 330) * (1 + .3 * np.sin(np.pi * np.linspace(0, 1, len(n))))
            src = np.sign(np.sin(2 * np.pi * np.cumsum(f) / R)) + rng.standard_normal(len(n)) * .2
            y = ring(src, 420, 110) + .5 * ring(src, 900, 120)              # "wooo"
            add(x, y / np.abs(y).max() * np.hanning(len(n)), rng.uniform(.3, 3.5), rng.uniform(-.8, .8), .45)
    return hall(x, 1.8, .33), .8


def gasp():
    x = np.zeros((2, int(1.6 * R)))
    for _ in range(46):
        d = rng.uniform(.28, .5)
        n = np.linspace(0, 1, int(d * R))
        src = rng.standard_normal(len(n))
        k = rng.uniform(.9, 1.25)
        y = ring(src, 900 * k, 160) + .8 * ring(src, 1750 * k, 220) + .5 * ring(src, 3100 * k, 350)
        y *= n ** .7 * np.exp(-((n - .55) / .3) ** 2)
        if rng.random() < .3:                               # some of them with voice
            f = rng.uniform(230, 420) * (1 + .35 * n)
            v = np.sin(2 * np.pi * np.cumsum(f) / R) + .4 * np.sin(4 * np.pi * np.cumsum(f) / R)
            y = y / np.abs(y).max() + .35 * v * np.exp(-((n - .5) / .25) ** 2)
        add(x, y / np.abs(y).max(), rng.beta(1.5, 3) * .35, rng.uniform(-.9, .9), rng.uniform(.3, 1))
    return hall(x, 1.6, .4), .85


# ------------------------------------------------------------ things

def modes(seconds, parts):
    n = t_(seconds)
    return sum(a * np.sin(2 * np.pi * f * n) * np.exp(-n * d) for f, a, d in parts)


def gavel():
    x = np.zeros((2, int(1.2 * R)))
    for at, loud in ((0, 1), (.16, .28), (.25, .1)):
        k = modes(.4, [(236, 1, 26), (418, .9, 34), (842, .8, 48), (1530, .5, 70), (2670, .3, 110)]) + rng.standard_normal(int(.4 * R)) * np.exp(-t_(.4) * 700) * .8
        add(x, k, at, 0, loud)
    return hall(x, 2.1, .38), .95


def heart():
    x = np.zeros((2, int(1.3 * R)))
    for at, loud in ((.02, 1), (.32, .7)):
        n = t_(.35)
        add(x, np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-n * 30)) / R) * np.exp(-n * 13) * np.minimum(1, n * 300), at, 0, loud)
    return np.tanh(x * 1.6), .95


def boom():
    n = t_(4)
    y = np.sin(2 * np.pi * np.cumsum(29 + 46 * np.exp(-n * 4)) / R) * np.exp(-n * 1.3) + low(rng.standard_normal(len(n)), 170) * np.exp(-n * 5) * 3
    return np.tanh(hall(y, 2.6, .35, 1500) * 1.3), .95


def whoosh():
    d = 1.5
    u = np.linspace(0, 1, int(d * R))
    src, y = rng.standard_normal(len(u)), np.zeros(len(u))
    for f in np.geomspace(200, 6000, 14):
        y += band(src, f * .8, f * 1.25) * np.exp(-((np.log(f) - np.log(260 + 4200 * np.sin(np.pi * u ** 1.3) ** 2)) / .55) ** 2)
    x = y * np.sin(np.pi * u ** 1.4) ** 2
    return hall(np.stack([x * np.linspace(1, .4, len(u)), x * np.linspace(.4, 1, len(u))]), 1.2, .3), .6


def shutter():
    x = np.zeros((2, int(.5 * R)))
    for at, f in ((0, 3400), (.035, 2300), (.11, 2900)):
        n = t_(.03)
        add(x, band(rng.standard_normal(len(n)), f * .6, f * 1.6) * np.exp(-n * 260), at)
    return hall(x, .7, .2), .5


def curtain():
    u = np.linspace(0, 1, int(3 * R))
    y = band(rng.standard_normal(len(u)), 350, 2600) * (.6 + .4 * low(rng.standard_normal(len(u)), 9) * 40) * np.sin(np.pi * u) ** .7
    x = np.zeros((2, len(u)))
    add(x, y / np.abs(y).max(), 0)
    for at in np.arange(.15, 2.6, .075):                    # the rings on the rail
        add(x, modes(.12, [(2900 * rng.uniform(.9, 1.1), 1, 60), (4700, .6, 80)]), at + rng.uniform(0, .03), rng.uniform(-.7, .7), .16)
    return hall(x, 1.5, .3), .45


def doors():
    x = np.zeros((2, int(2.6 * R)))
    add(x, modes(.6, [(92, 1, 9), (167, .8, 13), (310, .5, 20), (700, .25, 40)]) + low(rng.standard_normal(int(.6 * R)), 900) * np.exp(-t_(.6) * 30), 0)
    u = np.linspace(0, 1, int(2 * R))
    creak = np.sign(np.sin(2 * np.pi * np.cumsum(38 + 34 * np.sin(np.pi * u) + 6 * np.sin(u * 40)) / R))
    creak = (ring(creak, 640, 60) + .6 * ring(creak, 1240, 90)) * np.sin(np.pi * u) ** 1.5
    add(x, creak / np.abs(creak).max(), .1, 0, .16)
    add(x, low(rng.standard_normal(len(u)), 400) * np.sin(np.pi * u), .1, 0, .5)
    return hall(x, 2.2, .4), .85


def shine():
    x = np.zeros((2, int(2.5 * R)))
    for k, f in enumerate((1318.5, 1661.2, 1975.5, 2637, 3322.4, 3951)):
        add(x, modes(1.8, [(f, 1, 3), (f * 2.76, .3, 7), (f * 5.4, .1, 14)]), .05 * k, -.6 + .24 * k, .5)
    return hall(x, 2.2, .5, 9000), .4


# ------------------------------------------------------------ music

NOTE = {n: i for i, n in enumerate(("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"))}
hz = lambda name: 440 * 2 ** ((NOTE[name[:-1]] + 12 * (int(name[-1]) + 1) - 69) / 12)


def shape(n, a, r, s=1.):
    e = np.minimum(1, n / a) * s
    return e * np.minimum(1, np.maximum(0, (n[-1] - n) / r))


def strings(f, d, bright=1400, a=.35, r=.6):
    n = t_(d + r)
    y = 0
    for c in (-9, -4, 0, 5, 10):
        p = np.cumsum(f * 2 ** (c / 1200) * (1 + .0025 * np.sin(2 * np.pi * 5.2 * n + c))) / R
        y = y + 2 * ((p + rng.random()) % 1) - 1
    return low(y / 5, bright) * shape(n, a, r)


def brass(f, d):
    n = t_(d + .5)
    y = sum(np.sin(2 * np.pi * f * k * n + .3 * k) / k ** (1.1 + 1.3 * np.exp(-n * 5) + .4 * n / d) for k in range(1, 14))
    return np.tanh(y * .9) * shape(n, .06, .5) * (.75 + .25 * np.exp(-n * 3))


def choir(f, d):
    n = t_(d + 1)
    src = sum(2 * ((np.cumsum(f * 2 ** (c / 1200) * (1 + .004 * np.sin(2 * np.pi * (4.7 + c / 30) * n + c))) / R + rng.random()) % 1) - 1 for c in (-13, -6, 2, 8, 14))
    y = ring(src, 640, 90) + .6 * ring(src, 1050, 110) + .25 * ring(src, 2600, 180)
    return y / np.abs(y).max() * shape(n, .7, 1)


def pluck(f, d=1.2, soft=.5):
    """A string that is plucked, between a veena and a harp."""
    n = int(R / f)
    line = low(rng.uniform(-1, 1, n), 7000 * soft + 1500, 1)
    x = np.zeros(int(d * R))
    x[:n] = line
    y = lfilter([1], np.concatenate([[1], np.zeros(n - 1), [-.498, -.498]]), x)
    return y / (np.abs(y).max() + 1e-9) * np.minimum(1, (d - t_(d)) * 8)


def drum(kind):
    n = t_(.7)
    if kind == "dha":
        return np.sin(2 * np.pi * np.cumsum(62 + 60 * np.exp(-n * 22)) / R) * np.exp(-n * 6.5) + .3 * band(rng.standard_normal(len(n)), 300, 1500) * np.exp(-n * 70)
    if kind == "na":
        return modes(.7, [(392, 1, 20), (588, .6, 28), (1180, .4, 45)]) * .7 + .25 * high(rng.standard_normal(len(n)), 2500) * np.exp(-n * 200)
    return high(rng.standard_normal(len(n)), 6500) * np.exp(-n * 75) * .35


def bidding():
    """Quiet and tense, 92 beats a minute, goes round."""
    beat = 60 / 92
    bars = 8
    total = bars * 4 * beat
    x, dry = np.zeros((2, int((total + 4) * R))), np.zeros((2, int((total + 4) * R)))
    for bar, (bass, chord) in enumerate([("D2", "D4 F4 A4"), ("D2", "D4 F4 A4"), ("Bb1", "D4 F4 Bb4"), ("A1", "Db4 E4 A4")] * 2):
        at = bar * 4 * beat
        add(x, strings(hz(bass), 4 * beat, 420, .2, .5), at, -.2, .5)
        for i, c in enumerate(chord.split()):
            add(x, strings(hz(c), 4 * beat, 900, .9, .9), at, -.5 + .5 * i, .1)
        line = chord.split()
        for i, s in enumerate((0, 1.5, 2, 3, 3.5)):
            add(x, pluck(hz(line[(i + bar) % 3]) * (2 if i == 3 else 1), 1.1, .35), at + s * beat, .4 - .2 * i, .34)
        for s in (0, 2.5):
            add(dry, drum("dha"), at + s * beat, 0, .5)
        for s in (1, 2, 3, 3.75):
            add(dry, drum("na"), at + s * beat, .25, .16)
        for s in np.arange(0, 4, .5):
            add(dry, drum("tick"), at + s * beat, -.3, .22 if s % 1 else .34)
    y = hall(x, 2.2, .4)[:, :x.shape[1]] + hall(dry, 1.1, .16)[:, :x.shape[1]]
    n = int(total * R)
    y[:, :y.shape[1] - n] += y[:, n:]                       # what still rings at the end belongs to the start
    return y[:, :n], .5


def aura():
    """Silence, one low note, then the king's theme. 24 seconds, the hit is at 3.2."""
    x, dry = np.zeros((2, int(27 * R))), np.zeros((2, int(27 * R)))
    add(x, strings(hz("D1"), 3.2, 240, 2.6, .1), 0, 0, .7)
    add(x, strings(hz("D5"), 3.1, 5000, 2.9, .06), 0, .2, .07), add(x, strings(hz("Eb5"), 3.1, 5000, 2.9, .06), 0, -.2, .05)
    beat = 60 / 76
    theme = [("D3", 0, 1.5), ("F3", 1.5, .5), ("A3", 2, 2), ("Bb3", 4, 1.5), ("A3", 5.5, .5), ("F3", 6, 1), ("E3", 7, 1), ("D3", 8, 1.5), ("F3", 9.5, .5), ("D4", 10, 2), ("Db4", 12, 1.5), ("A3", 13.5, .5), ("D4", 14, 4)]
    for name, s, d in theme:
        add(x, brass(hz(name), d * beat * .95), 3.2 + s * beat, -.15, .42), add(x, brass(hz(name) / 2, d * beat * .95), 3.2 + s * beat, .15, .4)
    for bar, (bass, chord) in enumerate([("D1", "D3 A3 D4 F4"), ("Bb1", "Bb2 F3 D4 F4"), ("D1", "D3 A3 D4 F4"), ("A1", "A2 E3 Db4 E4"), ("D1", "D3 A3 D4 A4")]):
        at, d = 3.2 + (bar * 4 if bar < 4 else 14) * beat, (4 if bar < 3 else 2 if bar == 3 else 5) * beat
        add(x, strings(hz(bass) * 2, d, 500, .05, .5), at, 0, .55)
        for i, c in enumerate(chord.split()):
            add(x, choir(hz(c), d), at, -.7 + .45 * i, .2), add(x, strings(hz(c) * 2, d, 2600, .3, .6), at, .7 - .45 * i, .1)
    for s in range(0, 15):
        loud = 1 if s % 4 == 0 else .5
        add(dry, drum("dha"), 3.2 + s * beat, 0, loud)
        if s % 4 == 3:
            for k in (.5, .75):
                add(dry, drum("dha"), 3.2 + (s + k) * beat, .1, .45)
        for k in (.5,) if s % 2 else (.5, .75):
            add(dry, drum("na"), 3.2 + (s + k) * beat, .3, .22)
        add(dry, drum("tick"), 3.2 + (s + .5) * beat, -.3, .4)
    y = hall(x, 2.8, .45)[:, :x.shape[1]] + hall(dry, 1.8, .3)[:, :x.shape[1]]
    b, _ = boom()
    y[:, int(3.2 * R):int(3.2 * R) + b.shape[1]] += b[:, :y.shape[1] - int(3.2 * R)] * .8
    y = np.tanh(y * .8)
    y[:, -int(3 * R):] *= np.linspace(1, 0, int(3 * R)) ** 1.5
    return y[:, :int(24 * R)] * np.minimum(1, (24 - t_(24)) * 1.5), .8


SOUNDS = {"crowd": crowd, "applause": applause, "clapping": lambda: applause(5, 34, .4, 2.2, False), "gasp": gasp, "gavel": gavel, "heart": heart, "boom": boom, "whoosh": whoosh,
          "shutter": shutter, "curtain": curtain, "doors": doors, "shine": shine, "music_bidding": bidding, "music_aura": aura}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or SOUNDS:
        x, loud = SOUNDS[name]()
        x = high(x, 25)
        x = x / np.abs(x).max() * loud
        pcm = (x.T * 32767).astype("<i2").tobytes()
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(R), "-ac", "2", "-i", "-", "-c:a", "libvorbis", "-q:a", "5" if "music" in name or name == "crowd" else "4", f"{OUT}/{name}.ogg"], input=pcm, check=True)
        print(f"{name}: {x.shape[1] / R:.1f} s, average {20 * np.log10(np.sqrt((x ** 2).mean())):.0f} dB, {os.path.getsize(f'{OUT}/{name}.ogg') // 1024} KB")


if __name__ == "__main__":
    main()
