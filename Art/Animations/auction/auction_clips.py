"""Makes the body animations of the auction house on Sheru's skeleton.

Usage (from the repository root): python Art/Animations/auction/auction_clips.py [--look FOLDER] [clip ...]
--look only draws sheets of small pictures. Without it, sheru_auction_*.fbx in Art/Animations and their lines in clips.csv are written.

A clip is a base pose and a list of moves. A move says from which frame to which frame, and what is different at its end.
Every joint has its own curve, the head goes first and the hands and fingers come after the body, so nobody moves like a doll.
He looks to -Y, his left is +X, up is +Z. Angles are degrees: forward, to his right side, to his left (turn).
"""
import csv
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "Tools"), str(ROOT / "Art/Animations/cafe/source")]
from export_clip import save  # noqa: E402
from retarget_bvh import chain, joint, set_rotations  # noqa: E402

OPEN, SOFT, FIST = (8, 9, 10, 12, 4), (22, 26, 30, 34, 12), (72, 74, 76, 78, 34)
HOLD, POINT, TWO = (50, 54, 58, 62, 30), (2, 74, 78, 80, 36), (4, 5, 74, 78, 38)

# hands on the thighs, both feet on the floor
SIT = dict(hip=(0, .03, .59), hipr=(-4, 0, 0), sp=(5, 0, 0), hd=(1, 0, 0), sl=0, sr=0,
           lw=(.235, -.285, .715), le=(.9, .35, -.55), lf=(-.18, -.96, -.2), ln=(-.1, .2, -.97), lc=SOFT,
           rw=(-.235, -.285, .715), re=(-.9, .35, -.55), rf=(.18, -.96, -.2), rn=(.1, .2, -.97), rc=SOFT,
           la=(.2, -.38, .105), lk=(.22, -1, .3), lt=(0, 10, 0), ra=(-.2, -.36, .105), rk=(-.22, -1, .3), rt=(0, -10, 0))
# leg crossed, one hand on the lion's head of the chair, the phone in the other
BOSS = dict(SIT, hip=(0, .02, .61), hipr=(-13, 0, 0), sp=(9, -1, 2), hd=(15, 0, -5), la=(.17, -.42, .105),
            ra=(.115, -.405, .685), rk=(-1, -.55, .05), rt=(0, 0, 1),
            lw=(.475, -.29, .915), lf=(-.06, -.93, -.36), ln=(0, .3, -.95), lc=(30, 34, 38, 42, 16), le=(.85, .75, -.4),
            rw=(-.235, -.36, .985), rf=(.52, -.42, .74), rn=(.1, .8, .55), rc=(26, 34, 40, 46, 24), re=(-.75, .3, -.75))
CALM = dict(BOSS, hd=(-1, 0, 0), rw=(-.475, -.29, .915), rf=(.06, -.93, -.36), rn=(0, .3, -.95), rc=(30, 34, 38, 42, 16), re=(-.85, .75, -.4))
STAND = dict(hip=(0, 0, .975), hipr=(1, 0, 0), sp=(0, 0, 0), hd=(0, 0, 0), sl=0, sr=0,
             lw=(.34, -.03, .99), le=(.6, 1, 0), lf=(-.05, -.15, -1), ln=(-.95, .3, 0), lc=SOFT,
             rw=(-.34, -.03, .99), re=(-.6, 1, 0), rf=(.05, -.15, -1), rn=(.95, .3, 0), rc=SOFT,
             la=(.17, .075, .105), lk=(.15, -1, 0), lt=(0, 9, 0), ra=(-.17, .075, .105), rk=(-.15, -1, 0), rt=(0, -9, 0))
# the auctioneer: weight on one leg, a hand on his desk, the other ready
HOST = dict(STAND, hip=(-.02, 0, .965), hipr=(2, 2, -4), sp=(2, -2, 5), lw=(.36, -.3, 1.17), lf=(-.3, -.9, -.1), ln=(0, .1, -1), le=(.8, .7, -.5),
            rw=(-.25, -.26, 1.13), rf=(.6, -.75, .15), rn=(.55, .2, -.75), re=(-.8, .5, -.7))
CLAP = dict(lw=(.085, -.37, 1.17), lf=(-.18, -.72, .68), ln=(-1, -.1, -.05), lc=OPEN, le=(.95, .3, -.5),
            rw=(-.085, -.37, 1.17), rf=(.18, -.72, .68), rn=(1, -.1, -.05), rc=OPEN, re=(-.95, .3, -.5))


def clapping(first, last, step, base, wide=.15, up=0., big=0.):
    """Hands that meet every few frames, with the body going along."""
    out, k, f = [], 0, first
    apart = {**CLAP, "lw": (.085 + wide, -.35, 1.13 + up), "rw": (-.085 - wide, -.35, 1.15 + up)}
    shut = {**CLAP, "lw": (.052, -.375, 1.17 + up), "rw": (-.052, -.37, 1.18 + up)}
    a, b = step
    while f + a + b <= last:
        s = 1 if k % 2 else -1
        out += [(f, f + a, {**apart, "sp": (base["sp"][0] - 1 - big, s * big * .5, 0)}), (f + a, f + a + b, {**shut, "sp": (base["sp"][0] + 2 + big, s * big, 0)})]
        f += a + b
        k += 1
    return out


CLIPS = {
    # name: base, frames, loop, moves, events
    "sit": (SIT, 120, True, [(18, 40, dict(hd=(2, 2, 9), sp=(6, 1, 3))), (62, 88, dict(hd=(1, -2, -7), sp=(5, -1, -2))), (98, 120, dict(hd=SIT["hd"], sp=SIT["sp"]))], ""),
    "sit_boss": (BOSS, 150, True, [(20, 34, dict(rc=(20, 34, 40, 46, 38))), (36, 44, dict(rc=BOSS["rc"])), (58, 66, dict(rc=(20, 34, 40, 46, 38))), (68, 76, dict(rc=BOSS["rc"])),
                                  (40, 70, dict(rt=(9, 0, 1), hd=(17, 2, -6))), (90, 132, dict(rt=(0, 0, 1), hd=BOSS["hd"])), (84, 96, dict(lc=(8, 30, 38, 42, 16))), (100, 108, dict(lc=BOSS["lc"]))], ""),
    "sit_calm": (CALM, 120, True, [(40, 66, dict(rt=(7, 0, 1), hd=(-2, 0, 2))), (80, 112, dict(rt=(0, 0, 1), hd=CALM["hd"]))], ""),
    # walks up, turns outside of this clip, then sits down like a king: hand on the arm, slowly back, and the leg goes over
    # and he leans away from the leg that he lifts: knee up first, then the foot goes over, and only then everything rests
    "sit_down": (STAND, 96, False, [
        (0, 14, dict(lw=(.36, .05, .93), rw=(-.36, .05, .93), hd=(8, 0, 6), sp=(8, 0, 0), hipr=(8, 0, 0))),
        (6, 32, dict(hip=(0, .03, .592), hipr=(13, 0, 0), sp=(17, 0, 0), la=(.18, -.37, .105), ra=(-.18, -.37, .105), lk=(.2, -1, .2), rk=(-.2, -1, .2))),
        (14, 31, dict(lw=(.475, -.2, .915), lf=(-.06, -.93, -.36), ln=(0, .3, -.95), lc=BOSS["lc"], le=BOSS["le"], rw=(-.475, -.2, .915), rf=CALM["rf"], rn=CALM["rn"], re=CALM["re"], rc=CALM["rc"])),
        (32, 38, dict(hip=(0, .03, .615))),                # the velvet gives a little and lifts him again
        (34, 54, dict(hip=(.012, .03, .61), hipr=(-15, 0, 4), sp=(7, 0, -3), hd=(-1, 0, 2), sl=2, sr=4, lw=BOSS["lw"], rw=CALM["rw"])),
        (46, 57, dict(ra=(-.14, -.45, .42), rk=(-.25, -.5, 1), rt=(6, 0, .8))),       # the foot hangs under the knee, or it twists at the ankle
        (57, 67, dict(ra=(.05, -.5, .76), rk=(-.6, -.3, .9), rt=(4, 0, 1), hipr=(-18, 0, 5))),
        (67, 78, dict(ra=(.125, -.42, .70), rk=BOSS["rk"], rt=(4, 0, 1), la=BOSS["la"])),
        (78, 87, dict(ra=BOSS["ra"], rt=(0, 0, 1), hip=BOSS["hip"], hipr=BOSS["hipr"], sp=CALM["sp"], sl=0, sr=0)),
        (78, 95, dict(hd=CALM["hd"]))], "seat 32 | cross 77"),
    # gets up without hurry and closes his jacket
    "stand_up": (CALM, 84, False, [
        (0, 14, dict(hd=(4, 0, 0))), (0, 8, dict(ra=(.05, -.5, .76), rk=(-.6, -.3, .9), rt=(4, 0, 1))), (8, 16, dict(ra=(-.14, -.45, .42), rk=(-.25, -.5, 1), rt=(6, 0, .8))), (16, 25, dict(ra=(-.17, -.40, .105), rk=(-.2, -1, .2), rt=(0, -9, 0))), (12, 24, dict(la=(.17, -.42, .105), sp=(28, 0, 0), hipr=(16, 0, 0))),
        (22, 44, dict(hip=(0, -.24, .975), hipr=(1, 0, 0), sp=(0, 0, 0), hd=(-3, 0, 0), la=(.17, -.17, .105), ra=(-.17, -.15, .105), lk=STAND["lk"], rk=STAND["rk"])),
        (30, 48, dict(lw=(.13, -.6, 1.1), lf=(-.75, -.5, -.3), ln=(-.2, 1, -.1), lc=(46, 50, 56, 60, 30), le=(1, .5, -.4), rw=(-.13, -.6, 1.12), rf=(.75, -.5, -.3), rn=(.2, 1, -.1), rc=(46, 50, 56, 60, 30), re=(-1, .5, -.4), hd=(10, 0, 0))),
        (50, 58, dict(lw=(.1, -.605, 1.1), rw=(-.1, -.605, 1.115))), (62, 82, dict(lw=(.34, -.33, .99), lf=STAND["lf"], ln=STAND["ln"], lc=SOFT, le=STAND["le"], rw=(-.34, -.33, .99), rf=STAND["rf"], rn=STAND["rn"], rc=SOFT, re=STAND["re"], hd=(-3, 0, 0)))], "button 54"),
    # the lazy bid: he does not even look up from the phone
    "flick": (BOSS, 54, False, [(4, 16, dict(lw=(.46, -.36, 1.14), lf=(-.02, -.55, .84), ln=(-.25, -.8, -.5), lc=(16, 18, 60, 66, 34), le=(.9, .55, -.6))),
                               (17, 23, dict(lf=(-.05, -.97, .3), ln=(-.15, -.3, -.95), lc=(2, 3, 68, 74, 38))), (32, 50, {k: BOSS[k] for k in ("lw", "lf", "ln", "lc", "le")})], "bid 21"),
    # puts the phone down, looks up slowly, one finger, and it is quiet
    "one_finger": (BOSS, 150, False, [
        (6, 34, dict(rw=(-.475, -.29, .915), rf=CALM["rf"], rn=CALM["rn"], rc=CALM["rc"], re=CALM["re"])), (22, 62, dict(hd=(-4, 0, 0), sp=(8, 0, 0))),
        (56, 84, dict(rw=(-.33, -.40, 1.24), rf=(.06, -.22, 1), rn=(.1, -1, -.2), rc=(60, 72, 76, 80, 40), re=(-.9, .45, -.7))), (80, 92, dict(rc=POINT)),
        (118, 142, dict(rw=CALM["rw"], rf=CALM["rf"], rn=CALM["rn"], rc=CALM["rc"], re=CALM["re"], hd=CALM["hd"], sp=CALM["sp"]))], "finger 92"),
    # what everybody else does: loud and quick
    # the fist holds the paddle like a torch, thumb up, so its number looks to the stage
    "bid": (SIT, 60, False, [(0, 6, dict(rw=(-.27, -.34, .8), rf=(0, -.98, .15), rn=(1, .05, 0), rc=FIST, sp=(9, 0, 0))), (5, 15, dict(rw=(-.45, -.3, 1.46), rf=(.04, -.92, .4), rn=(1, .05, 0), rc=FIST, re=(-1, 0, -.4), sp=(-2, -5, 6), hd=(-6, 0, 4), sr=14, hip=(0, .0, .6), hipr=(2, 0, 3))),
                         (15, 20, dict(rw=(-.45, -.32, 1.41))), (20, 25, dict(rw=(-.45, -.3, 1.45))), (48, 59, {k: SIT[k] for k in ("rw", "rf", "rn", "rc", "re", "sp", "hd", "sr", "hip", "hipr")})], "paddle 14"),
    "angry": (SIT, 66, False, [(0, 10, dict(rw=(-.36, -.3, 1.1), rf=(.1, -.6, .8), rn=(.8, -.2, -.5), rc=FIST, sp=(-3, -3, 3), hd=(-5, 0, 0), sr=10)), (10, 15, dict(rw=(-.4, -.32, .8), rf=(.1, -.95, -.2), rn=(.9, .1, -.4), sp=(22, 3, -4), hd=(8, 0, 0), sr=0, hipr=(4, 0, 0))),
                           (15, 19, dict(rw=(-.4, -.32, .84), sp=(19, 2, -3))), (18, 26, dict(hd=(3, 0, -9))), (26, 33, dict(hd=(3, 0, 9))), (33, 40, dict(hd=(3, 0, -4))),
                           (42, 64, {k: SIT[k] for k in ("rw", "rf", "rn", "rc", "sp", "hd", "sr", "hipr")})], "slam 14"),
    # both hands to the head, and he slides down in his chair
    # leans in, cannot believe it with both hands open in front of him, and then falls back into the chair
    "shock": (SIT, 96, False, [(0, 5, dict(hd=(-10, 0, 0), sp=(-6, 0, 0), sl=8, sr=8)), (5, 16, dict(sp=(13, 0, 0), hd=(-12, 0, 0), lw=(.27, -.47, 1.02), lf=(.25, -.9, .36), ln=(-.3, .28, .9), lc=OPEN, le=(.75, .25, -.8), rw=(-.27, -.47, 1.02), rf=(-.25, -.9, .36), rn=(.3, .28, .9), rc=OPEN, re=(-.75, .25, -.8))),
                           (22, 30, dict(hd=(-9, 5, 7))), (32, 40, dict(hd=(-9, -5, -7))), (46, 64, dict(hip=(0, -.1, .565), hipr=(-20, 0, 0), sp=(6, 3, 0), hd=(10, 5, 6), la=(.24, -.55, .105), ra=(-.25, -.5, .105), sl=0, sr=0, **{k: SIT[k] for k in ("lw", "lf", "ln", "lc", "le", "rw", "rf", "rn", "rc", "re")})),
                           (70, 80, dict(hd=(13, -5, -7))), (84, 94, dict(hd=(14, 3, 4)))], "gasp 5"),
    "scoff": (SIT, 72, False, [(0, 14, dict(hd=(-9, 7, 22), sp=(-2, 3, 8), sl=6, sr=6)), (12, 24, dict(rw=(-.36, -.36, .98), rf=(-.45, -.8, .2), rn=(.0, .5, .85), rc=OPEN, re=(-.8, .4, -.8))), (24, 32, dict(hd=(-5, 7, 25))), (32, 40, dict(hd=(-9, 7, 21))), (48, 70, {k: SIT[k] for k in ("rw", "rf", "rn", "rc", "re", "hd", "sp", "sl", "sr")})], ""),
    "clap_sit": (SIT, 64, True, None, "clap"),
    # slow claps of somebody who knows when she is beaten
    "clap_slow": (SIT, 80, True, None, "clap"),
    "whisper": (SIT, 108, True, [(0, 20, dict(hip=(.03, .03, .59), hipr=(0, -5, 0), sp=(12, -13, 14), hd=(6, -10, 38), rw=(-.1, -.4, 1.085), rf=(.3, -.1, .95), rn=(-.85, .2, .35), rc=OPEN, re=(-.8, 0, -.8))), (30, 42, dict(hd=(11, -10, 40))), (44, 54, dict(hd=(5, -9, 37))), (58, 68, dict(hd=(10, -11, 40))),
                                 (80, 106, {k: SIT[k] for k in ("hip", "hipr", "sp", "hd", "rw", "rf", "rn", "rc", "re")})], ""),
    "gasp": (SIT, 72, False, [(0, 5, dict(hd=(-7, 0, 0), sp=(-7, 0, 0), sl=9, sr=9)), (4, 15, dict(rw=(-.12, -.33, 1.2), rf=(.5, -.05, .87), rn=(.1, 1, -.2), rc=(14, 16, 20, 24, 10), re=(-.85, -.3, -.6), lw=(.27, -.3, .8), lf=(-.1, -.8, .5), ln=(.0, -.5, -.85), lc=OPEN)), (18, 34, dict(sp=(3, 0, 0), hd=(1, 3, 6))), (36, 48, dict(hd=(0, -3, -6))), (52, 71, {k: SIT[k] for k in ("rw", "rf", "rn", "rc", "re", "lw", "lf", "ln", "lc", "hd", "sp", "sl", "sr")})], ""),
    "photo": (SIT, 90, True, [(0, 16, dict(lw=(.12, -.42, 1.24), lf=(-.35, -.2, .9), ln=(-.55, .8, .2), lc=(30, 34, 40, 46, 20), le=(.9, -.1, -.8), rw=(-.12, -.42, 1.24), rf=(.35, -.2, .9), rn=(.55, .8, .2), rc=(30, 34, 40, 46, 20), re=(-.9, -.1, -.8), hd=(2, 3, 0), sp=(4, 0, 0))), (30, 48, dict(sp=(5, -2, 6), hd=(2, 1, 5))), (54, 66, dict(sp=(4, 1, -4), hd=(2, 3, -4))),
                              (70, 90, {k: SIT[k] for k in ("lw", "lf", "ln", "lc", "le", "rw", "rf", "rn", "rc", "re", "hd", "sp")})], ""),
    "ovation": (STAND, 60, True, None, "clap"),
    "host_idle": (HOST, 120, True, [(20, 50, dict(hip=(.0, 0, .965), hd=(1, 2, 12), sp=(3, -1, 9), rw=(-.23, -.29, 1.15))), (62, 92, dict(hip=(-.03, 0, .963), hd=(0, -2, -12), sp=(2, -2, -2))), (98, 120, {k: HOST[k] for k in ("hip", "hd", "sp", "rw")})], ""),
    "host_talk": (HOST, 96, True, [(2, 12, dict(rw=(-.36, -.42, 1.28), rf=(-.1, -.9, .4), rn=(.35, .25, .9), rc=OPEN, hd=(-4, 3, 6), sp=(-1, -3, 8))), (14, 20, dict(rw=(-.38, -.44, 1.2), hd=(4, 0, 4))), (26, 36, dict(rw=(-.2, -.46, 1.34), rf=(.2, -.7, .7), rn=(.7, -.4, .5), hd=(-3, -3, -8), sp=(2, 1, -4), hip=(.02, 0, .965))), (38, 45, dict(rw=(-.24, -.48, 1.24), hd=(5, -2, -8))),
                                   (50, 62, dict(rw=(-.52, -.32, 1.32), rf=(-.65, -.6, .4), rn=(.2, .2, .95), hd=(-5, 3, -4), sp=(-3, -4, -8))), (64, 71, dict(rw=(-.52, -.34, 1.24), hd=(2, 3, -4))), (76, 96, {k: HOST[k] for k in ("rw", "rf", "rn", "rc", "hd", "sp", "hip")})], ""),
    # shows the thing on the table, which is on his left side, with the whole arm
    "host_present": (HOST, 90, False, [(0, 10, dict(lw=(.2, -.36, 1.24), lf=(-.4, -.7, .5), ln=(-.6, .4, .6), lc=SOFT, sp=(6, 2, -10), hd=(4, 0, 0), hip=(-.04, 0, .955))), (10, 26, dict(lw=(.66, -.2, 1.42), lf=(.86, -.35, .3), ln=(.1, -.45, .88), lc=OPEN, le=(.4, .8, -.8), sp=(-4, 5, 22), hd=(-5, 4, 30), hip=(.03, 0, .97), hipr=(1, -2, 8))), (30, 60, dict(lw=(.67, -.22, 1.45), hd=(-4, 3, 12))), (68, 88, {k: HOST[k] for k in ("lw", "lf", "ln", "lc", "le", "sp", "hd", "hip", "hipr")})], ""),
    "host_point": (HOST, 60, False, [(0, 7, dict(rw=(-.27, -.2, 1.35), rf=(.1, -.6, .8), rn=(.8, -.2, .1), rc=FIST, sp=(-3, -3, 10), hd=(-4, 0, 2))), (7, 14, dict(rw=(-.23, -.6, 1.42), rf=(.02, -1, .03), rn=(.4, 0, -.9), rc=POINT, re=(-.8, .3, -.7), sp=(9, 2, -10), hd=(1, 0, 0), hip=(-.01, -.04, .955))), (14, 19, dict(rw=(-.23, -.57, 1.41))), (38, 58, {k: HOST[k] for k in ("rw", "rf", "rn", "rc", "re", "sp", "hd", "hip")})], ""),
    # the hammer: up, a held breath, and down on the desk
    "host_hammer": (HOST, 66, False, [(0, 9, dict(rw=(-.3, -.32, 1.24), rc=FIST, rf=(.15, -.9, .3), rn=(.95, 0, -.1))), (8, 22, dict(rw=(-.44, -.24, 1.5), rf=(-.05, -.75, .66), rn=(1, .05, 0), re=(-1, 0, -.4), sp=(-8, -4, 5), hd=(-7, 0, 0), sr=16, hip=(0, .02, .975))), (26, 31, dict(rw=(-.55, -.34, 1.12), rf=(.05, -.32, -.95), rn=(1, .05, 0), re=(-.8, .5, -.7), sp=(17, 3, -4), hd=(8, 0, 0), sr=0, hip=(0, -.03, .945))),
                                      (31, 35, dict(rw=(-.55, -.33, 1.15), sp=(14, 2, -3))), (35, 38, dict(rw=(-.55, -.34, 1.12))), (42, 64, {k: HOST[k] for k in ("rw", "rf", "rn", "rc", "re", "sp", "hd", "hip", "sr")})], "hammer 31"),
    # steps back, hands up, then has to hold on to his desk
    "host_shock": (HOST, 96, False, [(0, 6, dict(hd=(-12, 0, 0), sp=(-12, 0, 0), sl=14, sr=14, hip=(0, .06, .95), lw=(.4, -.36, 1.45), lf=(.2, -.3, .95), ln=(-.1, -1, .1), lc=OPEN, rw=(-.4, -.36, 1.45), rf=(-.2, -.3, .95), rn=(.1, -1, .1), rc=OPEN)), (18, 34, dict(rw=(-.16, -.14, 1.56), rf=(.45, .1, .88), rn=(.7, .6, .1), re=(-1, -.1, -.1), sp=(-4, -4, 0), hd=(2, -8, 0))), (36, 52, dict(lw=(.4, -.34, 1.13), lf=HOST["lf"], ln=HOST["ln"], lc=OPEN, sp=(14, 6, 0), hd=(6, 4, 0), hip=(.05, 0, .93), sl=0, sr=0)),
                                     (52, 74, dict(rw=(-.12, -.27, 1.36), rf=(.6, -.2, .75), rn=(.3, 1, 0), sp=(10, 4, 0), hd=(1, 0, 0))), (78, 95, {k: HOST[k] for k in ("lw", "lf", "ln", "lc", "rw", "rf", "rn", "rc", "re", "sp", "hd", "hip")})], ""),
}
LOW = {**CLAP, "lw": (.052, -.375, 1.04), "rw": (-.052, -.37, 1.05)}
CLIPS["clap_sit"] = (dict(SIT, **LOW), 64, True, clapping(0, 64, (4, 4), SIT, .15, -.13), "clap 8")
CLIPS["clap_slow"] = (dict(SIT, **LOW, hd=(3, 4, 0)), 80, True, clapping(0, 80, (28, 12), SIT, .2, -.13), "clap 40")
CLIPS["ovation"] = (dict(STAND, **CLAP), 60, True, [(a, b, {k: (tuple(np.array(v) + (0, .05, .2)) if k in ("lw", "rw") else v) for k, v in d.items()}) for a, b, d in clapping(0, 60, (6, 4), STAND, .17, 0, 2)]
                    + [(4, 14, dict(hip=(.015, 0, .965))), (20, 30, dict(hip=(-.015, 0, .97))), (36, 44, dict(hip=(.012, 0, .965))), (50, 60, dict(hip=(0, 0, .975)))], "clap 10")
LEAD = dict(hd=-2, hip=0, hipr=0, sp=0, sl=1, sr=1, lw=1, rw=1, le=1, re=1, lf=2, rf=2, ln=2, rn=2, lc=3, rc=3)      # frames later than the body


def curves(base, end, loop, moves):
    """One smooth curve for each number of each channel."""
    out = {}
    for name, value in base.items():
        now, keys = np.atleast_1d(np.array(value, float)), {}
        keys[0] = now
        for a, b, to in sorted(moves, key=lambda m: m[0]):
            if name not in to:
                continue
            last = max(keys)
            if a > last:
                keys[a] = keys[last]
            keys[b] = np.atleast_1d(np.array(to[name], float))
        if loop:                                           # the end is the beginning
            keys[end] = keys[0] = keys.get(end, now) if end in keys else now
        elif max(keys) < end:
            keys[end] = keys[max(keys)]
        x = np.array(sorted(keys), float)
        y = np.array([keys[k] for k in sorted(keys)])
        if loop:
            x, y = np.concatenate([x[:-1] - end, x, x[1:] + end]), np.concatenate([y[:-1], y, y[1:]])
        out[name] = PchipInterpolator(x, y)
    return out


def turn(a):
    return Euler([math.radians(v) for v in a]).to_quaternion()


def frame_of(f, n):
    """Rotation matrix with the fingers along f and the palm to n."""
    f = Vector(f).normalized()
    n = Vector(n)
    n = (n - f * n.dot(f)).normalized()
    return Matrix((f, n, f.cross(n))).transposed()


def pose(rig, c, frame, end, loop):
    b = rig.data.bones
    at = lambda k: c[k](((frame - LEAD.get(k, 0)) % end) if loop and 0 < frame < end else min(max(frame - LEAD.get(k, 0) * (0 if loop else 1), 0), end))
    if loop:                                               # late channels go round with the loop
        at = lambda k: c[k]((frame - LEAD.get(k, 0)) % end)
    rounds = max(1, round(end / 84)) if loop else end / 84
    air = math.sin(math.tau * rounds * frame / end)
    q = {}
    centre = Vector(at("hip")) + Vector((0, 0, .002 * air))
    hips, spine, head = at("hipr"), at("sp"), at("hd")
    q["Hips"] = turn(hips)
    total = np.array(hips) + spine
    for bone, share in (("Spine", .3), ("Chest", .65), ("UpperChest", 1)):
        q[bone] = turn(np.array(hips) + np.array(spine) * share + (-.9 * air * share, 0, 0))
    q["Neck"] = turn(total * .45 + np.array(head) * .55)
    q["Head"] = turn(head)
    for m, side, s in ((1, "Left", "l"), (-1, "Right", "r")):
        lift = float(at("s" + s)[0]) + 1.3 * air
        q[side + "Shoulder"] = q["UpperChest"] @ turn((0, -m * lift, 0))
        up, lo, hand = side + "UpperArm", side + "LowerArm", side + "Hand"
        delta = Vector(at(s + "w")) - joint(b, q, up, centre)
        reach = (b[up].length + b[lo].length) * .992
        if delta.length > reach:
            delta = delta.normalized() * reach
        chain(b, q, up, lo, delta, Vector(at(s + "e")))
        # the hand: fingers along one arrow, palm to the other
        along = (b[side + "MiddleProximal"].head_local - b[hand].head_local).normalized()
        across = b[side + "LittleProximal"].head_local - b[side + "IndexProximal"].head_local
        palm = along.cross(across).normalized()
        if palm.dot(Vector((-m, 0, -1))) < 0:
            palm = -palm
        f, n = Vector(at(s + "f")).normalized(), Vector(at(s + "n"))
        n = (n - f * n.dot(f)).normalized()
        q[hand] = (frame_of(f, n) @ frame_of(along, palm).transposed()).to_quaternion()
        curl, side_way = at(s + "c"), f.cross(n)
        away = 1 if (q[hand] @ across).dot(side_way) > 0 else -1      # where the little finger is

        def finger(bone, degrees, spread):
            """Points one bone. 0 degrees is straight on from the hand, more goes to the palm. How it lies at rest does not matter."""
            u, k = math.radians(degrees), math.radians(spread) * away
            aim, face = f * math.cos(u) + n * math.sin(u), n * math.cos(u) - f * math.sin(u)
            aim = aim * math.cos(k) + side_way * math.sin(k)
            rest = (b[bone].tail_local - b[bone].head_local).normalized()
            flat = (palm - rest * palm.dot(rest)).normalized()
            face = (face - aim * face.dot(aim)).normalized()
            q[bone] = (frame_of(aim, face) @ frame_of(rest, flat).transposed()).to_quaternion()

        for i, name in enumerate(("Index", "Middle", "Ring", "Little")):
            fan = (i - 1.3) * 5 * max(0, 1 - curl[i] / 60)
            for part, k in (("Proximal", 1), ("Intermediate", 2.1), ("Distal", 2.8)):
                finger(side + name + part, curl[i] * k, fan)
        for part, k in (("Proximal", .8), ("Intermediate", 1.1), ("Distal", 1.5)):
            finger(side + "Thumb" + part, 12 + curl[4] * k * .8, -44 + curl[4] * k * .9)
        ankle, tilt = Vector(at(s + "a")), at(s + "t")
        up, lo = side + "UpperLeg", side + "LowerLeg"
        delta = ankle - joint(b, q, up, centre)
        reach = (b[up].length + b[lo].length) * .9985
        if delta.length > reach:
            delta = delta.normalized() * reach
        chain(b, q, up, lo, delta, Vector(at(s + "k")))
        flat, hang = turn((tilt[0], 0, tilt[1])), q[lo] @ turn((tilt[0] - 12, 0, 0))
        q[side + "Foot"] = q[side + "Toes"] = flat.slerp(hang, min(max(float(tilt[2]), 0), 1))
    q["ManeBack1"] = q["ManeBack2"] = q["Head"]
    q["Pendant"] = q["UpperChest"]
    for x in b:                                            # tails, ears and coats of other people go with what they hang on
        if x.use_deform and x.name not in q:
            q[x.name] = q[x.parent.name]
    set_rotations(rig, {x.name: q[x.name] for x in b if x.use_deform})
    rig.pose.bones["Hips"].location = b["Hips"].matrix_local.inverted() @ centre


def open_rig(name="sheru"):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / f"Art/Rig/{name}_rigged.blend"))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for p in rig.pose.bones:
        p.rotation_mode = "QUATERNION"
        for con in list(p.constraints):
            p.constraints.remove(con)
    return rig


def make(rig, name):
    base, end, loop, moves, _ = CLIPS[name]
    c = curves(base, end, loop, moves)
    for f in range(end + 1):
        pose(rig, c, f, end, loop)
        for p in rig.pose.bones:
            if p.bone.use_deform:
                p.keyframe_insert("rotation_quaternion", frame=f, group=p.name)
        rig.pose.bones["Hips"].keyframe_insert("location", frame=f, group="Hips")


def main():
    args = sys.argv[1:]
    look = args[args.index("--look") + 1] if "--look" in args else None
    names = [a for a in args if a in CLIPS] or list(CLIPS)
    rows = []
    for name in names:
        rig = open_rig()
        make(rig, name)
        _, end, loop, _, events = CLIPS[name]
        if look:
            sheet(rig, name, end, look)
            continue
        save(rig, str(ROOT / f"Art/Animations/sheru_auction_{name}.fbx"), 0, end, loop)
        rows.append([f"auction_{name}", end, round(end / 30, 4), "yes" if loop else "no", 0, events, "Art/Animations/auction/auction_clips.py"])
    if rows:
        path = ROOT / "Art/Animations/clips.csv"
        old = list(csv.reader(path.open(newline="")))
        new = {r[0] for r in rows}
        with path.open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([r for r in old if r and r[0] not in new] + rows)


def sheet(rig, name, end, folder):
    """Small pictures from the front, side and corner."""
    scene = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = "LOD1" not in o.name and not o.name.endswith(".001")
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light, scene.display.shading.color_type = "STUDIO", "TEXTURE"
    scene.world = bpy.data.worlds.new("sky")
    scene.world.color = (.75, .75, .78)
    scene.display.shading.background_type = "WORLD"
    scene.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type, cam.data.ortho_scale = "ORTHO", 1.9 if CLIPS[name][0]["hip"][2] > .8 else 1.55
    scene.render.resolution_x = scene.render.resolution_y = 260
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    frames = [round(end * i / 7) for i in range(8)]
    big = Image.new("RGB", (260 * 8, 260 * 2))
    for i, f in enumerate(frames):
        scene.frame_set(f)
        for j, a in enumerate((0, 60)):
            r = math.radians(a)
            cam.location = (5 * math.sin(r), -5 * math.cos(r), 1.0 if CLIPS[name][0]["hip"][2] > .8 else .95)
            cam.rotation_euler = (math.pi / 2, 0, r)
            scene.render.filepath = f"/tmp/w/shot_{name}.png"
            bpy.ops.render.render(write_still=True)
            big.paste(Image.open(scene.render.filepath).convert("RGB"), (260 * i, 260 * j))
    big.save(out / f"{name}.jpg", quality=88)


if __name__ == "__main__":
    main()
