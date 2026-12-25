"""Sand engine: GPU particle state, simulation steps and accumulation rendering."""
from dataclasses import dataclass, field

import moderngl
import numpy as np

import shaders as S


def _norm(v):
    v = np.asarray(v, dtype=np.float64)
    return v / (np.linalg.norm(v) + 1e-12)


def look_at(eye, target, up=(0, 1, 0)):
    f = _norm(np.subtract(target, eye))
    r = _norm(np.cross(f, up))
    u = np.cross(r, f)
    m = np.identity(4)
    m[0, :3], m[1, :3], m[2, :3] = r, u, -f
    m[:3, 3] = -m[:3, :3] @ np.asarray(eye, dtype=np.float64)
    return m


def perspective(fovy, aspect, near, far):
    t = 1.0 / np.tan(fovy / 2)
    m = np.zeros((4, 4))
    m[0, 0] = t / aspect
    m[1, 1] = t
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


def ortho(half, near, far):
    m = np.identity(4)
    m[0, 0] = 1 / half
    m[1, 1] = 1 / half
    m[2, 2] = -2 / (far - near)
    m[2, 3] = -(far + near) / (far - near)
    return m


def gl_mat(m):
    return np.asarray(m, dtype="f4").T.tobytes()


def halton(i, b):
    f, r = 1.0, 0.0
    while i > 0:
        f /= b
        r += f * (i % b)
        i //= b
    return r


@dataclass
class Camera:
    eye: tuple = (0, 14, 12)
    target: tuple = (0, 0, 0)
    fov: float = 34.0
    focus: float = 0.0          # 0 = distance to target
    aperture: float = 0.12      # lens radius in world units
    roll: float = 0.0


@dataclass
class Look:
    key_dir: tuple = (-0.86, 0.29, -0.22)
    key_col: tuple = (3.5, 3.0, 2.45)
    key_soft: float = 0.035
    sky_col: tuple = (0.13, 0.11, 0.27)
    rim_dir: tuple = (0.55, 0.28, -0.80)
    rim_col: tuple = (0.75, 0.55, 1.9)
    violet: tuple = (0.42, 0.25, 1.0)
    sand_a: tuple = (0.66, 0.60, 0.52)
    sand_b: tuple = (0.46, 0.42, 0.62)
    plate_col: tuple = (0.0028, 0.0025, 0.0052)
    bg_col: tuple = (0.0012, 0.0010, 0.0022)
    plate_rough: float = 0.30
    plate_radius: float = 60.0
    glow_gain: float = 1.55
    fog: float = 0.018
    fog_start: float = 26.0
    exposure: float = 1.0
    bloom: float = 0.55
    bloom_thresh: float = 1.05
    vignette: float = 0.55
    grain: float = 0.010
    flash: float = 0.0
    flash_col: tuple = (0.35, 0.22, 0.9)
    fade: float = 1.0
    shadow_half: float = 0.0    # 0 = automatic
    ring_center: tuple = (0, 0, 0)
    ring_radius: float = 0.0
    ring_gain: float = 0.0
    lamps: list = field(default_factory=list)   # [(pos, power, colour)] up to 2


class Engine:
    def __init__(self, width=1920, height=1080, count=1_400_000, shadow=3072, seed=7):
        self.ctx = ctx = moderngl.create_standalone_context(require=460)
        ctx.enable(moderngl.PROGRAM_POINT_SIZE)
        self.w, self.h, self.count = width, height, count
        rng = np.random.default_rng(seed)
        self.rng = rng

        def buf():
            return ctx.buffer(reserve=count * 16, dynamic=True)

        self.b_pos, self.b_prv, self.b_attr = buf(), buf(), buf()
        self.b_vel, self.b_start, self.b_tgt = buf(), buf(), buf()

        self.p_grain = ctx.program(vertex_shader=S.GRAIN_VS, fragment_shader=S.GRAIN_FS)
        self.p_shadow = ctx.program(vertex_shader=S.SHADOW_VS, fragment_shader=S.SHADOW_FS)
        self.p_mesh = ctx.program(vertex_shader=S.MESH_VS, fragment_shader=S.MESH_FS)
        self.p_mshadow = ctx.program(vertex_shader=S.MESH_SHADOW_VS)
        self.p_light = ctx.program(vertex_shader=S.QUAD_VS, fragment_shader=S.LIGHT_FS)
        self.p_down = ctx.program(vertex_shader=S.QUAD_VS, fragment_shader=S.DOWN_FS)
        self.p_up = ctx.program(vertex_shader=S.QUAD_VS, fragment_shader=S.UP_FS)
        self.p_post = ctx.program(vertex_shader=S.QUAD_VS, fragment_shader=S.POST_FS)
        self.p_sim = ctx.compute_shader(S.SIM_CS)

        self.va_grain = ctx.vertex_array(self.p_grain, [])
        self.va_shadow = ctx.vertex_array(self.p_shadow, [])
        self.va_light = ctx.vertex_array(self.p_light, [])
        self.va_down = ctx.vertex_array(self.p_down, [])
        self.va_up = ctx.vertex_array(self.p_up, [])
        self.va_post = ctx.vertex_array(self.p_post, [])

        size = (width, height)
        self.g_albedo = ctx.texture(size, 4, dtype="f1")
        self.g_normal = ctx.texture(size, 4, dtype="f1")
        self.g_depth = ctx.depth_texture(size)
        self.g_world = ctx.texture(size, 4, dtype="f4")
        for t in (self.g_albedo, self.g_normal, self.g_depth, self.g_world):
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.gbuf = ctx.framebuffer([self.g_albedo, self.g_normal, self.g_world], self.g_depth)

        self.shadow_size = shadow
        self.s_key = ctx.depth_texture((shadow, shadow))
        self.s_sky = ctx.depth_texture((shadow, shadow))
        for t in (self.s_key, self.s_sky):
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
            t.compare_func = ""
            t.repeat_x = t.repeat_y = False
        self.f_key = ctx.framebuffer(depth_attachment=self.s_key)
        self.f_sky = ctx.framebuffer(depth_attachment=self.s_sky)

        self.hdr = ctx.texture(size, 4, dtype="f4")
        self.f_hdr = ctx.framebuffer([self.hdr])
        self.mips, self.fmips, self.ups, self.fups = [], [], [], []
        w, h = width // 2, height // 2
        for _ in range(6):
            t = ctx.texture((max(w, 2), max(h, 2)), 4, dtype="f2")
            t.repeat_x = t.repeat_y = False
            self.mips.append(t)
            self.fmips.append(ctx.framebuffer([t]))
            u = ctx.texture(t.size, 4, dtype="f2")
            u.repeat_x = u.repeat_y = False
            self.ups.append(u)
            self.fups.append(ctx.framebuffer([u]))
            w //= 2
            h //= 2
        self.out = ctx.texture(size, 3, dtype="f1")
        self.f_out = ctx.framebuffer([self.out])
        self.overlay = ctx.texture(size, 4, dtype="f1")
        self.overlay.write(np.zeros((height, width, 4), np.uint8).tobytes())
        self.overlay_gain = 0.0
        self.meshes = []        # dicts: vao, shadow_vao, model, legend, press
        self.frame_index = 0

    # ------------------------------------------------------------ state
    def upload(self, pos=None, attr=None, vel=None, start=None, tgt=None, prv=None):
        for data, b in ((pos, self.b_pos), (attr, self.b_attr), (vel, self.b_vel),
                        (start, self.b_start), (tgt, self.b_tgt), (prv, self.b_prv)):
            if data is not None:
                b.write(np.ascontiguousarray(data, dtype="f4").tobytes())

    def read(self, which="pos"):
        b = {"pos": self.b_pos, "attr": self.b_attr, "vel": self.b_vel,
             "tgt": self.b_tgt, "start": self.b_start}[which]
        return np.frombuffer(b.read(), dtype="f4").reshape(-1, 4).copy()

    def init_scatter(self, radius=0.028, half=(17.0, 10.0)):
        n, rng = self.count, self.rng
        pos = np.zeros((n, 4), "f4")
        pos[:, 0] = rng.uniform(-half[0], half[0], n)
        pos[:, 2] = rng.uniform(-half[1], half[1], n)
        pos[:, 3] = radius * np.exp(rng.normal(0, 0.22, n))
        pos[:, 1] = pos[:, 3]
        attr = np.zeros((n, 4), "f4")
        attr[:, 0] = rng.random(n)
        attr[:, 1] = rng.random(n) ** 2.4
        zero = np.zeros((n, 4), "f4")
        self.upload(pos=pos, attr=attr, vel=zero, start=zero, tgt=pos, prv=pos)

    def step(self, mode, dt, t, substeps=4, **u):
        """Advance the simulation by dt. Previous positions keep the frame start."""
        p = self.p_sim
        for i, b in enumerate((self.b_pos, self.b_prv, self.b_attr, self.b_vel,
                               self.b_start, self.b_tgt)):
            b.bind_to_storage_buffer(i)
        defaults = dict(loud=0.0, t0=0.0, arc=0.0, swirl=0.0, spring=20.0, damp=8.0,
                        glowDecay=5.0, jitter=1.0, lift=8.0, modeA=(3, 5, -1, 0.1),
                        modeB=(3, 5, -1, 0.1), blend=0.0, center=(0, 0, 0),
                        headPivot=(0, 0, 0), beakPivot=(0, 0, 0), headAng=0.0, beakAng=0.0,
                        waveOrigin=(0, 0, 0), waveRight=(1, 0, 0), waveUp=(0, 1, 0),
                        waveSpeed=6.0, waveLife=1.1, waveSize=0.03,
                        formCenter=(0, 5, 0), formAxis=(0, 1, 0), formSpin=0.0, formPulse=0.0,
                        asmCenter=(0, 0, 0), asmBias=0.0, asmLift=0.0, asmGlow=0.5, tailPivot=(0, 0, 0),
                        shoulder=(0, 0, 0), tailAng=0.0, wingAng=0.0, bounce=0.0, waveDrift=(0, 0, 0), waveStyle=0, waveAhead=(1, 0, 0))
        waves = list(u.pop("waveT", []))[-16:]
        env = u.pop("waveEnv", None)
        if env is not None:
            key = "waveEnv" if "waveEnv" in p else "waveEnv[0]"
            if key in p:
                p[key].value = [float(x) for x in env]
        defaults.update(u)
        for k, v in defaults.items():
            if k in p:
                p[k].value = tuple(v) if isinstance(v, (tuple, list)) else v
        if "waveT[0]" in p or "waveT" in p:
            key = "waveT" if "waveT" in p else "waveT[0]"
            p[key].value = [float(x) for x in waves] + [-100.0] * (16 - len(waves))
        p["mode"].value = mode
        p["count"].value = self.count
        sdt = dt / substeps
        keep = self.ctx.buffer(reserve=self.b_pos.size)
        self.ctx.copy_buffer(keep, self.b_pos)
        for s in range(substeps):
            self.frame_index += 1
            p["frame"].value = self.frame_index
            p["dt"].value = sdt
            p["t"].value = t - dt + sdt * (s + 1)
            p.run((self.count + 255) // 256)
            self.ctx.memory_barrier()
        self.ctx.copy_buffer(self.b_prv, keep)
        keep.release()

    # ------------------------------------------------------------ render
    def render(self, cam: Camera, look: Look, samples=32, shutter=0.55, frame_seed=0):
        ctx = self.ctx
        eye = np.asarray(cam.eye, np.float64)
        tgt = np.asarray(cam.target, np.float64)
        fwd = _norm(tgt - eye)
        up = np.array([0.0, 1.0, 0.0])
        if abs(np.dot(fwd, up)) > 0.995:
            up = np.array([0.0, 0.0, -1.0])
        right = _norm(np.cross(fwd, up))
        upv = np.cross(right, fwd)
        if cam.roll:
            c, s = np.cos(cam.roll), np.sin(cam.roll)
            right, upv = c * right + s * upv, -s * right + c * upv
        focus = cam.focus or float(np.linalg.norm(tgt - eye))
        fovy = np.radians(cam.fov)
        aspect = self.w / self.h
        dist = float(np.linalg.norm(tgt - eye))
        half = look.shadow_half or max(4.0, dist * np.tan(fovy / 2) * aspect * 1.25)
        centre = np.array([tgt[0], 0.0, tgt[2]])

        self.f_hdr.use()
        self.f_hdr.clear(0, 0, 0, 0)
        rng = np.random.default_rng(frame_seed * 7919 + 13)
        rot = rng.random(2)

        for i in range(samples):
            # low-discrepancy lens, pixel and time samples
            hx = (halton(i + 1, 2) + rot[0]) % 1.0
            hy = (halton(i + 1, 3) + rot[1]) % 1.0
            lr = np.sqrt((halton(i + 1, 5) + rot[0]) % 1.0)
            lt = 2 * np.pi * ((halton(i + 1, 7) + rot[1]) % 1.0)
            lx, ly = lr * np.cos(lt) * cam.aperture, lr * np.sin(lt) * cam.aperture
            tu = 1.0 - shutter * ((i + rng.random()) / samples)

            e = eye + right * lx + upv * ly
            V = np.identity(4)
            V[0, :3], V[1, :3], V[2, :3] = right, upv, -fwd
            V[:3, 3] = -V[:3, :3] @ e
            P = perspective(fovy, aspect, 0.15, 160.0)
            P[0, 2] = -lx * P[0, 0] / focus + (hx - 0.5) * 2.0 / self.w
            P[1, 2] = -ly * P[1, 1] / focus + (hy - 0.5) * 2.0 / self.h
            VP = P @ V
            # grains are seen from the lens centre and blur per grain instead
            Vc = V.copy()
            Vc[:3, 3] = -Vc[:3, :3] @ eye
            Pc = perspective(fovy, aspect, 0.15, 160.0)
            Pc[0, 2] = (hx - 0.5) * 2.0 / self.w
            Pc[1, 2] = (hy - 0.5) * 2.0 / self.h

            # light samples
            kd = _norm(np.asarray(look.key_dir) + rng.normal(0, look.key_soft, 3))
            a, b = rng.random(), rng.random()
            sr, sp = np.sqrt(a) * 0.93, 2 * np.pi * b
            sd = _norm([sr * np.cos(sp), np.sqrt(max(1 - sr * sr, 0.0)), sr * np.sin(sp)])
            lights = []
            for direction, fbo in ((kd, self.f_key), (sd, self.f_sky)):
                lup = (0, 0, -1) if direction[1] > 0.99 else (0, 1, 0)
                LV = look_at(centre + direction * 60.0, centre, lup)
                jit = (rng.random(2) - 0.5) * 2.0 / self.shadow_size
                LP = ortho(half, 20.0, 110.0)
                LP[0, 3] += jit[0]
                LP[1, 3] += jit[1]
                LVP = LP @ LV
                lights.append(LVP)
                fbo.use()
                fbo.clear(depth=1.0)
                ctx.enable(moderngl.DEPTH_TEST)
                self.b_pos.bind_to_storage_buffer(0)
                self.b_prv.bind_to_storage_buffer(1)
                self.p_shadow["VP"].write(gl_mat(LVP))
                self.p_shadow["u_shutter"].value = tu
                self.p_shadow["u_pxPerUnit"].value = self.shadow_size / (2 * half)
                self.va_shadow.render(moderngl.POINTS, vertices=self.count)
                for m in self.meshes:
                    self.p_mshadow["VP"].write(gl_mat(LVP))
                    self.p_mshadow["M"].write(gl_mat(m["model"]))
                    m["shadow_vao"].render()

            self.gbuf.use()
            self.gbuf.clear(0, 0, 0, 0, depth=1.0)
            ctx.enable(moderngl.DEPTH_TEST)
            self.b_pos.bind_to_storage_buffer(0)
            self.b_prv.bind_to_storage_buffer(1)
            self.b_attr.bind_to_storage_buffer(2)
            self.p_grain["V"].write(gl_mat(Vc))
            self.p_grain["Pm"].write(gl_mat(Pc))
            self.p_grain["u_shutter"].value = tu
            self.p_grain["u_height"].value = float(self.h)
            self.p_grain["u_aperture"].value = float(cam.aperture)
            self.p_grain["u_focus"].value = float(focus)
            self.p_grain["u_sample"].value = int(i + (frame_seed % 977) * samples)
            self.p_grain["u_eye"].value = tuple(map(float, eye))
            self.va_grain.render(moderngl.POINTS, vertices=self.count)
            for m in self.meshes:
                self.p_mesh["V"].write(gl_mat(V))
                self.p_mesh["Pm"].write(gl_mat(P))
                self.p_mesh["M"].write(gl_mat(m["model"]))
                self.p_mesh["u_press"].value = m.get("press", 0.0)
                m["legend"].use(0)
                m["vao"].render()

            self.f_hdr.use()
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = moderngl.ONE, moderngl.ONE
            L = self.p_light
            for unit, (name, tex) in enumerate((("g_albedo", self.g_albedo), ("g_normal", self.g_normal),
                                                ("g_depth", self.g_depth), ("s_key", self.s_key),
                                                ("s_sky", self.s_sky), ("g_world", self.g_world))):
                tex.use(unit)
                if name in L:
                    L[name].value = unit
            values = dict(
                eye=tuple(e), keyDir=tuple(kd), keyCol=look.key_col, skyDir=tuple(sd),
                skyCol=look.sky_col, rimDir=tuple(_norm(look.rim_dir)), rimCol=look.rim_col,
                violet=look.violet, sandA=look.sand_a, sandB=look.sand_b, plateCol=look.plate_col,
                bgCol=look.bg_col, weight=1.0 / samples, plateRough=look.plate_rough,
                plateRadius=look.plate_radius, glowGain=look.glow_gain, exposureFog=look.fog,
                fogDist=look.fog_start, ringCenter=look.ring_center, ringRadius=look.ring_radius,
                ringGain=look.ring_gain)
            for k, v in values.items():
                if k in L:
                    L[k].value = tuple(float(x) for x in v) if isinstance(v, (tuple, list)) else float(v)
            L["invVP"].write(gl_mat(np.linalg.inv(VP)))
            L["keyVP"].write(gl_mat(lights[0]))
            L["skyVP"].write(gl_mat(lights[1]))
            lamps = list(look.lamps)[:2] + [((0, 0, 0), 0.0, (0, 0, 0))] * (2 - min(len(look.lamps), 2))
            if "lampPos" in L:
                L["lampPos"].value = [tuple(map(float, (*p, w))) for p, w, _ in lamps]
                L["lampCol"].value = [tuple(map(float, c)) for _, _, c in lamps]
            self.va_light.render(moderngl.TRIANGLES, vertices=3)
            ctx.disable(moderngl.BLEND)
        return self._post(look, frame_seed)

    def _post(self, look, frame_seed):
        ctx = self.ctx
        ctx.disable(moderngl.DEPTH_TEST)
        src = self.hdr
        for i, (tex, fbo) in enumerate(zip(self.mips, self.fmips)):
            fbo.use()
            src.use(0)
            self.p_down["src"].value = 0
            self.p_down["thresh"].value = look.bloom_thresh if i == 0 else 0.0
            self.va_down.render(moderngl.TRIANGLES, vertices=3)
            src = tex
        cur = self.mips[-1]
        for i in range(len(self.mips) - 2, -1, -1):
            self.fups[i].use()
            self.mips[i].use(0)
            self.p_down["src"].value = 0
            self.p_down["thresh"].value = 0.0
            self.va_down.render(moderngl.TRIANGLES, vertices=3)
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = moderngl.ONE, moderngl.ONE
            cur.use(0)
            self.p_up["src"].value = 0
            self.va_up.render(moderngl.TRIANGLES, vertices=3)
            ctx.disable(moderngl.BLEND)
            cur = self.ups[i]
        self.f_out.use()
        P = self.p_post
        self.hdr.use(0)
        cur.use(1)
        self.overlay.use(2)
        P["hdr"].value, P["bloom"].value, P["overlay"].value = 0, 1, 2
        for k, v in dict(exposure=look.exposure, bloomGain=look.bloom / 3.0, vig=look.vignette,
                         grain=look.grain, frameSeed=float(frame_seed % 100000),
                         overlayGain=self.overlay_gain, flash=look.flash, fade=look.fade).items():
            if k in P:
                P[k].value = float(v)
        if "flashCol" in P:
            P["flashCol"].value = tuple(map(float, look.flash_col))
        self.va_post.render(moderngl.TRIANGLES, vertices=3)
        data = self.f_out.read(components=3, alignment=1)
        return np.frombuffer(data, np.uint8).reshape(self.h, self.w, 3)[::-1]
