"""Draws the flat gold lion emblem from the owner's picture as clean outlines, left half mirrored.
Usage: python make_emblem.py OUT.json"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from skimage import measure
K, C = 3, 555                                           # drawing scale, middle line
OUTLINE = [(555,118),(530,121),(526,170),(500,128),(470,134),(482,172),(438,146),(388,153),(412,176),(340,166),(290,180),(262,216),(292,222),(236,240),(206,284),(228,296),(186,330),(170,382),(167,440),(178,500),(196,540),(212,556),(240,604),(286,662),(300,664),(345,708),(404,752),(440,790),(450,811),(492,808),(512,848),(560,884),(570,884),(570,118)]
FACE = [(570,332),(556,330),(543,292),(520,271),(482,264),(442,278),(416,308),(408,345),(391,372),(395,410),(424,451),(464,442),(482,447),(462,478),(454,502),(478,526),(470,566),(520,560),(570,552)]
MOUTH = [(570,584),(530,586),(488,598),(500,630),(520,662),(534,692),(570,700)]
EYE = [(430,308),(425,345),(443,378),(478,388),(484,404),(464,440),(484,449),(502,432),(515,396),(507,364),(472,353),(458,332),(458,308),(444,298)]
NOSE = [(570,472),(556,476),(522,461),(484,464),(496,492),(520,508),(545,527),(545,566),(570,566)]
CUTS = [([(480,160),(492,190),(508,226)],9,2),([(400,174),(452,186),(492,222)],10,2),([(256,222),(312,226)],11,3),([(196,294),(262,300),(322,296),(372,284)],12,2),([(248,350),(288,360),(330,350),(376,320)],3,12),
        ([(166,424),(204,398),(262,384)],12,2),([(194,548),(208,482),(248,436),(310,410),(354,370)],15,7),([(292,668),(280,596),(294,532),(330,498),(374,480)],13,7),([(408,758),(380,684),(382,612),(402,548)],15,4),([(500,816),(472,740),(462,668)],12,2),
        ([(356,440),(372,446)],13,9),([(384,530),(402,500)],10,3)]
EAR = ([(412,242),(388,220),(356,214),(338,238),(342,266),(362,284)],12,22)
def curve(p, n=24):
    p = np.array(p, float); q = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]]); out = []
    for i in range(len(p)-1):
        a, b, c, d = q[i:i+4]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(out+[p[-1]])
im = Image.new('L', (C*K, 1000*K), 0); d = ImageDraw.Draw(im)
poly = lambda p, v: d.polygon([(x*K, y*K) for x, y in p], fill=v)
def stroke(p, w0, w1, v):
    c = curve(p)
    for (x, y), w in zip(c, np.linspace(w0, w1, len(c))): d.ellipse([(x-w/2)*K, (y-w/2)*K, (x+w/2)*K, (y+w/2)*K], fill=v)
poly(OUTLINE, 255); poly(FACE, 0); poly(MOUTH, 0); poly(EYE, 255); poly(NOSE, 255)
for c in CUTS: stroke(*c, 0)
stroke(*EAR, 0)
a = np.asarray(im)/255.; a = np.hstack([a, a[:, ::-1]]); a = gaussian_filter(a, 4)
S = 766*K                                               # emblem height becomes 1
loops = []
for c in measure.find_contours(np.pad(a, 1), .5):
    c = measure.approximate_polygon(c, 3.2)[:-1]
    A = .5*np.sum(c[:, 1]*np.roll(c[:, 0], 1)-c[:, 0]*np.roll(c[:, 1], 1))
    if abs(A) > 900: loops.append([[round((x-C*K)/S, 4), round(((118+383)*K-y)/S, 4)] for y, x in c])
json.dump(loops, open(sys.argv[1], 'w')); print(len(loops), 'outlines', sum(map(len, loops)), 'points')
if len(sys.argv) > 2:
    p = Image.new('L', (900, 900), 0); q = ImageDraw.Draw(p)
    for l in sorted(loops, key=lambda l: -abs(np.ptp([v[0] for v in l]))):
        q.polygon([(450+x*850, 450-y*850) for x, y in l], outline=255)
    b = Image.fromarray((a*255).astype('uint8')).crop((0, 100*K, a.shape[1], 900*K)).resize((1110, 800)); s = Image.new('L', (2010, 900)); s.paste(b, (0, 0)); s.paste(p, (1110, 0)); s.save(sys.argv[2])
