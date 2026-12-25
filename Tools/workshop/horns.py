"""Makes the horns of the workshop: python Tools/workshop/horns.py. Needs numpy and ffmpeg. All of it is our own sound."""
import pathlib, subprocess
import numpy as np

RATE = 44100
OUT = pathlib.Path(__file__).resolve().parents[2] / "Game/Assets/Resources/Horns"


def reed(notes, seconds, tones=14, bright=.75, attack=.012, release=.06, vibrato=0, detune=.003):
    """A horn is a reed in a trumpet: many overtones, and two reeds never sound exactly the same."""
    t = np.arange(int(RATE * seconds)) / RATE
    out = np.zeros_like(t)
    for f in notes:
        for shift in (1 - detune, 1 + detune):
            bend = f * shift * (1 - .03 * np.exp(-t / .02))
            phase = 2 * np.pi * np.cumsum(bend * (1 + vibrato * np.sin(2 * np.pi * 6 * t))) / RATE
            for k in range(1, tones + 1):
                if f * k < 12000:
                    out += np.sin(k * phase + k * k * .7) * bright ** k * (1.6 if 900 < f * k < 3200 else 1)
    shape = np.minimum(1, t / attack) * np.minimum(1, (seconds - t) / release)
    return out * shape


def rest(seconds):
    return np.zeros(int(RATE * seconds))


def save(number, sound, drive=1.5):
    sound = np.tanh(sound / np.abs(sound).max() * drive)
    # A little echo from the street
    wet = np.concatenate([sound, np.zeros(int(RATE * .35))])
    for delay, loud in ((.043, .22), (.071, .15), (.127, .1), (.19, .06)):
        n = int(RATE * delay)
        wet[n:n + len(sound)] += sound * loud
    wet = (wet / np.abs(wet).max() * .85 * 32767).astype("<i2")
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "4", str(OUT / f"horn_{number}.ogg")], input=wet.tobytes(), check=True)


def note(n):
    return 440 * 2 ** (n / 12)


save(0, reed([420, 500], .42))                                                                   # two tones, like most cars
truck = [(0, .13), (4, .13), (7, .13), (12, .2), (7, .13), (12, .13), (16, .36)]                 # the musical horn of the highway
save(1, np.concatenate([np.concatenate([reed([note(n - 5), note(n - 17)], s, bright=.82), rest(.02)]) for n, s in truck]))
peep = reed([610], .13, tones=9, bright=.62, attack=.02)                                         # the rubber ball of an auto rickshaw
paap = reed([455], .2, tones=9, bright=.62, attack=.03)
save(3, np.concatenate([peep, rest(.05), paap, rest(.09), peep, rest(.05), paap]))
save(4, reed([311, 370, 415, 494, 622], 1.5, bright=.8, attack=.12, release=.35, detune=.005))   # a train far too close
fanfare = [(-9, .16), (-9, .08), (-9, .08), (-4, .3), (0, .3), (3, .62)]
save(5, np.concatenate([np.concatenate([reed([note(n), note(n - 12)], s, bright=.7, vibrato=.004 if s > .5 else 0), rest(.018)]) for n, s in fanfare]))
