"""Draws the five button pictures of the auction: python Tools/auction_icons.py"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "Game/Assets/Resources/Hud"
S, W, NO = 768, (255, 255, 255, 255), (0, 0, 0, 0)


def save(name, draw, turn=0):
    i = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    draw(ImageDraw.Draw(i))
    i.rotate(turn, Image.BICUBIC, fillcolor=(255, 255, 255, 0)).resize((192, 192), Image.LANCZOS).save(OUT / f"hud_{name}.png")


def hammer(d):
    d.rounded_rectangle((352, 300, 416, 720), 32, W)
    d.rounded_rectangle((224, 130, 544, 330), 20, W)
    for x in (150, 560):
        d.rounded_rectangle((x, 100, x + 58, 360), 26, W)


def paddle(d):
    d.ellipse((164, 50, 604, 490), W)
    d.rounded_rectangle((340, 470, 428, 730), 40, W)
    d.rounded_rectangle((352, 160, 416, 380), 26, NO)
    d.rounded_rectangle((274, 238, 494, 302), 26, NO)


def crown(d):
    d.polygon([(110, 540), (70, 220), (240, 350), (384, 120), (528, 350), (698, 220), (658, 540)], W)
    for x, y in ((70, 205), (384, 105), (698, 205)):
        d.ellipse((x - 46, y - 46, x + 46, y + 46), W)
    d.rounded_rectangle((110, 580, 658, 660), 30, W)


def no(d):
    d.ellipse((90, 90, 678, 678), W)
    d.ellipse((166, 166, 602, 602), NO)
    a = math.sqrt(.5)
    c, r, w = 384, 255, 38
    d.polygon([(c + s * r * a + t * w * a, c + s * r * a - t * w * a) for s, t in ((-1, -1), (-1, 1), (1, 1), (1, -1))], W)


def skip(d):
    for x in (110, 340):
        d.polygon([(x, 170), (x + 230, 384), (x, 598)], W)
        d.line([(x, 170), (x + 230, 384), (x, 598), (x, 170)], W, 36, "curve")
    d.rounded_rectangle((604, 152, 680, 616), 34, W)


save("auction", hammer, 45), save("auction_bid", paddle, -12), save("auction_aura", crown), save("auction_pass", no), save("auction_skip", skip)
