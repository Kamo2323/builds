"""Dust motes, gust sand, river spray and the landing puff.

Every particle's position is a pure function of time, so any frame can be rendered on
its own. Each is returned as three float4: (start, radius), (end, gain), (tint, forward).
"""
import numpy as np

from world import center_x, half_width, landing_point, LEDGE_TOP
import anim

DUST = np.array([1.0, 0.82, 0.62])
SAND = np.array([0.90, 0.55, 0.32])
WATER = np.array([0.95, 0.96, 1.0])


class Particles:
    def __init__(self, world):
        r = np.random.default_rng(77)
        # motes filling the slot
        n = 26000
        z = r.uniform(3, 72, n)
        x = center_x(z) + r.uniform(-1, 1, n) * np.minimum(half_width(z), 4.5)
        y = r.uniform(0.1, 27, n)
        self.slot = np.stack([x, y, z], 1)
        # a denser thread of motes along the flight line so the lens passes through them
        m = 9000
        ts = r.uniform(3.0, 9.8, m)
        base = np.array([anim.path_pos(t) for t in ts])
        self.near = base + r.normal(0, 1, (m, 3)) * np.array([0.8, 0.65, 0.5])
        self.slot = np.concatenate([self.slot, self.near])
        self.slot_size = r.uniform(0.0005, 0.0019, len(self.slot)) * (1 + 1.2 * (r.random(len(self.slot)) < 0.02))
        self.slot_phase = r.uniform(0, 6.28, (len(self.slot), 3))
        # motes in the sunrise air above the ledge
        n = 1500
        self.rim = anim.LEDGE_POS + r.uniform([-2.2, -0.5, -0.4], [1.0, 1.2, 3.5], (n, 3))
        self.rim_size = r.uniform(0.00025, 0.0011, n)
        self.rim_phase = r.uniform(0, 6.28, (n, 3))
        # sand lifted off the ledge by the gust
        n = 2600
        self.g_birth = r.uniform(0.55, 2.0, n) ** 1.0
        self.g_pos = np.stack([r.uniform(-0.8, 0.75, n), np.full(n, LEDGE_TOP + 0.004), r.uniform(-0.45, 1.15, n)], 1)
        self.g_vel = np.stack([r.normal(-0.15, 0.20, n), np.abs(r.normal(0.05, 0.24, n)), r.uniform(0.35, 2.3, n)], 1)
        self.g_size = r.uniform(0.00018, 0.00080, n)
        self.g_phase = r.uniform(0, 6.28, n)
        # air over the river
        n = 5000
        z = r.uniform(66, 130, n)
        self.river = np.stack([center_x(z) + r.uniform(-7, 7, n), r.uniform(0.03, 1.0, n) ** 1.7 * 7, z], 1)
        self.river_size = r.uniform(0.0004, 0.0016, n)
        self.river_phase = r.uniform(0, 6.28, (n, 3))
        # spray thrown off the rocks in the current
        rocks = [(x, z, rad) for x, z, rad in world.foam if 68 < z < 128 and rad > 0.12]
        pos, vel, off, life, size = [], [], [], [], []
        for x, z, rad in rocks:
            k = int(160 + 420 * rad)
            a = r.uniform(np.pi * 0.9, np.pi * 2.1, k)
            pos.append(np.stack([x + np.cos(a) * rad * 0.95, np.full(k, 0.01), z + np.sin(a) * rad * 0.95], 1))
            vel.append(np.stack([np.cos(a) * r.uniform(0.0, 0.35, k) + r.normal(0, 0.08, k), r.uniform(0.25, 1.35, k) * min(1.0, 0.45 + rad), r.uniform(0.0, 0.8, k)], 1))
            off.append(r.uniform(0, 1, k))
            life.append(r.uniform(0.18, 0.42, k))
            size.append(r.uniform(0.0010, 0.0040, k))
        self.s_pos, self.s_vel = np.concatenate(pos), np.concatenate(vel)
        self.s_off, self.s_life, self.s_size = np.concatenate(off), np.concatenate(life), np.concatenate(size)
        # fine droplets kicked up under the plane as it skims
        n = 1600
        self.w_birth = r.uniform(10.8, 13.7, n)
        base = np.array([anim.path_pos(t) for t in self.w_birth])
        self.w_pos = base * [1, 0, 1] + r.normal(0, 1, (n, 3)) * [0.075, 0.0, 0.08]
        self.w_vel = np.stack([r.normal(0, 0.28, n), r.uniform(0.15, 0.9, n), r.uniform(0.3, 2.2, n)], 1)
        self.w_size = r.uniform(0.00045, 0.0017, n)
        # puff on touchdown
        n = 900
        a = r.uniform(0, 6.28, n)
        sp = r.uniform(0.03, 0.45, n)
        self.p_pos = anim.LAND_POS * [1, 0, 1] + [0, anim.ROCK_TOP + 0.006, 0] + np.stack([np.cos(a) * 0.05, np.zeros(n), np.sin(a) * 0.05], 1)
        self.p_vel = np.stack([np.cos(a) * sp + 0.18, r.uniform(0.02, 0.28, n), np.sin(a) * sp * 0.8], 1)
        self.p_size = r.uniform(0.00022, 0.0009, n)
        self.p_birth = 18.86 + r.uniform(0, 0.12, n)
        # breeze motes around the landing rock
        n = 900
        Lp = landing_point()
        self.land = Lp + r.uniform([-1.8, 0.05, -1.2], [1.4, 1.4, 2.4], (n, 3))
        self.land_size = r.uniform(0.00018, 0.00075, n)
        self.land_phase = r.uniform(0, 6.28, (n, 3))

    @staticmethod
    def _drift(base, phase, t, wind, swirl):
        return base + np.array(wind) * t + swirl * np.sin(phase + t * np.array([1.3, 1.7, 1.1]))

    def frame(self, state):
        t = state["t"]
        h = state["shutter"] / 2
        cam = 0.5 * (state["cam_p0"] + state["cam_p1"])
        out = []

        low = float(anim.ss(8.5, 10.0, t) * (1 - anim.ss(15.0, 15.45, t)))

        def emit(p0, p1, radius, gain, tint, forward, streak=1.0):
            if not len(p0):
                return
            rows = np.zeros((len(p0), 3, 4), np.float32)
            # express motion relative to the moving camera
            rows[:, 0, :3] = p0 + (cam - state["cam_p0"])
            rows[:, 0, 3] = radius
            rows[:, 1, :3] = p1 + (cam - state["cam_p1"])
            rows[:, 1, 3] = gain
            rows[:, 2, :3] = tint
            rows[:, 2, 3] = forward
            if streak != 1.0:
                mid = 0.5 * (rows[:, 0, :3] + rows[:, 1, :3])
                rows[:, 0, :3] = mid + (rows[:, 0, :3] - mid) * streak
                rows[:, 1, :3] = mid + (rows[:, 1, :3] - mid) * streak
            out.append(rows)

        def drifting(base, phase, size, gain, tint, forward, wind, swirl, radius=14.0):
            keep = np.sum((base + np.array(wind) * t - cam) ** 2, 1) < radius * radius
            b, ph = base[keep], phase[keep]
            p0 = self._drift(b, ph, t - h, wind, swirl)
            p1 = self._drift(b, ph, t + h, wind, swirl)
            d = np.linalg.norm(0.5 * (p0 + p1) - cam, axis=1)
            near = np.clip((d - 0.18) / 0.25, 0, 1)
            sz = size[keep]
            twinkle = 0.65 + 0.35 * np.sin(t * 5.0 + ph[:, 0] * 7)
            emit(p0, p1, sz, (gain * near * twinkle).astype(np.float32), tint, forward)

        if t < 4.5:
            drifting(self.rim, self.rim_phase, self.rim_size, 0.9, DUST, 1.0, (0.03, 0.02, 0.12), 0.03)
            age1 = t + h - self.g_birth
            live = (age1 > 0.012) & (age1 < 1.5)
            if live.any():
                def gp(age):
                    a = np.maximum(age, 0)[:, None]
                    p = self.g_pos[live] + self.g_vel[live] * a
                    p[:, 1] += -0.35 * a[:, 0] ** 2 + 0.05 * np.sin(self.g_phase[live] + a[:, 0] * 9) * a[:, 0]
                    p[:, 0] += 0.06 * np.sin(self.g_phase[live] * 3 + a[:, 0] * 6) * a[:, 0]
                    p[:, 2] += 1.2 * a[:, 0] ** 2
                    return p
                a1 = age1[live]
                fade = np.clip(a1 / 0.15, 0, 1) * np.clip((1.5 - a1) / 0.5, 0, 1)
                emit(gp(a1 - 2 * h), gp(a1), self.g_size[live], (0.70 * fade).astype(np.float32), SAND, 0.6)
        if 2.0 < t < 11.5:
            drifting(self.slot, self.slot_phase, self.slot_size, 1.35, DUST, 1.0, (0.05, -0.035, 0.03), 0.06, 11.0)
        if 8.5 < t < 18.0:
            drifting(self.river, self.river_phase, self.river_size, 0.8, DUST, 1.0, (0.06, 0.015, 0.2), 0.08, 12.0)
        if 8.5 < t < 18.0:
            age = ((t + h) / self.s_life + self.s_off) % 1.0 * self.s_life
            keep = (np.sum((self.s_pos - cam) ** 2, 1) < 22 * 22) & (age > 2 * h)
            if keep.any():
                def sp(a):
                    p = self.s_pos[keep] + self.s_vel[keep] * a[:, None]
                    p[:, 1] -= 0.5 * 9.81 * a ** 2 * 0.55
                    return p
                a = age[keep]
                p1, p0 = sp(a), sp(a - 2 * h)
                gain = np.where(p1[:, 1] > 0.0, 1.25, 0.0).astype(np.float32)
                # water drops stay as beads: long streaks read as scratches on the picture
                emit(p0, p1, self.s_size[keep] * (1 + 0.45 * low), gain * (1 + 0.5 * low), WATER, 0.55, 1 - 0.80 * low)
            aw = t + h - self.w_birth
            live = (aw > 2 * h) & (aw < 0.5)
            if live.any():
                def wp(a):
                    p = self.w_pos[live] + self.w_vel[live] * a[:, None]
                    p[:, 1] = 0.004 + self.w_vel[live][:, 1] * a - 0.5 * 9.81 * 0.5 * a ** 2
                    return p
                a = aw[live]
                p1 = wp(a)
                gain = np.where(p1[:, 1] > 0.0, 0.75 * np.clip((0.5 - a) / 0.2, 0, 1), 0.0).astype(np.float32)
                emit(wp(a - 2 * h), p1, self.w_size[live] * (1 + 0.35 * low), gain * (1 + 0.4 * low), WATER, 0.7, 1 - 0.84 * low)
        if t >= 17.9:
            drifting(self.land, self.land_phase, self.land_size, 0.36, DUST, 1.0, (0.07, 0.01, 0.03), 0.04)
            age1 = t + h - self.p_birth
            live = (age1 > 2 * h) & (age1 < 0.62)
            if live.any():
                def pp(a):
                    a = a[:, None]
                    slow = (1 - np.exp(-3.0 * a)) / 3.0
                    p = self.p_pos[live] + self.p_vel[live] * slow
                    p[:, 1] -= 0.06 * a[:, 0] ** 2
                    p[:, 1] = np.maximum(p[:, 1], anim.ROCK_TOP + 0.004)
                    return p
                a = age1[live]
                fade = np.clip((0.62 - a) / 0.45, 0, 1)
                emit(pp(a - 2 * h), pp(a), self.p_size[live], (0.34 * fade).astype(np.float32), SAND, 0.4)
        if not out:
            return np.zeros((1, 3, 4), np.float32)
        return np.concatenate(out)
