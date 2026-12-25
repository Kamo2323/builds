"""Falling into place v2: 30 s, daytime, one shot. Units are metres, +Y is north (toward the snow peak), Z is up.
Version A is the finished city and loops. Version B (later) keeps the camera and timing and assembles the city."""
from __future__ import annotations

from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT.parent / "assets"
CACHE = ROOT / "cache"
OUT = ROOT / "out"

FPS = 30
DUR = 30.0
NFRAMES = int(DUR * FPS)          # 900 frames: 0..899, frame 900 equals frame 0


def frames(spec=None, step=1):
    """The frames a render asks for. "0-449,600" is those, in that order. Without it: every step-th frame, or all of them
    in three passes, so a stopped render already covers the whole film."""
    if spec:
        out = []
        for part in spec.split(","):
            a, _, b = part.partition("-")
            out += range(int(a), int(b or a) + 1, step if b else 1)
        return out
    if step > 1:
        return list(range(0, NFRAMES, step))
    return list(range(0, NFRAMES, 4)) + list(range(2, NFRAMES, 4)) + list(range(1, NFRAMES, 2))

# ------------------------------------------------------------------ layout
WATER_Z = 0.0
BANK_Z = 2.2                      # top of canal walls and city ground
CANAL_HALF = 15.0                 # main canal runs along +Y at x=0
CANAL_Y0, CANAL_Y1 = -520.0, 158.0
CROSS_CANALS = [-430.0, -196.0, 98.0, 440.0]     # y of east-west canals
SIDE_CANALS = [150.0]                            # x of north-south canals (the west one is now the river)
SIDE_HALF = 9.0
PONDS = [(-124.0, -68.0, -152.0, -96.0), (-60.0, -12.0, -200.0, -146.0)]         # the basin under the big waterfall (x0, x1, y0, y1)

RIVER_W = 66.0


def river_x(y):
    """Centre line of the river on the west side."""
    return -212.0 + 44.0 * math.sin(y / 165.0 + 0.4) + 16.0 * math.sin(y / 61.0)


RIVER_BRIDGES = [-250.0, -52.0, 132.0, 310.0]
BRIDGES_Y = [-272.0, -108.0, -38.0, 68.0]        # vermilion arch bridges on the main canal
GIANT_TORII = [(-214.0, 1.0), (14.0, 1.0)]   # (y, scale)
SMALL_TORII = [-10.0, 2.0, 26.0, 38.0]           # the run of gates the flight threads

TEA_Y0, TEA_Y1 = 160.0, 184.0     # tea house south and north walls
TEA_HALF = 9.0
TEA_FLOOR = 2.2
TEA_CEIL = 7.4
TABLE_POS = (0.55, 171.4, TEA_FLOOR)

TREE_POS = (0.0, 268.0, BANK_Z)
TREE_H = 132.0                    # the tree is modelled at this size and then grown by TREE_K
TREE_K = 1.7

PEAK_POS = (-260.0, 3900.0, 0.0)
PEAK_H = 1080.0

# whole pagodas standing beside the flight (position, width of the lowest floor, floors, tile)
PAGODA_HEROES = [
    dict(pos=(-96.0, -330.0), w=20.0, floors=5, tile="tile_teal"),
    dict(pos=(86.0, -300.0), w=18.0, floors=5, tile="tile_indigo"),
    dict(pos=(58.0, -214.0), w=15.0, floors=5, tile="tile_teal"),
    dict(pos=(-78.0, -84.0), w=16.0, floors=5, tile="tile_indigo"),
]
MARKET_Y = (10.0, 62.0)           # lantern tunnel and stalls

# floating gardens: (x, y, z of the garden floor, radius, waterfall)
GARDENS = dict(
    near=dict(pos=(27.0, -226.0, 183.0), r=11.0, fall=True, spin=0.3),
    falls=dict(pos=(-90.0, -148.0, 82.0), r=19.0, fall=True, spin=1.9, hero=True),
    east=dict(pos=(150.0, -60.0, 122.0), r=15.0, fall=True, spin=4.1),
    tea_a=dict(pos=(52.0, 294.0, 17.0), r=8.0, fall=True, spin=2.6),
    tea_b=dict(pos=(132.0, 290.0, 24.0), r=12.0, fall=True, spin=0.9),
    tea_c=dict(pos=(128.0, 243.0, 23.0), r=10.0, fall=True, spin=5.2),
)

SUN_AZ = math.radians(-100.0)     # clockwise from north toward east: the sun is in the west
SUN_EL = math.radians(34.0)
SKY_AZ = SUN_AZ


def guide_x(y):
    """Maglev guideway: beside the canal, then bending east around the great tree."""
    u = min(1.0, max(0.0, (y - 150.0) / 170.0))
    return 23.0 + 92.0 * u * u * (3 - 2 * u)


def sun_dir(az=SUN_AZ, el=SUN_EL):
    return (math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))


# ------------------------------------------------------------------ timing (seconds)
T_CLOUD = 0.62                    # the thin cloud is behind the camera by now (and gathers again before the loop)
T_MAGLEV = (9.6, 14.2)
T_SCREENS = (12.6, 13.5)          # tea house screens slide open as the camera arrives
T_SLOW = (14.5, 15.9)             # the petal falls in slow motion
T_PETAL_TOUCH = 15.05
# one great window through the crown onto the city: seen from the lens at this time, at this spot in the frame
BLOSSOM_GAP = dict(t=22.0, sx=-0.42, sy=-0.62, rad=3.0, slope=0.215)

# Windows parted in the crown on the climb (part_blossom.py). Each is aimed at a world point ("target") or at a screen
# point at time "at" ("sx", "sy" in -1..1, "dist" metres out), stays open for the lens from t0 to t1, and has radius
# "r" in half frame widths. "short" stops the window that far in front of its target.
PARTING_KEEP = [(22.4, 9.0), (22.9, 9.0)]        # (time, metres): what is this far in frame then is not parted
PARTING = [
    dict(t0=20.25, t1=20.85, target=(18.0, 270.2, 108.0), r=0.24, short=7.0),       # tree house, lit, below
    dict(t0=20.3, t1=20.8, target=(3.2, 295.3, 99.0), r=0.17, short=7.0),           # tree house, right
    dict(t0=20.75, t1=21.65, at=21.2, sx=-0.46, sy=0.36, dist=55.0, r=0.39),        # sky, upper left
    dict(t0=20.9, t1=21.7, at=21.35, sx=-0.42, sy=-0.55, dist=60.0, r=0.31),        # the city far below
]
T_TREE = (17.2, 24.0)
T_CRANES = (23.6, 28.2)
KOI = [  # (launch time, x, metres ahead of the lens at the top, travel x, travel y, peak height, length)
    (7.05, -5.5, 11.0, 4.0, 4.0, 3.6, 2.6), (7.45, 5.0, 19.0, -3.0, 5.0, 2.8, 2.3),
    (7.80, -6.5, 12.0, 5.0, 3.0, 4.2, 2.8), (8.05, 6.0, 11.0, -5.0, 4.0, 3.8, 2.6),
    (8.35, -3.5, 14.0, -2.5, 6.0, 3.0, 2.0), (8.70, 4.5, 10.0, 2.0, 5.0, 4.4, 2.6),
    (9.10, -6.0, 12.0, 5.0, 4.0, 3.4, 2.3), (9.50, 5.0, 13.0, -3.0, 5.0, 4.0, 2.4),
]
BOATS = [(-9.4, -124.0, 0.06), (9.6, -92.0, -0.05), (-9.0, -66.0, -0.07), (8.8, -44.0, 0.04), (-10.0, -10.0, 0.05),
         (10.4, -340.0, -0.03), (-9.5, -300.0, 0.02), (9.0, -205.0, 0.05), (-10.5, 40.0, -0.05), (10.2, 100.0, 0.03)]

# kept so the shared material and city code still import; nothing lights up in waves in daytime
T_CUT_NIGHT = 1.0e9
WAVES = [(0.0, 0.0, -1000.0, 1.0)]
NIGHT_WAVE = (0.0, 0.0, 1.0e9, 1.0)
ROOF_WAVES = []
HERO_GATE = None
HERO_TOWERS = []
STACKS = []


def smooth(a, b, t):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def night_factor(t):
    return 0.0


_WT_STEP = 1 / 960
_wt_table: list[float] = []


def world_time(t):
    """Clock for the tea, petal and steam. Slows to 0.3x while the petal drops."""
    if not _wt_table:
        a, b = T_SLOW
        r, ramp = 0.3, 0.3
        total = 0.0
        _wt_table.append(0.0)
        for i in range(int((DUR + 1.0) / _WT_STEP)):
            u = (i + 0.5) * _WT_STEP
            k = smooth(a - ramp, a, u) * (1 - smooth(b, b + ramp, u))
            total += (1 - (1 - r) * k) * _WT_STEP
            _wt_table.append(total)
    if t <= 0:
        return t
    x = t / _WT_STEP
    i = min(int(x), len(_wt_table) - 2)
    return _wt_table[i] + (_wt_table[i + 1] - _wt_table[i]) * (x - i)


# ------------------------------------------------------------------ camera
# (t, position, look-at target, extra roll in degrees, lens mm). The path is periodic: t=30 is t=0.
CAMERA_KEYS = [
    (0.00, (-40.0, -300.0, 248.0), (0.0, 180.0, 150.0), 0.0, 22.0),
    (0.75, (-11.0, -291.0, 227.0), (-2.0, 170.0, 126.0), 0.0, 22.0),
    (2.00, (5.0, -266.0, 197.0), (-8.0, 140.0, 84.0), 2.0, 21.0),
    (3.30, (12.0, -238.0, 162.0), (-34.0, 40.0, 22.0), 0.0, 20.0),
    (4.40, (8.0, -217.0, 112.0), (-58.0, -76.0, 4.0), -5.0, 19.0),
    (5.40, (-1.0, -192.0, 60.0), (-32.0, -92.0, 8.0), -7.0, 20.0),
    (6.30, (0.0, -168.0, 22.0), (-2.0, -64.0, 6.0), -2.0, 20.0),
    (7.00, (1.5, -148.0, 7.0), (0.0, -46.0, 5.0), 0.0, 21.0),
    (8.00, (1.4, -117.0, 3.4), (-0.5, -30.0, 4.6), 2.0, 21.0),
    (9.00, (-1.6, -83.0, 3.1), (0.5, -8.0, 6.0), -2.0, 21.0),
    (10.00, (-0.2, -48.0, 4.3), (5.0, 26.0, 7.6), 0.0, 21.0),
    (11.00, (5.6, -8.0, 8.4), (13.0, 62.0, 9.4), -3.0, 21.0),
    (12.00, (6.4, 40.0, 8.8), (9.0, 108.0, 8.0), 0.0, 21.0),
    (12.75, (2.6, 92.0, 5.6), (1.0, 156.0, 5.0), 1.0, 21.0),
    (13.60, (0.0, 147.0, 4.8), (0.6, 171.0, 3.8), 0.0, 21.0),
    (14.20, (-0.9, 163.5, 4.4), (0.55, 171.4, 2.9), 0.0, 24.0),
    (14.75, (-0.45, 169.55, 3.50), (0.54, 171.4, 2.93), 0.0, 27.0),
    (15.40, (0.14, 170.78, 3.05), (0.53, 171.41, 2.885), 0.0, 24.0),
    (16.00, (0.49, 170.78, 3.07), (0.55, 171.43, 2.915), 0.0, 24.0),
    (16.50, (1.3, 172.5, 4.9), (0.3, 188.0, 4.0), 0.0, 23.0),
    (17.05, (1.0, 187.0, 6.1), (2.0, 240.0, 16.0), 0.0, 20.0),
    (17.80, (21.0, 208.0, 15.0), (0.0, 262.0, 33.0), -4.0, 20.0),
    (18.50, (40.0, 227.0, 32.0), (-13.0, 253.0, 49.0), -6.0, 20.0),
    (19.50, (58.0, 258.0, 64.0), (0.0, 270.0, 86.0), -8.0, 20.0),
    (20.50, (60.0, 290.0, 100.0), (0.0, 268.0, 124.0), -7.0, 21.0),
    (21.50, (46.0, 304.0, 140.0), (-6.0, 262.0, 150.0), -5.0, 22.0),
    (22.50, (34.0, 276.0, 176.0), (-14.0, 254.0, 189.0), -3.0, 22.0),
    (23.40, (30.0, 236.0, 208.0), (-10.0, 290.0, 226.0), 0.0, 22.0),
    (24.20, (22.0, 188.0, 240.0), (-6.0, 330.0, 224.0), 4.0, 21.0),
    (25.50, (0.0, 112.0, 258.0), (-6.0, 330.0, 216.0), 3.0, 21.0),
    (27.00, (-38.0, -22.0, 265.0), (0.0, 290.0, 190.0), 0.0, 22.0),
    (28.50, (-73.0, -168.0, 268.0), (2.0, 240.0, 168.0), -2.0, 22.0),
    (29.35, (-70.0, -262.0, 262.0), (1.0, 205.0, 158.0), -1.0, 22.0),
]
