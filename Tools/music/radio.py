"""Makes the songs and small sounds of the car radio. Every note is our own, made here from plain waves with the instruments of make.py.

Usage: python Tools/music/radio.py [names]      Needs: pip install numpy, and ffmpeg
"""
import os
import sys
from multiprocessing import Pool

import numpy as np

import make
from make import SR, clap, dhol, fall, hat, kick, melody, pluck, soft, tone

make.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Game", "Assets", "Resources", "Radio")


class Track(make.Song):
    """A whole song that begins and ends, unlike the loops on the phone."""
    def __init__(self, bpm, bars):
        super().__init__(bpm, bars + 1)                  # one bar for the last sounds to ring out
        self.bars = bars

    def save(self, name):
        n = int(2.2 * self.beat * SR)
        self.x[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5
        super().save(name)


def scale_line(root, steps, line):
    """line: "degree:beats", where 0 is the root, 7 the root one octave higher, and - is silence."""
    out = []
    for item in line.split():
        d, b = item.split(":")
        out.append(item if d == "-" else f"{root + 12 * (int(d) // len(steps)) + steps[int(d) % len(steps)]}:{b}")
    return " ".join(out)


def pad(s, bar, notes, gain=.08, cutoff=950, beats=3.9):
    for i, n in enumerate(notes):
        s.put(tone(n, beats * s.beat, "saw", cutoff, .3, .08), bar * 4, gain, (-.6, 0, .6, .3)[i % 4])


def duff(open_=True):
    """A flat frame drum with a hard stick, for street beats."""
    n = int(.3 * SR)
    t = np.arange(n) / SR
    f, k = (150, .09) if open_ else (330, .03)
    return np.sin(2 * np.pi * (f * t + 1.6 * (1 - np.exp(-t * 60)))) * fall(n, k) + soft(make.rng.normal(size=n), 4200, "high") * fall(n, .012) * .7


def shaker():
    n = int(.09 * SR)
    return soft(make.rng.normal(size=n), 6000, "high") * np.sin(np.pi * np.arange(n) / n) ** 2 * .3


def sub(note, seconds):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    return np.tanh(1.8 * np.sin(2 * np.pi * (make.hz(note) * t + .5 * (1 - np.exp(-t * 30))))) * np.minimum(1, (n - np.arange(n)) / 2500)


def keys(note, seconds):
    """A soft electric piano."""
    n = int((seconds + .6) * SR)
    t = np.arange(n) / SR
    f = make.hz(note)
    x = np.sin(2 * np.pi * f * t + 1.3 * np.exp(-t * 5) * np.sin(2 * np.pi * 2 * f * t))
    return x * np.minimum(1, t / .006) * np.exp(-t / .9) * np.clip((seconds + .6 - t) / .5, 0, 1)


brass = lambda n, l: tone(n, l * .9, "saw", 2400, .025, .06)
flute = lambda n, l: tone(n, l * .95, "sine", 3000, .05)
lead = lambda n, l: tone(n, l * .85, "saw", 3400, .008, .09)
string = lambda n, l: pluck(n, max(l, .4), .9)
BHAIRAV, MINOR, MAJOR, PENTA, MIXO = (0, 1, 4, 5, 7, 8, 11), (0, 2, 3, 5, 7, 8, 10), (0, 2, 4, 5, 7, 9, 11), (0, 2, 4, 7, 9), (0, 2, 4, 5, 7, 9, 10)


def golden_mane():
    """Sheru's big entry: heavy drums, brass that calls and answers, 100 beats a minute."""
    s = Track(100, 40)
    a = scale_line(62, BHAIRAV, "0:.75 0:.25 2:1 4:1.5 3:.5 2:1 1:.5 0:.5 -:2 4:.75 4:.25 5:1 7:1.5 5:.5 4:1 3:.5 2:.5 0:1 -:1")
    b = scale_line(62, BHAIRAV, "7:1 7:.5 8:.5 7:1 5:1 4:1.5 5:.5 4:1 -:1 3:1 3:.5 4:.5 3:1 2:1 1:1 2:.5 1:.5 0:2")
    for bar in range(40):
        t, r = bar * 4, (38, 38, 43, 38, 39, 38, 45, 38)[bar % 8]
        full, quiet = bar >= 4, 24 <= bar < 28
        if not quiet:
            for k in (0, .75, 2, 2.75):
                s.put(kick(), t + k, .95)
            for k in (1, 3):
                s.put(clap(), t + k, .6)
        for k, low in ((0, 1), (.5, 0), (.75, 0), (1.5, 1), (2, 1), (2.5, 0), (3, 0), (3.25, 0), (3.5, 0), (3.75, 0)):
            s.put(duff(low), t + k, .42 if low else .3, -.3 if low else .35)
        if full:
            for k in np.arange(0, 4, .25):
                s.put(shaker(), t + k, .5 if k % 1 else .8, .4)
            for k, l in ((0, .7), (.75, .7), (2, .7), (2.75, 1.1)):
                s.put(tone(r, l * s.beat, "saw", 480), t + k, .5)
        pad(s, bar, (r + 24, r + 36), .1)
        if bar % 8 == 7:
            for i, k in enumerate(np.arange(2, 4, .25)):
                s.put(duff(True), t + k, .3 + .05 * i)
    for start in (4, 12, 28, 34):
        melody(s, a, brass, .34, -.1, start * 4)
        if start < 34:
            melody(s, a, string, .3, .3, start * 4 + 16)
    for start in (8, 16, 20, 32):
        melody(s, b, brass, .36, .1, start * 4)
    melody(s, a, flute, .3, 0, 24 * 4)
    melody(s, scale_line(38, BHAIRAV, "0:.5 0:.5 0:3"), brass, .6, 0, 160)
    s.save("golden_mane")


def crore_walk():
    """Slow and rich, with a deep bass, for driving past people who look, 78 beats a minute."""
    s = Track(78, 28)
    bass = ((33, 0, 1.4), (33, 1.75, .7), (36, 2.5, 1.3)), ((29, 0, 1.4), (29, 1.75, .7), (28, 2.5, 1.3))
    a = scale_line(69, MINOR, "4:.5 2:.5 0:1 -:.5 2:.5 3:.5 2:.5 1:1.5 0:.5 -:2 4:.5 5:.5 4:1 -:.5 2:.5 1:.5 2:.5 0:2 -:2")
    b = scale_line(69, MINOR, "7:1.5 6:.5 4:1 5:.5 4:.5 2:2 -:2 5:1.5 4:.5 2:1 3:.5 1:.5 0:3 -:1")
    for bar in range(28):
        t = bar * 4
        if bar >= 2 and not 16 <= bar < 18:
            for n, k, l in bass[bar // 2 % 2]:
                s.put(sub(n, l * s.beat), t + k, .55)
                s.put(kick(), t + k, .7)
            s.put(clap(), t + 2, .75)
            for k in (0, .5, 1, 1.5, 2, 2.5, 3, 3.25, 3.5, 3.75) if bar % 2 else np.arange(0, 4, .5):
                s.put(hat(.02), t + k, .45, .3)
            if bar % 4 == 3:
                for k in (3, 3.17, 3.33, 3.5, 3.67, 3.83):
                    s.put(hat(.015), t + k, .4, -.3)
        chord = (57, 60, 64, 67) if bar // 2 % 2 == 0 else (53, 57, 60, 64)
        for i, n in enumerate(chord):
            s.put(keys(n, 3 * s.beat), t + i * .03, .2, (-.4, .4, -.2, .2)[i])
        s.put(duff(False), t + 1.75, .2, -.5)
    for start in (4, 12, 20):
        melody(s, a, string, .42, .15, start * 4)
    for start in (8, 24):
        melody(s, b, flute, .3, -.1, start * 4)
    melody(s, a, flute, .22, 0, 64)
    s.save("crore_walk")


def toofan_drive():
    """Night racing: a running bass and a bright lead, 126 beats a minute."""
    s = Track(126, 48)
    roots = (40, 40, 36, 38)
    a = scale_line(76, MINOR, "0:.5 2:.5 4:1 3:.5 2:.5 1:1 0:.5 1:.5 2:1.5 -:1.5 0:.5 2:.5 4:1 5:.5 4:.5 2:1 3:.5 2:.5 1:1.5 -:1.5")
    b = scale_line(76, MINOR, "7:1.5 6:.5 4:2 5:1 4:.5 3:.5 4:2 2:1.5 3:.5 4:1 2:1 1:2 0:2")
    for bar in range(48):
        t, r = bar * 4, roots[bar // 2 % 4]
        quiet = 24 <= bar < 28
        for k in range(4):
            if not quiet and bar >= 2:
                s.put(kick(), t + k, .85)
            s.put(hat(.04), t + k + .5, .45, .2)
        if bar >= 4 and not quiet:
            for k in (1, 3):
                s.put(clap(), t + k, .5)
        for k in np.arange(0, 4, .5):
            s.put(tone(r + (12 if k % 1 else 0), .4 * s.beat, "saw", 500 + (700 if bar >= 12 else 200)), t + k, .38)
        for k, i in zip(np.arange(0, 4, .25), (0, 1, 2, 3, 1, 2, 3, 2) * 2):
            s.put(pluck((r + 24, r + 31, r + 36, r + 38)[i], .4, .6), t + k, .13, .6 if i % 2 else -.6)
        pad(s, bar, (r + 24, r + 27 if r == 40 else r + 28, r + 31), .06, 1300)
        if bar % 8 == 7:
            for k in np.arange(2, 4, .25):
                s.put(clap(), t + k, .1 + .1 * (k - 2))
    for start in (8, 16, 28, 40):
        melody(s, a, lead, .24, 0, start * 4)
    for start in (12, 20, 24, 32, 36):
        melody(s, b, flute if start == 24 else lead, .24, 0, start * 4)
    s.save("toofan_drive")


def moon_over_the_bay():
    """For the coast road at night: soft piano, a slow beat and a flute, 72 beats a minute."""
    s = Track(72, 24)
    chords = (50, 65, 69, 72, 76), (55, 65, 69, 71, 74), (48, 64, 67, 71, 74), (45, 64, 67, 69, 72)
    sea = soft(make.rng.normal(size=s.n), 700) * (.5 + .5 * np.sin(2 * np.pi * np.arange(s.n) / SR / 9)) ** 2
    s.put(sea, 0, .16)
    for bar in range(24):
        t = bar * 4
        r, *c = chords[bar % 4]
        for i, n in enumerate(c):
            s.put(keys(n, 2.6 * s.beat), t + .04 * i, .2, (-.5, .5, -.25, .25)[i])
            if bar % 2:
                s.put(keys(n, .8 * s.beat), t + 2.5 + .04 * i, .1, (.5, -.5, .25, -.25)[i])
        if bar >= 2:
            s.put(tone(r - 12, 1.6 * s.beat, "sine", 500), t, .5)
            s.put(tone(r - 12, 1.2 * s.beat, "sine", 500), t + 2.5, .4)
        if 4 <= bar < 22:
            s.put(kick(), t, .5)
            s.put(kick(), t + 2.33, .4)
            for k in (1, 3):
                s.put(soft(clap(), 2600), t + k, .5)
            for k in (0, .67, 1, 1.67, 2, 2.67, 3, 3.67):
                s.put(soft(hat(.02), 9000), t + k, .3, .3)
    a = scale_line(72, PENTA, "4:1.5 3:.5 2:1 1:1 2:3 -:1 1:1.5 2:.5 3:1 1:1 0:3 -:1")
    b = scale_line(72, PENTA, "5:2 4:1 3:1 4:3 -:1 3:1.5 4:.5 5:1 3:1 2:3 -:1")
    for start, line in ((4, a), (8, b), (12, a), (20, a)):
        melody(s, line, flute, .24, .1, start * 4)
    melody(s, b, string, .3, -.2, 64)
    s.save("moon_over_the_bay")


def coconut_breeze():
    """Sunny and lazy, with the chords on the off-beat, 86 beats a minute."""
    s = Track(86, 28)
    chords = (45, 61, 64, 69), (50, 62, 66, 69), (45, 61, 64, 69), (52, 59, 64, 68)
    for bar in range(28):
        t = bar * 4
        r, *c = chords[bar % 4]
        for k in (.5, 1.5, 2.5, 3.5):
            for i, n in enumerate(c):
                s.put(pluck(n, .32, .5), t + k + i * .012, .3, .35)
                s.put(tone(n, .16 * s.beat, "sine", 2200), t + k, .1, -.4)
        for k, d, l in ((0, 0, .9), (1, 0, .4), (1.5, 7, .4), (2, 12, .8), (3, 7, .8)):
            s.put(tone(r - 12 + d, l * s.beat, "sine", 700), t + k, .5)
        if bar >= 2:
            s.put(kick(), t + 2, .75)
            s.put(duff(False), t + 2, .35)
            for k in np.arange(0, 4, .5):
                s.put(shaker(), t + k + (.08 if k % 1 else 0), .9, .3)
            for k, low in ((.75, 0), (1.75, 0), (3.25, 0), (3.5, 1)):
                s.put(dhol(low), t + k, .25, -.4)
    a = scale_line(69, MAJOR, "4:1 4:.5 5:.5 4:1 2:1 1:.5 2:.5 3:1 2:2 4:1 4:.5 5:.5 6:1 5:1 4:1.5 3:.5 2:2")
    b = scale_line(69, MAJOR, "7:1.5 6:.5 5:1 4:1 5:1 4:.5 2:.5 4:2 3:1 3:.5 4:.5 5:1 3:1 2:1 1:1 0:2")
    marimba = lambda n, l: keys(n, l * .5)
    for start, line, how in ((4, a, flute), (8, b, marimba), (12, a, string), (16, b, flute), (20, a, marimba), (24, b, flute)):
        melody(s, line, how, .42 if how is marimba else .28, .1, start * 4)
    s.save("coconut_breeze")


def teenmaar_time():
    """The street dance beat of a wedding, three hits that roll, 144 beats a minute."""
    s = Track(144, 48)
    horn = lambda n, l: tone(n, l * .85, "saw", 2900, .02, .05)
    a = scale_line(67, MIXO, "4:.67 4:.33 5:.67 4:.33 3:.67 2:.33 3:1 4:.67 3:.33 2:.67 1:.33 0:2 2:.67 2:.33 3:.67 4:.33 6:.67 5:.33 4:1 3:.67 4:.33 2:.67 1:.33 0:2")
    b = scale_line(67, MIXO, "7:1 7:.67 8:.33 7:1 6:1 5:.67 6:.33 5:.67 4:.33 4:2 5:1 5:.67 6:.33 4:1 3:1 2:.67 3:.33 1:.67 2:.33 0:2")
    for bar in range(48):
        t, r = bar * 4, (43, 43, 41, 43, 48, 43, 41, 43)[bar % 8]
        drums = bar < 4 or 24 <= bar < 28
        for k in (0, 2):
            for d, low, g in ((0, 1, .8), (.67, 0, .5), (1, 0, .65), (1.33, 0, .45), (1.67, 1, .6)):
                s.put(duff(low), t + k + d, g * .75, -.35)
                s.put(dhol(low), t + k + d, g * .6, .35)
        if not drums:
            for k in range(4):
                s.put(kick(), t + k, .7)
                s.put(hat(.03), t + k + .67, .4, .2)
                s.put(tone(r, .3 * s.beat, "saw", 650), t + k + .67, .4)
            for k in (1, 3):
                s.put(clap(), t + k, .55)
        elif bar % 4 == 3:
            for k in np.arange(2, 4, .333):
                s.put(duff(False), t + k, .55)
        if bar % 4 == 3:
            s.put(clap(), t + 3.33, .5)
            s.put(clap(), t + 3.67, .6)
    for start in (4, 12, 20, 28, 36, 44):
        melody(s, a, horn if start % 8 else string, .34, 0, start * 4)
    for start in (8, 16, 32, 40):
        melody(s, b, horn, .34, 0, start * 4)
    s.save("teenmaar_time")


def biryani_bounce():
    """A silly party song with a hopping bass, 118 beats a minute."""
    s = Track(118, 40)
    toot = lambda n, l: tone(n, min(l, .3) * .9, "sine", 4200, .008)
    a = scale_line(72, MIXO, "0:.5 0:.25 2:.25 4:.5 2:.5 5:.5 4:.5 2:1 6:.5 5:.25 4:.25 3:.5 2:.5 1:.5 2:.5 0:1")
    b = scale_line(72, MIXO, "7:.5 -:.5 7:.5 6:.5 5:.5 6:.5 4:1 5:.5 -:.5 5:.5 4:.5 3:.5 1:.5 0:1")
    for bar in range(40):
        t, r = bar * 4, (36, 36, 41, 34)[bar // 2 % 4]
        quiet = 20 <= bar < 22
        if not quiet:
            for k in (0, 1, 2, 3):
                s.put(kick(), t + k, .8)
            for k in (.75, 1.5, 2.75, 3.5):
                s.put(clap(), t + k, .32, .2)
        for k, d in ((0, 0), (.5, 12), (1, 0), (1.75, 7), (2.25, 12), (3, 10), (3.5, 12)):
            s.put(tone(r + d, .35 * s.beat, "saw", 800), t + k, .45)
        for k, low in ((0, 1), (.5, 0), (.75, 0), (1.25, 0), (1.5, 1), (2.25, 0), (2.5, 1), (3, 0), (3.25, 0), (3.75, 0)):
            s.put(dhol(low), t + k, .4, -.3)
        for k in (.5, 1.5, 2.5, 3.5):
            for i, n in enumerate((r + 24, r + 28, r + 31)):
                s.put(pluck(n, .25, .8), t + k, .16, .5)
    for start in range(4, 40, 2):
        part = start // 4 % 3
        if 20 <= start < 22:
            continue
        melody(s, b if part == 2 else a, toot if part == 0 else string if part == 1 else brass, .3 if part != 1 else .5, .1, start * 4)
    s.save("biryani_bounce")


def small_sounds():
    """Turning the dial, the crow's caw before he speaks, and the sign of each station."""
    rng = make.rng
    n = int(.55 * SR)
    t = np.arange(n) / SR
    x = soft(soft(rng.normal(size=n), 5200), 500, "high") * (.5 + .5 * np.sin(2 * np.pi * (7 * t + 14 * t * t)) ** 2)
    x += .5 * np.sin(2 * np.pi * (500 * t + 2600 * t * t)) * np.exp(-((t - .28) / .12) ** 2)
    make.write("dial", (x * np.clip(t * 60, 0, 1) * np.clip((.55 - t) * 12, 0, 1) / np.abs(x).max() * .5)[:, None])

    def caw(seconds, low):
        m = int(seconds * SR)
        u = np.arange(m) / SR
        f = low * (1 + .28 * np.sin(np.pi * np.clip(u / seconds, 0, 1)) - .12 * u / seconds)
        ph = np.cumsum(f * (1 + .05 * rng.normal(size=m))) / SR
        buzz = 2 * (ph % 1) - 1
        body = sum(soft(soft(buzz, hi), lo, "high") * g for lo, hi, g in ((900, 1500, 1), (1900, 2800, .8)))
        rasp = .55 + .45 * np.sin(2 * np.pi * 62 * u)
        return body * rasp * np.clip(u * 45, 0, 1) * np.clip((seconds - u) * 16, 0, 1)
    x = np.zeros(int(.95 * SR))
    for at, l, f in ((0, .34, 430), (.42, .46, 390)):
        c = caw(l, f)
        x[int(at * SR):int(at * SR) + len(c)] += c
    make.write("caw", (x / np.abs(x).max() * .8)[:, None])
    for name, line, how in (("sign_lion", "62:.4 66:.4 69:.4 74:1.4", brass), ("sign_coast", "76:.5 74:.5 71:.5 67:1.5", keys), ("sign_dhol", "67:.33 67:.33 71:.33 74:1.4", string)):
        s = make.Song(120, 1)
        melody(s, line, how, .5)
        if name == "sign_dhol":
            for k in (0, .33, .67, 1):
                s.put(duff(k in (0, 1)), k, .6)
        s.save(name)


SONGS = golden_mane, crore_walk, toofan_drive, moon_over_the_bay, coconut_breeze, teenmaar_time, biryani_bounce, small_sounds


def run(i):
    make.rng = np.random.default_rng(20 + i)
    SONGS[i]()


if __name__ == "__main__":
    wanted = [i for i, f in enumerate(SONGS) if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]
    with Pool() as pool:
        pool.map(run, wanted, 1)
