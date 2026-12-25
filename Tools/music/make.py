"""Makes the three looping songs on Sheru's phone and the small "ding". All notes are original and made here from plain waves.

Usage: python Tools/music/make.py      Needs: pip install numpy, and ffmpeg
"""
import os
import subprocess
import sys

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Game", "Assets", "Resources", "Music")
rng = np.random.default_rng(7)


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def fall(n, seconds):
    return np.exp(-np.arange(n) / SR / seconds)


def soft(x, cutoff, kind="low"):
    f = np.fft.rfft(x)
    w = np.fft.rfftfreq(len(x), 1 / SR)
    low = 1 / np.sqrt(1 + (w / cutoff) ** 6)
    return np.fft.irfft(f * (low if kind == "low" else 1 - low), len(x))


def kick():
    n = int(.4 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (48 * t + 6.5 * (1 - np.exp(-t * 32)))) * fall(n, .13)


def clap():
    n = int(.3 * SR)
    e = sum(np.where(np.arange(n) >= int(d * SR), np.exp(-(np.arange(n) / SR - d) / k), 0) for d, k in ((0, .008), (.012, .008), (.024, .07)))
    return soft(soft(rng.normal(size=n), 5200), 900, "high") * e * .55


def hat(k=.03):
    n = int(.16 * SR)
    return soft(rng.normal(size=n), 7500, "high") * fall(n, k) * .4


def dhol(low=True):
    n = int(.35 * SR)
    t = np.arange(n) / SR
    f, bend, k = (82, 2.2, .12) if low else (235, 1.1, .05)
    skin = np.sin(2 * np.pi * (f * t + bend * (1 - np.exp(-t * 40)))) * fall(n, k)
    return skin * .9 + soft(rng.normal(size=n), 3000) * fall(n, .006) * .5


def pluck(note, seconds, bright=.5):
    """A string, close to a small tumbi or sitar."""
    n, p = int(seconds * SR), int(SR / hz(note))
    ring = soft(rng.uniform(-1, 1, max(p, 64)), 2500 + 7000 * bright)[:p]
    out = np.empty(n)
    keep = .994 if note < 76 else .99
    for i in range(0, n, p):
        m = min(p, n - i)
        out[i:i + m] = ring[:m]
        ring = keep * .5 * (ring + np.roll(ring, 1))
    return out * np.minimum(1, (n - np.arange(n)) / 900)


def tone(note, seconds, kind, cutoff, attack=.01, wide=0):
    n = int((seconds + .12) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for d in ((-wide, 0, wide) if wide else (0,)):
        ph = hz(note + d) * t + .02 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t * 3 - .5, 0, 1)
        x += 2 * (ph % 1) - 1 if kind == "saw" else np.sin(2 * np.pi * ph) + .35 * np.sin(4 * np.pi * ph) + .15 * np.sin(6 * np.pi * ph)
    e = np.minimum(1, t / attack) * np.clip((seconds + .1 - t) / .1, 0, 1)
    return soft(x, cutoff) * e / (3 if wide else 1)


class Song:
    def __init__(self, bpm, bars):
        self.beat = 60 / bpm
        self.n = int(round(bars * 4 * self.beat * SR))
        self.x = np.zeros((self.n, 2))

    def put(self, sound, beat, gain=1.0, side=0.0):
        """Sound that runs past the end comes back at the start, so the loop has no gap."""
        at = (int(beat * self.beat * SR) + np.arange(len(sound))) % self.n
        self.x[at, 0] += sound * gain * (1 - max(0, side))
        self.x[at, 1] += sound * gain * (1 + min(0, side))

    def save(self, name):
        wet = np.zeros_like(self.x)
        for d, g in ((.031, .22), (.047, .18), (.071, .14), (self.beat * .75, .16), (self.beat * 1.5, .07)):
            wet += np.roll(self.x[:, ::-1], int(d * SR), 0) * g
        x = np.tanh((self.x + wet) * .9)
        write(name, x / np.abs(x).max() * .85)


def write(name, x):
    os.makedirs(OUT, exist_ok=True)
    raw = (x * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", str(x.shape[1]), "-i", "-", "-c:a", "libvorbis", "-q:a", "4",
                    os.path.join(OUT, name + ".ogg")], input=raw, check=True)
    print(name, round(len(x) / SR, 2), "s")


def melody(song, line, make, gain, side=0, start=0):
    """line: "note:beats note:beats", with - for silence."""
    at = start
    for item in line.split():
        n, b = item.split(":")
        b = float(b)
        if n != "-":
            song.put(make(int(n), b * song.beat), at, gain, side)
        at += b


def king():
    """Slow and proud, 92 beats a minute, D minor with the flat second."""
    s = Song(92, 16)
    roots = [38, 38, 34, 36, 38, 38, 39, 38] * 2
    for bar, r in enumerate(roots):
        b = bar * 4
        for k in (0, 1.75, 2.5):
            s.put(kick(), b + k, .95)
        for k in (1, 3):
            s.put(clap(), b + k, .6)
        for k in np.arange(0, 4, .5):
            s.put(hat(), b + k + (.06 if k % 1 else 0), .35, .3)
        for k, low in ((0, 1), (.75, 0), (1.5, 0), (2, 1), (2.75, 0), (3.25, 0), (3.5, 0)):
            s.put(dhol(low), b + k, .5 if low else .4, -.25)
        for k, l in ((0, 1.5), (1.75, .5), (2.5, 1.25)):
            s.put(tone(r, l * s.beat, "saw", 420), b + k, .5)
        for i, c in enumerate((r + 24, r + 31, r + 36)):
            s.put(tone(c, 3.8 * s.beat, "saw", 1100, .25, .07), b, .09, (-.5, 0, .5)[i])
    brass = lambda n, l: tone(n, l * .92, "saw", 2300, .03, .06)
    tune = "62:1.5 63:.5 65:1 62:1 60:1.5 62:.5 -:2 65:1.5 67:.5 68:1 67:1 65:.5 63:.5 62:1 -:2 "
    melody(s, tune + "62:1.5 63:.5 65:1 67:1 70:1.5 69:.5 67:2 68:1 67:1 65:1 63:1 62:3 -:1", brass, .34, 0, 0)
    melody(s, tune + "74:1.5 72:.5 70:1 68:1 67:1.5 65:.5 67:2 68:1 67:1 65:1 63:1 62:3 -:1", brass, .34, 0, 32)
    s.save("king_of_the_coast")


def beach():
    """Light and open, 112 beats a minute, G major."""
    s = Song(112, 16)
    chords = [(43, 71, 74, 79), (40, 71, 76, 79), (36, 72, 76, 79), (38, 69, 74, 78)] * 4
    for bar, (r, *c) in enumerate(chords):
        b = bar * 4
        for k in range(4):
            s.put(kick(), b + k, .7)
            s.put(hat(.06), b + k + .5, .4, .25)
        for k in (1, 3):
            s.put(clap(), b + k, .4)
        for k in (0, .75, 1.5, 2.5, 3):
            s.put(tone(r, .45 * s.beat, "sine", 900), b + k, .5)
        for k, i in zip(np.arange(0, 4, .5), (0, 1, 2, 1, 0, 2, 1, 2)):
            s.put(pluck(c[i], 1.3, .7), b + k, .3, -.45 if i % 2 else .45)
        for i, n in enumerate(c):
            s.put(tone(n - 12, 3.9 * s.beat, "saw", 850, .4, .08), b, .08, (-.6, 0, .6)[i])
    flute = lambda n, l: tone(n, l * .95, "sine", 3000, .05)
    a = "83:1 81:.5 79:1.5 81:1 79:.5 76:.5 74:1 76:2 -:.5 76:.5 79:1 81:.5 83:1 81:1 78:1 81:3 "
    melody(s, a, flute, .26, .1, 16)
    melody(s, "86:1.5 83:.5 81:1 79:1 83:1.5 81:.5 79:2 76:1 79:1 81:1 84:1 83:1 81:3", flute, .26, .1, 32)
    melody(s, a, flute, .26, -.1, 48)
    s.save("beach_road")


def laddu():
    """Fast party beat with a dhol, 132 beats a minute, C with a flat seventh."""
    s = Song(132, 16)
    for bar in range(16):
        b, r = bar * 4, (36, 36, 34, 36, 41, 36, 34, 36)[bar % 8]
        for k in range(4):
            s.put(kick(), b + k, .8)
            s.put(tone(r, .3 * s.beat, "saw", 600), b + k + .5, .5)
            s.put(hat(.05), b + k + .5, .4, .2)
        for k in (1, 3):
            s.put(clap(), b + k, .55)
        # the swinging bhangra pattern
        for k, low in ((0, 1), (.67, 0), (1, 0), (1.67, 1), (2, 0), (2.67, 1), (3, 0), (3.33, 0), (3.67, 0)):
            s.put(dhol(low), b + k, .7 if low else .55, -.15 if low else .3)
    tumbi = lambda n, l: pluck(n, max(l, .35), 1)
    a = "72:.67 72:.33 76:.67 77:.33 79:1 77:.67 76:.33 74:.67 76:.33 74:.67 70:.33 72:2 "
    c = "79:.67 79:.33 82:.67 81:.33 79:1 77:1 76:.67 77:.33 79:.67 77:.33 76:1 74:1 72:.67 74:.33 76:.67 74:.33 70:1 74:1 72:3 -:1 "
    melody(s, a * 2 + c + a * 2 + c, tumbi, .7, .1)
    horn = lambda n, l: tone(n, l * .8, "saw", 2600, .02, .05)
    melody(s, "-:32 84:.5 -:.5 84:.5 -:2.5 82:.5 -:.5 84:.5 -:2.5 84:.5 -:.5 84:.5 -:2.5 79:.5 -:.5 84:.5 -:2.5", horn, .28)
    s.save("laddu_dance")


def ding():
    n = int(.7 * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * hz(k) * t) * np.where(t > d, np.exp(-(t - d) / .16), 0) * np.clip((t - d) * 400, 0, 1) for k, d in ((88, 0), (95, .08)))
    write("ding", np.repeat((x / np.abs(x).max() * .7)[:, None], 1, 1))


def thump():
    n = int(.22 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (70 * t + 3 * (1 - np.exp(-t * 45)))) * fall(n, .05) + soft(rng.normal(size=n), 1900) * fall(n, .018) * .8
    write("thump", (x / np.abs(x).max() * .9)[:, None])


def crash():
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    metal = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * fall(n, k) for f, k in ((183, .16), (311, .12), (467, .2), (742, .1), (1190, .07), (1830, .05)))
    x = soft(rng.normal(size=n), 3800) * fall(n, .09) * 2.4 + metal * .35 + np.sin(2 * np.pi * 52 * t) * fall(n, .12) * 1.6
    for d in (.13, .21, .34, .47):                       # small pieces that fall afterwards
        i = int(d * SR)
        x[i:] += (soft(rng.normal(size=n - i), 6500, "high") * fall(n - i, .02)) * .8
    write("crash", (x / np.abs(x).max() * .9)[:, None])



def door():
    """A latch that clicks, and a heavy, soft thud."""
    n = int(.4 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for d, f, k in ((0, 2300, .5), (.045, 1700, .35)):
        i = int(d * SR)
        x[i:] += np.sin(2 * np.pi * f * t[:n - i]) * fall(n - i, .006) * k + soft(rng.normal(size=n - i), 5000, "high") * fall(n - i, .004) * k
    i = int(.06 * SR)
    x[i:] += np.sin(2 * np.pi * 78 * t[:n - i]) * fall(n - i, .06) + soft(rng.normal(size=n - i), 700) * fall(n - i, .04) * 1.5
    write("door", (x / np.abs(x).max() * .8)[:, None])


def car_doors():
    """The door of a car: the handle, the soft end stop, and shutting it in an ordinary, a heavy and a light car."""
    def clicks(x, places):
        for d, f, k, long in places:                    # when, how high, how loud, how long it rings
            i = int(d * SR)
            m = len(x) - i
            u = np.arange(m) / SR
            x[i:] += k * (np.sin(2 * np.pi * f * u) + .5 * np.sin(2 * np.pi * f * 1.47 * u)) * fall(m, long) + k * .8 * soft(rng.normal(size=m), 3500, "high") * fall(m, .003)
        return x

    def thud(n, f, long, air, ring=()):
        """The body falls into its seal: a low knock, the push of air, and in a light car the sheet metal that rings."""
        u = np.arange(n) / SR
        x = np.sin(2 * np.pi * (f * u + .9 * (1 - np.exp(-u * 45)))) * fall(n, long) * np.clip(u * 900, 0, 1)
        x += soft(rng.normal(size=n), air) * fall(n, long * .55) * 1.5
        for g, k, l in ring:
            x += np.sin(2 * np.pi * g * u + rng.uniform(0, 6)) * fall(n, l) * k
        return x

    def out(name, x, loud):
        x = x * np.clip((len(x) - np.arange(len(x))) / (.03 * SR), 0, 1)
        write(name, (x / np.abs(x).max() * loud)[:, None])

    n = int(.22 * SR)
    out("car_door_handle", clicks(np.zeros(n), ((0, 1350, .35, .006), (.055, 2100, .7, .007), (.075, 900, .6, .012))), .6)
    n = int(.3 * SR)
    out("car_door_stop", thud(n, 105, .035, 600) + clicks(np.zeros(n), ((.012, 640, .12, .012),)), .5)
    n = int(.5 * SR)
    out("car_door_shut", thud(n, 74, .07, 750) + clicks(np.zeros(n), ((.006, 1500, .35, .007), (.03, 1050, .2, .01))), .85)
    n = int(.6 * SR)
    out("car_door_heavy", thud(n, 52, .11, 380, ((124, .5, .06), (187, .25, .045))) + clicks(np.zeros(n), ((.012, 820, .16, .01),)), .9)
    n = int(.55 * SR)
    ring = ((212, .3, .09), (347, .26, .07), (561, .2, .055), (908, .13, .04))
    out("car_door_tin", thud(n, 98, .05, 1700, ring) + clicks(np.zeros(n), ((.004, 1900, .5, .008), (.036, 1300, .4, .012), (.07, 1700, .15, .01))), .85)


def water(n, low, high, size):
    """Splashing water: noise that opens and closes, with many small bubbles that ring for a moment."""
    t = np.arange(n) / SR
    x = soft(soft(rng.normal(size=n), high), low, "high")
    for _ in range(int(size * 90)):
        i = int(rng.beta(1.3, 3) * n * .85)
        m = min(n - i, int(.05 * SR))
        u = np.arange(m) / SR
        f = rng.uniform(420, 1700)
        x[i:i + m] += np.sin(2 * np.pi * (f * u + f * 3.5 * u * u)) * np.exp(-u / rng.uniform(.006, .018)) * rng.uniform(.05, .3) * np.clip(u * 900, 0, 1)
    return x, t


def splashes():
    """He falls in, he climbs out, and one hand that goes into the water."""
    n = int(1.5 * SR)
    x, t = water(n, 260, 5200, 1.5)
    x = x * (np.clip(t * 60, 0, 1) * np.exp(-t / .3) + .35 * np.exp(-((t - .45) / .2) ** 2)) + np.sin(2 * np.pi * (58 * t + 2 * (1 - np.exp(-t * 30)))) * np.exp(-t / .11) * 1.1
    write("splash_big", (x * np.clip((1.5 - t) * 6, 0, 1) / np.abs(x).max() * .9)[:, None])
    n = int(1.1 * SR)
    x, t = water(n, 700, 6000, 1.1)
    x = x * (np.exp(-((t - .18) / .13) ** 2) + .5 * np.exp(-((t - .6) / .22) ** 2))
    write("splash_small", (x / np.abs(x).max() * .7)[:, None])
    n = int(.55 * SR)
    x, t = water(n, 420, 3600, .5)
    x = x * np.clip(t * 45, 0, 1) * np.exp(-t / .13)
    write("swim_stroke", (x * np.clip((.55 - t) * 12, 0, 1) / np.abs(x).max() * .7)[:, None])


if __name__ == "__main__":                               # radio.py uses the instruments above
    if "car_doors" in sys.argv:                              # only the car doors
        car_doors()
        sys.exit()
    if "splashes" in sys.argv:                               # only the water sounds
        splashes()
        sys.exit()
    splashes()
    king()
    beach()
    laddu()
    ding()
    thump()
    crash()
    door()
    car_doors()
