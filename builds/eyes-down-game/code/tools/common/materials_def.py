"""One registry for every surface. Blender previews and the Unreal material builder both read it.

Each mesh face is assigned a key from here; the key becomes the FBX material slot name.
`master` picks the Unreal parent material, the other fields are its parameters.

tex      base name in source_assets/textures (T_<tex>_C / _N / _D)
tint     linear multiply on the colour
tile     metres covered by one texture repeat (world-aligned projection)
rough    (wet, dry) roughness
"""

SURF = "surface"


def surface(tex, tint, tile, rough, metal=0.0, wet=1.0, normal=1.0, spec=0.5):
    return dict(master=SURF, tex=tex, tint=tint, tile=tile, rough=rough, metal=metal, wet=wet, normal=normal,
                spec=spec)


def flat(color, rough, metal=0.0, spec=0.5, wet=0.6, tex_normal="concrete", normal=0.25, tile=1.0):
    return dict(master="flat", color=color, rough=rough, metal=metal, spec=spec, wet=wet, tex_normal=tex_normal,
                normal=normal, tile=tile)


def emissive(color, strength, tex=None, flicker=0.0):
    return dict(master="emissive", color=color, strength=strength, tex=tex, flicker=flicker)


def card(tex, strength, roughness=0.12):
    """A printed or lit picture mapped by UV."""
    return dict(master="card", tex=tex, strength=strength, rough=roughness)


MATERIALS = {
    # ---- masonry and metal
    "concrete":      surface("concrete", (0.56, 0.60, 0.63), 3.6, (0.16, 0.74), normal=1.0),
    "concrete_pale": surface("concrete", (0.88, 0.92, 0.94), 2.6, (0.18, 0.70), normal=0.8),
    "concrete_dark": surface("concrete", (0.26, 0.29, 0.32), 4.4, (0.20, 0.78), normal=0.9),
    "iron":          surface("rust", (0.28, 0.30, 0.33), 2.6, (0.16, 0.48), metal=0.85, normal=0.9),
    "rust":          surface("rust", (0.62, 0.55, 0.50), 2.0, (0.20, 0.60), metal=0.65, normal=1.1),
    "cradle_iron":   surface("rust", (0.20, 0.21, 0.24), 7.0, (0.16, 0.45), metal=0.85, normal=1.2),
    "cradle_rust":   surface("rust", (0.55, 0.46, 0.41), 5.0, (0.20, 0.52), metal=0.7, normal=1.3),
    "tile":          surface("tile", (0.70, 0.82, 0.82), 1.6, (0.07, 0.30), wet=0.7, normal=1.0),
    "tile_dark":     surface("tile", (0.22, 0.28, 0.30), 1.6, (0.06, 0.28), wet=0.7, normal=1.0),
    "paving":        surface("paving", (0.62, 0.66, 0.70), 3.0, (0.05, 0.50), normal=1.1),
    "floor_stone":   surface("floor", (0.34, 0.36, 0.39), 4.5, (0.05, 0.42), normal=1.2),
    "wood":          surface("tarp", (0.30, 0.19, 0.11), 1.1, (0.28, 0.62), wet=0.2, normal=0.6),
    "cardboard":     surface("tarp", (0.34, 0.24, 0.14), 0.9, (0.45, 0.85), wet=0.5, normal=0.5),
    "tarp":          surface("tarp", (0.40, 0.46, 0.46), 2.0, (0.12, 0.45), normal=1.3),
    "plaster":       surface("concrete", (0.62, 0.55, 0.46), 2.2, (0.35, 0.80), wet=0.15, normal=0.7),

    # ---- plain
    "black":         flat((0.004, 0.005, 0.006), 0.75, normal=0.0),
    "cable":         flat((0.008, 0.008, 0.009), 0.30),
    "rubber":        flat((0.007, 0.007, 0.008), 0.24, spec=0.6),
    "shutter":       flat((0.050, 0.058, 0.062), 0.30, metal=0.8, tex_normal="rust", normal=0.5, tile=1.4),
    "paint_red":     flat((0.22, 0.012, 0.008), 0.28, metal=0.2, tex_normal="rust", normal=0.4),
    "paint_teal":    flat((0.012, 0.085, 0.092), 0.32, metal=0.3, tex_normal="rust", normal=0.4),
    "paint_ochre":   flat((0.20, 0.11, 0.012), 0.34, metal=0.2, tex_normal="rust", normal=0.4),
    "paint_white":   flat((0.34, 0.36, 0.37), 0.30, metal=0.1, tex_normal="rust", normal=0.3),
    "chrome":        flat((0.55, 0.58, 0.62), 0.14, metal=1.0, normal=0.1),
    "plastic_blue":  flat((0.010, 0.045, 0.11), 0.26, spec=0.6),
    "trashbag":      flat((0.006, 0.006, 0.007), 0.16, spec=0.7, tex_normal="plastic", normal=1.0, tile=0.8),
    "paper":         flat((0.46, 0.44, 0.38), 0.60, wet=0.8, normal=0.2),

    # ---- lights (strength is relative; Unreal scales by a global emissive gain)
    "tube_cold":     emissive((0.70, 0.90, 1.00), 14.0, flicker=0.05),
    "tube_sodium":   emissive((1.00, 0.52, 0.16), 12.0, flicker=0.10),
    "tube_metro":    emissive((0.80, 0.93, 0.88), 9.0, flicker=0.45),
    "lamp_red":      emissive((1.00, 0.035, 0.02), 30.0),
    "lamp_white":    emissive((0.95, 0.97, 1.00), 40.0),
    "lamp_warm":     emissive((1.00, 0.63, 0.28), 14.0),
    "gun_core":      emissive((0.30, 0.82, 1.00), 22.0, flicker=0.06),
    "engine_glow":   emissive((0.45, 0.70, 1.00), 25.0),

    # ---- windows, screens, print
    "window":        dict(master="window", tex="windows", strength=2.6),
    "window_warm":   dict(master="window", tex="windows_warm", strength=2.0),
    "far_tower":     dict(master="far_tower"),
    "led":           dict(master="led", tex="led_eyesdown", strength=9.0),
    "led_amber":     dict(master="led", tex="led_transit", strength=6.0),
    "poster_watch":  card("poster_watch", 1.6),
    "poster_curfew": card("poster_curfew", 2.6),
    "billboard_eye": card("billboard_eye", 0.9),
    "billboard_drink": card("billboard_drink", 0.9),
    "neon_noodle":   card("neon_noodle", 6.0),
    "neon_vesper":   card("neon_vesper", 6.0),
    "neon_tide":     card("neon_tide", 5.0),
    "neon_orbit":    card("neon_orbit", 5.0),
    "neon_quay":     card("neon_quay", 5.0),
    "plate_metro":   card("plate_metro", 0.9, 0.2),
    "plate_station": card("plate_station", 0.7, 0.2),
    "plate_roof":    card("plate_roof", 0.25, 0.2),
    "plate_alley":   card("plate_alley", 0.25, 0.2),
    "plate_shop":    card("plate_shop", 1.6, 0.2),
    "plate_warning": card("plate_warning", 0.5, 0.2),
    "shop_noodle":   card("shop_noodle", 1.3, 0.08),
    "shop_repair":   card("shop_repair", 1.1, 0.08),
    "shop_tea":      card("shop_tea", 1.1, 0.08),
    "shop_books":    card("shop_books", 1.0, 0.08),

    # ---- ground
    "street":        dict(master="street", tex="floor", tile=5.0, puddle=1.0, flood=0.09),
    "metro_floor":   dict(master="street", tex="paving", tile=2.4, puddle=0.25),

    # ---- cloth, glass, water
    "banner":        dict(master="banner", tex="banner_eye"),
    "leaflet":       dict(master="leaflet", tex="banner_eye"),
    "canopy":        dict(master="canopy", tex="tarp"),
    "laundry":       dict(master="canopy", tex="tarp", color=(0.10, 0.11, 0.12)),
    "glass":         dict(master="glass", tint=(0.05, 0.08, 0.09), rough=0.03, opacity=0.10),
    "glass_dirty":   dict(master="glass", tint=(0.045, 0.065, 0.070), rough=0.06, opacity=0.16),
    # the cut faces of broken pieces, bright like a real fracture so held shards can be read
    "glass_edge":    dict(master="glass", tint=(0.30, 0.50, 0.58), rough=0.03, opacity=0.40, glow=0.075),
    "bottle":        dict(master="glass", tint=(0.10, 0.30, 0.20), rough=0.05, opacity=0.55),

    # ---- the eye
    "eyeball":       dict(master="eyeball", tex="iris", tex2="sclera"),
    "eyeskin":       dict(master="eyeskin", tex="skin"),
    "eyewet":        dict(master="eyewet"),
    "eye_rim":       flat((0.16, 0.022, 0.018), 0.07, spec=0.9, normal=0.3, tex_normal="skin", tile=2.0),
    "lash":          flat((0.010, 0.006, 0.005), 0.35, normal=0.0),

    # ---- people
    "porcelain":     dict(master="porcelain", tex="porcelain"),
    "socket":        flat((0.004, 0.003, 0.003), 0.12, spec=0.8, normal=0.0),
    "glint":         dict(master="glint", color=(1.0, 0.10, 0.03)),
    "poncho":        dict(master="poncho", tint=(0.30, 0.37, 0.45), opacity=0.60),
    "poncho_trim":   flat((0.17, 0.21, 0.25), 0.12, spec=0.8, tex_normal="plastic", normal=0.8, tile=0.5),
    # distant citizens: the same plastic without translucency, so it can use Nanite
    "poncho_far":    flat((0.170, 0.215, 0.245), 0.13, spec=0.8, wet=0.9, tex_normal="plastic", normal=1.0, tile=0.6),
    "jacket":        flat((0.011, 0.013, 0.016), 0.55, tex_normal="weave", normal=0.8, tile=0.25),
    "trousers":      flat((0.008, 0.009, 0.011), 0.62, tex_normal="weave", normal=0.8, tile=0.25),
    "skin":          dict(master="skin", tex="skin", color=(0.30, 0.17, 0.13)),
    "boot":          flat((0.008, 0.008, 0.009), 0.40, spec=0.35, tex_normal="rust", normal=0.25, tile=0.3),

    # ---- player kit
    "glove":         flat((0.010, 0.011, 0.014), 0.52, spec=0.30, wet=0.45, tex_normal="weave", normal=0.6, tile=0.09),
    "glove_pad":     flat((0.006, 0.006, 0.007), 0.46, spec=0.30, wet=0.45, tex_normal="rust", normal=0.3, tile=0.12),
    "coat_sleeve":   flat((0.012, 0.017, 0.023), 0.52, spec=0.28, wet=0.40, tex_normal="plastic", normal=0.45, tile=0.45),
    "gun_metal":     flat((0.070, 0.078, 0.088), 0.30, metal=0.95, tex_normal="rust", normal=0.35, tile=0.25),
    "gun_dark":      flat((0.012, 0.013, 0.015), 0.42, metal=0.6, tex_normal="rust", normal=0.3, tile=0.2),
    "gun_accent":    flat((0.30, 0.018, 0.008), 0.34, metal=0.5, tex_normal="rust", normal=0.3, tile=0.2),
}


# Keys whose meshes must not use Nanite (translucent or masked-and-animated).
NO_NANITE = {"glass", "glass_dirty", "bottle", "poncho", "eyewet"}
