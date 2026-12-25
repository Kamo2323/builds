"""Shared constants for picture and sound. Pure Python: imported inside Blender and by the mix."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "textures"
CACHE = ROOT / "cache"
BLEND = ROOT / "blend"

FPS = 30
DURATION = 15.0
N_FRAMES = 450
F0 = 100                      # Blender frame that is film time 0.0 (frames before it are sim pre-roll)
F_END = F0 + N_FRAMES - 1     # last rendered Blender frame


def frame_of(t: float) -> int:
    return int(round(F0 + t * FPS))


def time_of(frame: float) -> float:
    return (frame - F0) / FPS


# ---------------------------------------------------------------- story beats (seconds)
SHIP_ENTER = 3.9
SHIP_OVERHEAD = 5.65
SHIP_GONE = 8.2
DUMP_START = 6.25             # canopy gives way
DUMP_END = 8.4
BLACKOUT = 8.62               # every screen dies, searchlight cuts
LIDS_SHUT = 9.02
LIDS_OPEN = 10.12             # seen first in the puddle
LIDS_WIDE = 10.42
DESCEND_START = 10.05
DESCEND_END = 12.35
SLAM = 11.42                  # searchlight hits the viewer
HEADS_TURN = 12.80
END = 15.0

# ---------------------------------------------------------------- layout (metres, +Y is forward)
WALL_X = 7.4                  # street-level walls at x = +/-WALL_X
EYE_HOME = (0.0, 90.0, 33.0)
EYE_NEAR = (0.0, 47.0, 29.5)
EYE_R = 13.0                  # eyeball radius

CANOPY_Y = (10.6, 13.9)
CANOPY_EDGE_X = 1.35
CANOPY_Z = 3.15

EYE_HEIGHT = 1.66

# ---------------------------------------------------------------- the world's clock
# When the eye snaps open on you, time stops for everything it is not looking with:
# rain hangs in the air, cloth stops mid-flap. At RELEASE it all falls at once.
FREEZE_START = 10.30
FREEZE_FULL = 10.95
RELEASE = 14.45
FROZEN_RATE = 0.010


def time_rate(t: float) -> float:
    """Seconds of world physics per second of film."""
    if t < FREEZE_START:
        return 1.0
    if t < FREEZE_FULL:
        u = (t - FREEZE_START) / (FREEZE_FULL - FREEZE_START)
        return FROZEN_RATE + (1.0 - FROZEN_RATE) * (1.0 - u) ** 2.4
    if t < RELEASE:
        return FROZEN_RATE
    return min(1.0, FROZEN_RATE + (t - RELEASE) / 0.07)


_WORLD = {}


def world_time(t: float) -> float:
    """Physics seconds elapsed by film time t."""
    if t <= FREEZE_START:
        return t
    key = round(t * 3000)
    if key not in _WORLD:
        n = max(1, int((t - FREEZE_START) * 1500))
        h = (t - FREEZE_START) / n
        _WORLD[key] = FREEZE_START + sum(time_rate(FREEZE_START + (i + 0.5) * h) for i in range(n)) * h
    return _WORLD[key]


def stillness(t: float) -> float:
    """0 while time runs, 1 while it is stopped."""
    return max(0.0, min(1.0, (1.0 - time_rate(t)) / (1.0 - FROZEN_RATE)))
