"""Flight, cameras, light and grade as pure functions of time.

The flight is a smooth path; the plane's attitude comes from the physics of a glider:
the nose follows the velocity (plus angle of attack, which grows when slow) and the
wings bank so that lift supplies the turning force. Small damped wobbles sit on top.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

from world import center_x, landing_point, LEDGE_TOP
from plane import PaperPlane

G = 9.81
UP = np.array([0.0, 1.0, 0.0])
_plane = PaperPlane()


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * t * (t * (t * 6 - 15) + 10)


def mix(a, b, w):
    return a + (b - a) * w


def norm(v):
    return v / max(np.linalg.norm(v), 1e-9)


def shutter(t):
    """Exposure time in seconds. Shorter in the slot, where the walls rush past close up
    and a long exposure would smear the strata away."""
    slot = ss(2.4, 3.2, t) * (1 - ss(8.2, 9.8, t))
    return 1.0 / mix(190.0, 330.0, slot)


def noise1(t, seed):
    """Smooth deterministic wobble in -1..1."""
    r = np.random.default_rng(seed)
    f = r.uniform(0.7, 1.3, 3)
    p = r.uniform(0, 6.28, 3)
    return float(0.55 * np.sin(t * 2 * np.pi * f[0] + p[0]) + 0.3 * np.sin(t * 2 * np.pi * 1.93 * f[1] + p[1])
                 + 0.15 * np.sin(t * 2 * np.pi * 3.7 * f[2] + p[2]))


def frame_from(forward, up_hint, roll=0.0):
    z = norm(forward)
    x = norm(np.cross(up_hint, z))
    y = np.cross(z, x)
    R = np.stack([x, y, z], 1)
    if roll:
        R = Rotation.from_rotvec(z * roll).as_matrix() @ R
    return R


# ---------------------------------------------------------------- rest poses
def resting_pose(pos_xz, ground, yaw, lean):
    """Settle the dart on its keel and one wingtip."""
    R = Rotation.from_euler("YXZ", [yaw, np.radians(6.4), lean]).as_matrix()
    low = (_plane.rest @ R.T)[:, 1].min()
    return np.array([pos_xz[0], ground - low + 0.0008, pos_xz[1]]), R


LEDGE_POS, LEDGE_R = resting_pose((0.0, 0.72), LEDGE_TOP + 0.004, np.radians(-9), np.radians(-24))
L = landing_point()
ROCK_TOP = 0.322
LAND_POS, LAND_R = resting_pose((L[0] - 0.02, L[2] + 0.02), ROCK_TOP + 0.004, np.radians(100), np.radians(-26))


# ---------------------------------------------------------------- flight path
def _cx(z, off):
    return float(center_x(z)) + off


_LIFT = 1.28
_keys = [
    (_LIFT, LEDGE_POS),
    (1.62, LEDGE_POS + [0.004, 0.075, 0.075]),
    (2.05, [0.015, 24.27, 1.22]),
    (2.50, [0.05, 24.34, 2.35]),
    (3.00, [0.10, 24.12, 4.05]),
    (3.70, [_cx(8.4, 0.10), 22.35, 8.4]),
    (4.60, [_cx(15.6, -0.25), 18.55, 15.6]),
    (5.50, [_cx(23.6, 0.30), 14.30, 23.6]),
    (6.45, [_cx(32.4, -0.28), 10.55, 32.4]),
    (7.45, [_cx(41.8, 0.22), 7.10, 41.8]),
    (8.45, [_cx(51.0, -0.20), 4.25, 51.0]),
    (9.40, [_cx(59.6, 0.05), 2.05, 59.6]),
    (10.35, [_cx(68.0, 0.45), 0.70, 68.0]),
    (11.25, [_cx(75.6, 0.25), 0.335, 75.6]),
    (12.20, [_cx(83.6, -0.30), 0.315, 83.6]),
    (13.15, [_cx(91.6, 0.10), 0.325, 91.6]),
    (13.90, [_cx(97.8, 0.35), 0.52, 97.8]),
    (14.55, [_cx(102.7, 0.30), 1.75, 102.7]),
    (15.20, [_cx(106.8, 0.40), 4.05, 106.8]),
    (15.80, [_cx(109.2, 1.05), 5.75, 109.2]),
    (16.40, [_cx(109.0, 2.15), 6.50, 109.0]),
    (17.10, [_cx(106.4, 2.75), 6.30, 106.4]),
    (18.05, [_cx(101.0, 2.85), 5.35, 101.0]),
]
_kt = np.array([k[0] for k in _keys])
_kp = np.array([k[1] for k in _keys], float)
_path = CubicSpline(_kt, _kp, bc_type=((1, np.zeros(3)), (2, np.zeros(3))))

_land_keys = [
    (17.75, LAND_POS + [-0.84, 0.44, 0.26]),
    (18.15, LAND_POS + [-0.34, 0.19, 0.11]),
    (18.55, LAND_POS + [-0.12, 0.062, 0.042]),
    (18.88, LAND_POS + [-0.024, 0.006, 0.009]),
    (19.15, LAND_POS + [0.0, 0.0, 0.0]),
]
_lt = np.array([k[0] for k in _land_keys])
_land = CubicSpline(_lt, np.array([k[1] for k in _land_keys], float), bc_type=((2, np.zeros(3)), (1, np.zeros(3))))


def path_pos(t):
    return _path(np.clip(t, _kt[0], _kt[-1])) if t > _LIFT else LEDGE_POS.copy()


def path_vel(t):
    return _path(np.clip(t, _LIFT, _kt[-1]), 1)


def _smoothed(fn, t, w, n=9):
    ts = np.linspace(t - w, t + w, n)
    wt = np.hanning(n + 2)[1:-1]
    return sum(fn(x) * k for x, k in zip(ts, wt)) / wt.sum()


def flight_attitude(t):
    v = _smoothed(path_vel, max(t, _LIFT + 0.25), 0.16)
    a = _smoothed(lambda x: _path(np.clip(x, _LIFT, _kt[-1]), 2), max(t, _LIFT + 0.4), 0.30)
    speed = max(np.linalg.norm(v), 0.5)
    fwd = v / speed
    lift = a + UP * G
    lift = lift - fwd * np.dot(lift, fwd)
    level = norm(UP - fwd * np.dot(UP, fwd))
    side = np.cross(level, fwd)
    bank = np.arctan2(np.dot(lift, side), max(np.dot(lift, level), 2.5))
    bank = np.clip(bank * 0.95, -1.15, 1.15)
    aoa = np.clip(0.045 + 1.6 / (speed * speed), 0.0, 0.22)
    wob = ss(1.5, 2.2, t)
    roll = bank + (0.085 * noise1(t * 1.35, 3) + 0.030 * noise1(t * 3.1, 4)) * wob
    # extra rocking right after launch, damping out
    roll += 0.22 * np.exp(-max(t - 1.7, 0) * 1.8) * np.sin((t - 1.7) * 9.0) * ss(1.5, 1.9, t)
    R = frame_from(fwd, level, roll)
    pitch = aoa + 0.032 * noise1(t * 1.1, 5) * wob + 0.07 * np.exp(-max(t - 2.0, 0) * 1.4) * np.sin((t - 2.0) * 7.5) * ss(1.9, 2.1, t)
    yaw = 0.028 * noise1(t * 0.85, 6) * wob
    return R @ Rotation.from_euler("YX", [yaw, -pitch]).as_matrix()


def _blend_rot(a, b, w):
    qa = Rotation.from_matrix(a)
    d = (Rotation.from_matrix(b) * qa.inv()).as_rotvec()
    return (Rotation.from_rotvec(d * w) * qa).as_matrix()


def plane_pose(t, shot):
    """Position and 3x3 rotation of the plane."""
    if shot == "land":
        if t >= 19.15:
            p, R = LAND_POS.copy(), LAND_R.copy()
            # settle: a last small rock onto the wingtip, then breeze
            rock = 0.10 * np.exp(-(t - 19.15) * 7.0) * np.sin((t - 19.15) * 21.0)
            rock += 0.006 * noise1(t * 2.3, 11) * ss(19.4, 19.7, t)
            R = Rotation.from_rotvec(R[:, 2] * rock).as_matrix() @ R
            return p, R
        p = _land(max(t, _lt[0]))
        v = _land(np.clip(t, _lt[0], 18.9), 1)
        fwd = norm(np.array([v[0], v[1] * 0.45, v[2]]))
        fly = frame_from(fwd, UP, 0.10 * noise1(t * 2.1, 8) * (1 - ss(18.5, 18.85, t)))
        flare = np.radians(15) * ss(18.25, 18.7, t)
        fly = fly @ Rotation.from_euler("X", -flare).as_matrix()
        w = ss(18.72, 19.15, t)
        R = _blend_rot(fly, LAND_R, w)
        # keep the lowest corner out of the rock
        low = (_plane.rest @ R.T)[:, 1].min()
        p = p.copy()
        p[1] = max(p[1], ROCK_TOP + 0.004 - low + 0.0008) if t > 18.7 else p[1]
        hop = 0.012 * np.sin(np.pi * np.clip((t - 18.9) / 0.16, 0, 1))
        p[1] += hop
        return p, R

    # resting, shaken by the gust, then flying
    shake = ss(0.62, 1.0, t) * (1 - ss(1.30, 1.55, t))
    rest_R = Rotation.from_rotvec(LEDGE_R[:, 2] * (0.13 * shake * np.sin(t * 43.0) * (0.5 + 0.5 * np.sin(t * 11.0)) + 0.10 * ss(0.9, 1.35, t))).as_matrix() @ LEDGE_R
    rest_R = Rotation.from_rotvec(LEDGE_R[:, 0] * (-0.12 * ss(0.95, 1.4, t) - 0.03 * shake * np.sin(t * 31.0))).as_matrix() @ rest_R
    rest_p = LEDGE_POS + np.array([0.0016 * shake * np.sin(t * 37.0), 0.012 * ss(1.0, 1.32, t), 0.010 * ss(0.8, 1.3, t)])
    if t <= _LIFT:
        return rest_p, rest_R
    p = path_pos(t) + (rest_p - LEDGE_POS) * (1 - ss(_LIFT, 1.9, t))
    # turbulence
    amp = 0.016 * ss(1.8, 3.0, t)
    p = p + np.array([noise1(t * 1.6, 21), noise1(t * 1.9, 22) * 0.7, noise1(t * 1.2, 23) * 0.4]) * amp
    R = _blend_rot(rest_R, flight_attitude(t), ss(_LIFT, 2.0, t))
    # turning climb: bank harder while the camera swings round, so both wings stay readable
    show = -0.70 * ss(14.55, 15.35, t) * (1 - ss(15.65, 16.45, t))
    if show:
        R = Rotation.from_rotvec(R[:, 2] * show).as_matrix() @ R
    return p, R


def flutter_amp(t):
    if t < 18.0:
        a = 0.0004 + 0.0050 * ss(0.65, 1.15, t) - 0.0024 * ss(2.0, 3.2, t)
        a += 0.0010 * ss(4.0, 6.0, t) - 0.0010 * ss(13.8, 15.5, t)
        return a
    return 0.0030 * (1 - ss(18.8, 19.3, t)) + 0.00045


# ---------------------------------------------------------------- cameras
def sun_dir(az, el):
    a, e = np.radians(az), np.radians(el)
    return np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)])


def heading(t, w=0.55):
    t = np.clip(t, 2.4, 14.0)
    v = norm(_smoothed(path_vel, t, w, 13))
    # in the slot the operator looks down the canyon, a little ahead of the plane
    ahead = norm(_smoothed(path_pos, min(t + 1.0, 14.4), 0.3) - _smoothed(path_pos, t - 0.2, 0.3))
    return norm(mix(v, ahead, 0.7 * (1 - ss(9.0, 10.5, t))))


def chase_offset(t):
    """Offset from the plane in (right, up, back) of its smoothed heading, plus aim."""
    keys = np.array([2.2, 3.4, 4.8, 6.0, 7.4, 8.6, 9.6, 10.8, 12.2, 13.4, 14.2])
    # right, up, back, aim right, aim up, aim ahead, vfov
    vals = np.array([
        [0.46, 0.26, 0.74, 0.00, -0.02, 0.15, 48],
        [0.36, 0.33, 0.78, -0.02, -0.06, 0.40, 54],
        [0.24, 0.31, 0.80, -0.02, -0.05, 0.55, 60],
        [-0.20, 0.21, 0.76, 0.03, 0.00, 0.60, 61],
        [-0.10, 0.31, 0.74, 0.02, -0.04, 0.55, 60],
        [0.22, 0.36, 0.86, 0.00, -0.03, 0.70, 58],
        [0.48, 0.34, 0.88, -0.02, -0.12, 0.45, 51],
        [0.50, 0.38, 0.98, -0.02, -0.29, 0.32, 49],
        [0.74, 0.19, 0.94, -0.03, -0.23, 0.22, 44],
        [0.98, 0.24, 0.20, 0.00, -0.23, 0.06, 47],
        [0.80, 0.16, 0.40, 0.00, -0.08, 0.05, 48],
    ])
    s = CubicSpline(keys, vals, bc_type="clamped")
    return s(np.clip(t, keys[0], keys[-1]))


def chase_camera(t):
    p, _ = plane_pose_smooth(t)
    f = heading(t)
    flat = norm(np.array([f[0], 0.0, f[2]]))
    # tilt the rig only part of the way with the dive
    tilt = norm(np.array([flat[0], f[1] * 0.75, flat[2]]))
    right = norm(np.cross(UP, tilt))   # points to +x when flying toward +z
    up = np.cross(tilt, right)
    o = chase_offset(t)
    # a tighter rig in the slot so the plane stays large in the tall frame
    near = 1.0 - 0.13 * ss(3.0, 4.0, t) * (1 - ss(8.0, 9.5, t))
    pos = p + (right * o[0] + up * o[1] - tilt * o[2]) * near
    aim = p + right * o[3] + up * o[4] + tilt * o[5]
    # in the slot, point the lens down the canyon so both walls frame the plane
    w = ss(2.9, 3.9, t) * (1 - ss(8.4, 10.0, t))
    if w > 0:
        to_plane = norm(p - pos)
        to_far = norm(_smoothed(path_pos, min(t + 0.85, 14.0), 0.25) - pos)
        look_dir = norm(mix(to_plane, to_far, 0.62) + up * 0.075)
        aim = mix(aim, pos + look_dir * np.linalg.norm(aim - pos), w)
    return pos, aim, o[6]


def plane_pose_smooth(t):
    # cameras follow the path without the small turbulence, which keeps them steady
    p = path_pos(t)
    return p, None


def ledge_camera(t):
    push = ss(0.0, 1.5, t)
    pos = LEDGE_POS + mix(np.array([0.50, 0.170, -0.40]), np.array([0.42, 0.140, -0.33]), push)
    aim = LEDGE_POS + np.array([-0.064, 0.055, 0.069])
    return pos, aim, 41.0


def camera(t, shot):
    if shot == "land":
        k = ss(18.0, 20.0, t)
        pos = L * [1, 0, 1] + mix(np.array([0.265, 0.722, -0.815]), np.array([0.208, 0.648, -0.658]), k)
        aim = LAND_POS + mix(np.array([-0.075, 0.165, 0.06]), np.array([-0.035, 0.125, 0.03]), k)
        return pos, aim, 37.0
    # shot "flight": ledge close-up, follow off the edge, chase, river, climb
    lp, la, lf = ledge_camera(min(t, 1.5))
    if t < 1.3:
        return lp, la, lf
    # aim follows the plane as it lifts; the rig leaves the ledge shortly after
    pp = path_pos(t)
    follow_aim = la + (pp - LEDGE_POS) * 1.0 + np.array([0.02, -0.01, -0.03]) * ss(1.3, 2.0, t)
    aim_a = mix(la, follow_aim, ss(1.3, 2.0, t))
    pos_a = lp + (pp - LEDGE_POS) * ss(1.5, 2.8, t) * ss(1.4, 2.4, t)
    pos_a[1] = max(pos_a[1], LEDGE_TOP + 0.14 + 0.1 * ss(1.8, 2.8, t))
    if t < 2.0:
        return pos_a, aim_a, lf
    cp, ca, cf = chase_camera(t)
    w = ss(2.0, 3.5, t)
    pos, aim, fov = mix(pos_a, cp, w), mix(aim_a, ca, w), mix(lf, cf, w)
    if t > 13.7:
        # swing round to the front, with the sun behind the plane and shining through it
        p = path_pos(t)
        s = sun_dir(*SUN_CLIMB)
        right = norm(np.cross(s, UP))          # screen right when looking along s
        upv = np.cross(right, s)
        # the sun starts hidden behind the paper, then breaks out past the left wing
        ang = np.radians(mix(2.0, 12.5, ss(15.45, 16.9, t)))
        to_plane = norm(s + (right * 0.74 - upv * 0.67) * np.tan(ang))
        dist = mix(0.88, 0.66, ss(15.8, 18.0, t))
        start = pos - p
        w = ss(13.8, 16.1, t)
        d = norm(mix(norm(start), -to_plane, w))
        pos = p + d * mix(np.linalg.norm(start), dist, w)
        aim_front = (s - to_plane) * dist * 0.42
        aim = p + mix(aim - p, aim_front, ss(13.8, 15.4, t))
        fov = mix(fov, 43.0, ss(14.2, 16.4, t))
    return pos, aim, fov


# ---------------------------------------------------------------- light and look
SUN_RIVER = (82.0, 59.0)
SUN_CLIMB = (-12.0, 33.0)
_LOOK = {
    #        az     el    sun colour              sunI  sky   fog     dust    fill  exp   bloom  flare clouds turb
    "rim":   (-57.0, 9.6, (1.00, 0.58, 0.28), 19.0, 0.95, 0.0013, 0.000, 0.9, 0.66, 0.062, 0.75, 1.0, 2.2),
    "slot":  (40.0, 55.0, (1.00, 0.74, 0.48), 30.0, 1.15, 0.0008, 0.0138, 1.6, 0.86, 0.055, 0.30, 0.7, 1.8),
    "river": (SUN_RIVER[0], SUN_RIVER[1], (1.00, 0.74, 0.50), 20.0, 1.00, 0.0016, 0.000, 1.2, 0.72, 0.040, 0.70, 1.0, 2.0),
    "sky":   (SUN_CLIMB[0], SUN_CLIMB[1], (1.00, 0.70, 0.43), 19.0, 0.95, 0.0010, 0.000, 1.2, 0.54, 0.065, 1.00, 1.0, 2.0),
    "land":  (-20.0, 13.2, (1.00, 0.57, 0.26), 23.0, 1.05, 0.0015, 0.000, 1.7, 0.70, 0.052, 0.70, 1.0, 2.2),
}


def _lerp_look(a, b, w):
    out = []
    for x, y in zip(_LOOK[a], _LOOK[b]):
        out.append(tuple(mix(np.array(x), np.array(y), w)) if isinstance(x, tuple) else mix(x, y, w))
    return out


def look(t, shot):
    if shot == "land":
        v = _LOOK["land"]
    elif t < 2.2:
        v = _LOOK["rim"]
    elif t < 6.5:
        v = _lerp_look("rim", "slot", ss(2.3, 4.3, t))
    elif t < 13.4:
        v = _lerp_look("slot", "river", ss(7.2, 10.4, t))
    else:
        v = _lerp_look("river", "sky", ss(13.45, 14.6, t))
    az, el, col, sunI, sky, fog, dust, fill, exp, bloom, flare, clouds, turb = v
    in_slot = 0.0 if shot == "land" else ss(2.6, 3.8, t) * (1 - ss(9.6, 11.0, t))
    paper_fill = 0.12 + 2.75 * in_slot + (0.0 if shot == "land" else 1.7 * ss(7.6, 8.4, t) * (1 - ss(9.3, 10.3, t)) + 0.30 * ss(13.3, 14.0, t) * (1 - ss(14.8, 15.6, t)))
    if shot == "land":
        paper_fill = 0.20
    return dict(sun=sun_dir(az, el), sun_color=np.array(col) * sunI, sky=sky, fog=fog, dust=dust, fill=fill,
                paper_fill=paper_fill, shaft_boost=3.0,
                exposure=exp, bloom=bloom, flare=flare, clouds=clouds, turbidity=turb)


def lens(t, shot, pos, plane_p):
    """Focus distance and aperture radius in metres."""
    d = float(np.linalg.norm(plane_p - pos))
    if shot == "land":
        return d + 0.005, 0.0085
    if t < 2.0:
        d0 = float(np.linalg.norm(LEDGE_POS + [0.02, 0.01, 0.02] - pos))
        return mix(d0, d, ss(1.3, 1.9, t)), mix(0.0064, 0.0058, ss(1.3, 2.0, t))
    # deep focus through the slot and the reveal, or the canyon reads as a miniature
    ap = mix(0.0058, 0.0021, ss(2.4, 3.6, t))
    ap = mix(ap, 0.0044, ss(9.6, 11.2, t))
    ap = mix(ap, 0.0048, ss(14.5, 16.0, t))
    return d, ap


def shot_of(t):
    return "land" if t >= 18.0 - 1e-6 else "flight"


def state(t):
    shot = shot_of(t)
    out = dict(t=t, shot=shot, shutter=float(shutter(t)))
    for k, tt in (("0", t - out["shutter"] / 2), ("1", t + out["shutter"] / 2)):
        p, R = plane_pose(tt, shot)
        pos, aim, fov = camera(tt, shot)
        # barely-there operator drift, much smaller in the held last shot
        amp = 0.0016 if shot == "land" else 0.0030
        aim = aim + np.array([noise1(tt * 0.45, 31), noise1(tt * 0.55, 32), 0.0]) * amp
        focus, aperture = lens(tt, shot, pos, p)
        fwd = norm(aim - pos)
        roll = 0.0
        if shot == "flight":
            lean = flight_attitude(max(tt, 2.0))[:, 0][1]
            roll = 0.16 * lean * ss(3.0, 4.0, tt) * (1 - ss(14.0, 15.0, tt))
        right = norm(np.cross(fwd, UP))
        up = np.cross(right, fwd)
        c, s = np.cos(roll), np.sin(roll)
        right, up = right * c + up * s, up * c - right * s
        out["plane_p" + k], out["plane_R" + k] = p, R
        out["cam_p" + k], out["cam_r" + k], out["cam_u" + k], out["cam_f" + k] = pos, right, up, fwd
        out["focus" + k] = focus
    out["fov"] = camera(t, shot)[2]
    out["aperture"] = lens(t, shot, camera(t, shot)[0], plane_pose(t, shot)[0])[1]
    out["flutter"] = flutter_amp(t)
    out.update(look(t, shot))
    return out
