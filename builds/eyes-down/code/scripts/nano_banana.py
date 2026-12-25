#!/usr/bin/env python3
"""Generate every texture, decal, sign and reference image with Nano Banana 3.

Same request shape as the valley project (POST /v1beta/interactions).
The API key is read from a file at run time and is never printed or written.

    python scripts/nano_banana.py --key-file <path>            # all missing
    python scripts/nano_banana.py --key-file <path> --only shop_noodle,sign_tide
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import io
import json
import random
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-nano-banana-3"

CITY = (
    "Vesper Quay, an original invented futuristic harbour city (not any real city, film or game): "
    "dark glazed ceramic facades, warm walnut shopfronts with brushed brass trim, hanging plants, "
    "coral, amber and aqua light, blue hour just after rain."
)

SHOP = (
    "Straight-on flat elevation photograph looking directly into {what} in {city} The interior fills the "
    "entire frame edge to edge, camera perfectly perpendicular to the back wall, one-point perspective, "
    "no street, no pavement, no outer door frame, no window mullions, no text watermark. Deep layered "
    "detail: {detail} Rich warm practical lighting, photorealistic, 35mm film still, high dynamic range, "
    "crisp. Any people are seen from behind or in soft silhouette."
)

SIGN = (
    "A single glowing neon sign photographed perfectly straight-on, centred, on a pure solid black "
    "(#000000) background with nothing else in frame. {layout} The sign reads exactly \"{text}\". {style} "
    "Clean glowing glass tubes and backlit acrylic, crisp edges, soft halo, no wall, no wires going off "
    "frame, no reflections, no extra text."
)

BANNER = (
    "Flat, straight-on, edge-to-edge artwork for a tall fabric street banner in an invented futuristic "
    "city. {design} Woven canvas texture visible, slightly weather-worn, flat even lighting, no folds, no "
    "pole, no shadows, no background outside the fabric; the fabric fills the whole image."
)

ASSETS: list[dict] = [
    # ---- references -------------------------------------------------------
    {"name": "ref_frame0", "dir": "refs", "size": "2K", "aspect": "16:9",
     "use": "art-direction target for frame 0",
     "prompt": "Cinematic first-person eye-level photograph walking down a narrow market quay in " + CITY +
     " Mirror-like puddles on dark stone paving reflect neon and lantern light, light rain, volumetric mist "
     "with light shafts, warm noodle stall with steam on the right, cloth banners overhead, an elevated "
     "glass maglev rail crossing above, people with softly glowing clear umbrellas, at the far end huge "
     "slender towers against a glowing apricot-to-indigo horizon, and a colossal translucent bioluminescent "
     "jellyfish hologram drifting between the towers. Anamorphic film look, extremely detailed, "
     "breathtaking composition."},
    {"name": "ref_jellyfish", "dir": "refs", "size": "1K", "aspect": "3:4",
     "use": "hero object reference: the sky jellyfish",
     "prompt": "A colossal translucent bioluminescent holographic jellyfish seen from below against a deep "
     "blue dusk sky: glassy bell with fine radial veins, four glowing coral rings inside, scalloped rim lit "
     "aqua, long ruffled oral arms like silk ribbons, dozens of hair-thin glowing tentacles. Photorealistic, "
     "centred, black-blue background."},
    {"name": "ref_train", "dir": "refs", "size": "1K", "aspect": "16:9",
     "use": "hero object reference: the maglev train",
     "prompt": "Front three-quarter view from below of a sleek futuristic maglev tram on an elevated rail at "
     "dusk: long aerodynamic nose, pearl-white ceramic shell, continuous warm window band, two intense "
     "white headlight blades, aqua underglow along the magnet skirt, wet reflective surface, mist."},
    {"name": "ref_stall", "dir": "refs", "size": "1K", "aspect": "4:3",
     "use": "hero object reference: the noodle stall",
     "prompt": "A compact futuristic street noodle stall at night after rain: walnut counter, brass steam "
     "kettles, round paper lanterns, short fabric noren curtain, stools, steam rising, glowing menu panels."},
    # ---- shop interiors (emissive planes behind real window frames) ------
    {"name": "shop_noodle", "dir": "textures", "size": "2K", "aspect": "4:3", "use": "noodle bar interior",
     "prompt": SHOP.format(what="a tiny open noodle bar", city=CITY,
                           detail="steaming brass pots, stacked ceramic bowls, hanging paper lanterns, a chef, "
                                  "wooden menu slats, jars on shelves.")},
    {"name": "shop_tea", "dir": "textures", "size": "2K", "aspect": "4:3", "use": "teahouse interior",
     "prompt": SHOP.format(what="a quiet futuristic teahouse", city=CITY,
                           detail="walls of glowing tea canisters, aqua backlit shelving, low hanging globe lamps, "
                                  "ferns, a brass espresso-like tea machine.")},
    {"name": "shop_flora", "dir": "textures", "size": "2K", "aspect": "4:3", "use": "bioluminescent plant shop",
     "prompt": SHOP.format(what="a bioluminescent flower shop", city=CITY,
                           detail="dense tiers of glowing orchids and ferns in glass terrariums, pink and teal "
                                  "grow lights, hanging vines, misting nozzles.")},
    {"name": "shop_repair", "dir": "textures", "size": "2K", "aspect": "4:3", "use": "robot repair workshop interior",
     "prompt": SHOP.format(what="a cluttered robot repair workshop", city=CITY,
                           detail="pegboards of tools, disassembled porcelain robot arms, drawers of parts, "
                                  "magnifier lamps, small holographic screens, amber and magenta light.")},
    {"name": "shop_bakery", "dir": "textures", "size": "2K", "aspect": "4:3", "use": "steam bun bakery interior",
     "prompt": SHOP.format(what="a night bakery selling steamed buns", city=CITY,
                           detail="stacked bamboo steamers releasing steam, glowing glass display case of "
                                  "pastries, honey-coloured light, tiled back wall.")},
    {"name": "shop_books", "dir": "textures", "size": "2K", "aspect": "4:3", "use": "book and record shop interior",
     "prompt": SHOP.format(what="a narrow book and record shop", city=CITY,
                           detail="floor to ceiling shelves, a rolling brass ladder, green banker lamps, a "
                                  "spiral stair, framed prints.")},
    # ---- neon signs (black = transparent in the shader) -------------------
    {"name": "sign_vesper", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "tall blade sign",
     "prompt": SIGN.format(layout="Tall vertical blade sign, letters stacked top to bottom.", text="VESPER",
                           style="Hot coral tubes inside a thin amber rounded rectangle border.")},
    {"name": "sign_noodle", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "tall blade sign",
     "prompt": SIGN.format(layout="Tall vertical blade sign with a small neon bowl icon with steam lines on top "
                                  "and the letters stacked below.", text="NOODLE",
                           style="Warm amber letters, red bowl icon.")},
    {"name": "sign_tide", "dir": "textures", "size": "2K", "aspect": "16:9", "use": "horizontal shop sign",
     "prompt": SIGN.format(layout="Wide horizontal sign, one line.", text="TIDE TEA",
                           style="Aqua cursive script with a small wave line underneath in white.")},
    {"name": "sign_luma", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "round shop sign",
     "prompt": SIGN.format(layout="Circular emblem sign.", text="LUMA",
                           style="Magenta ring, white geometric letters, a tiny aqua crescent moon.")},
    {"name": "sign_orbit", "dir": "textures", "size": "2K", "aspect": "16:9", "use": "horizontal shop sign",
     "prompt": SIGN.format(layout="Wide horizontal sign, one line with an arrow pointing right.", text="ORBIT REPAIR",
                           style="Electric blue condensed capitals with an amber arrow.")},
    {"name": "sign_glyph", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "tall sign in invented script",
     "prompt": "A tall vertical neon sign photographed straight-on on pure solid black (#000000). Five large "
     "glyphs stacked vertically from a completely invented alphabet made of arcs, dots and short bars (not "
     "Chinese, Japanese, Korean, Arabic or Latin). Aqua-green tubes with a thin pink outline frame. Crisp, "
     "soft halo, nothing else in frame."},
    {"name": "sign_quay", "dir": "textures", "size": "2K", "aspect": "21:9", "use": "large rooftop sign",
     "prompt": SIGN.format(layout="Very wide elegant sign, one line.", text="VESPER QUAY",
                           style="Thin warm white wide-spaced capitals with a long coral underline.")},
    # ---- billboards --------------------------------------------------------
    {"name": "billboard_drink", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "animated billboard",
     "prompt": "Vertical luxury advertising poster for an invented drink called \"HALO\": a frosted glass bottle "
     "with a glowing aqua liquid and a ring of light around it, splashing water frozen mid-air, deep navy to "
     "coral gradient background, large clean word HALO at the top. Graphic, vivid, high contrast, edge to edge."},
    {"name": "billboard_transit", "dir": "textures", "size": "2K", "aspect": "16:9", "use": "animated billboard",
     "prompt": "Wide futuristic transit advertisement, edge to edge: stylised illustration of a white maglev "
     "tram flying over a glowing night harbour under a giant moon, bold clean headline \"SKYLINE 7\" and "
     "smaller \"every four minutes\". Teal, coral and cream, crisp graphic design."},
    {"name": "billboard_eye", "dir": "textures", "size": "2K", "aspect": "3:4", "use": "animated billboard",
     "prompt": "Vertical art billboard, edge to edge: an elegant stylised android face in profile made of white "
     "porcelain with gold seams, eyes closed, surrounded by drifting glowing koi-coloured petals on a deep "
     "indigo background, small word \"DREAMWARE\" at the bottom. Painterly, luminous."},
    # ---- banners (cloth sim textures) -------------------------------------
    {"name": "banner_red", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "cloth banner",
     "prompt": BANNER.format(design="Deep vermilion cloth with a large cream circular emblem of a stylised "
                                    "jellyfish, a column of invented geometric glyphs below, thin gold border.")},
    {"name": "banner_indigo", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "cloth banner",
     "prompt": BANNER.format(design="Indigo-dyed cloth with white and coral concentric wave patterns, a gold "
                                    "ring, and the word TIDEFEST set vertically.")},
    {"name": "banner_cream", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "cloth banner",
     "prompt": BANNER.format(design="Warm cream cloth with bold black brush-painted invented glyphs and one "
                                    "red square seal, a teal band at the bottom.")},
    {"name": "awning_stripe", "dir": "textures", "size": "1K", "aspect": "1:1", "use": "canopy and awning fabric",
     "prompt": "Seamless top-down texture of heavy waterproof awning fabric: wide alternating stripes of deep "
     "teal and muted coral, visible weave, a few darker damp patches, flat even lighting, no folds, edge to edge."},
    # ---- surfaces ----------------------------------------------------------
    {"name": "paving", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "wet street paving albedo and bump",
     "prompt": "Seamless tileable top-down orthographic photograph of a futuristic street paving: large dark "
     "basalt rectangular slabs in a running bond pattern with narrow joints, fine speckled stone grain, a few "
     "hairline cracks, small embedded round brass studs. Completely flat diffuse lighting, no shadows, no "
     "reflections, no puddles, uniform scale, edge to edge, 3 metres across."},
    {"name": "ceramic_wall", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "facade tile albedo and bump",
     "prompt": "Seamless tileable straight-on photograph of a wall clad in vertical glazed ceramic tiles in dark "
     "sea-green and charcoal, subtle colour variation between tiles, thin grout, slight rain streaks. Flat even "
     "lighting, no shadows, edge to edge."},
    {"name": "windows_atlas", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "lit windows of upper floors and towers",
     "prompt": "A strict 4 by 4 grid of sixteen different apartment windows seen perfectly straight-on at night, "
     "each cell filling exactly one quarter of the width and height with no gaps and no wall between cells: warm "
     "lamp-lit living rooms behind sheer curtains, kitchens, a room lit by a blue screen, plants on sills, half "
     "closed blinds, two dark windows. Photorealistic."},
    # ---- EYES DOWN: the dystopian direction -------------------------------
    {"name": "ref_eye", "dir": "refs", "size": "2K", "aspect": "16:9",
     "use": "hero object reference: the eye and its iron cradle",
     "prompt": "Extreme detail concept photograph, straight-on: a colossal living human eye with amber-red iris "
     "and fleshy wrinkled eyelids, held inside a gigantic ring of black riveted iron with truss girders, "
     "hydraulic pistons, bundles of hanging cables and small red lamps, wet from rain, hanging in grey smog "
     "between brutalist towers."},
    {"name": "ref_citizen", "dir": "refs", "size": "2K", "aspect": "16:9",
     "use": "hero object reference: the shrouded citizens",
     "prompt": "Character turnaround on plain dark grey: a person in a knee-length translucent grey plastic rain "
     "poncho with a deep hood, black clothes and black rubber boots underneath, arms straight at the sides. "
     "Four views: front with head bowed, side with head bowed, back, and front with head raised showing a "
     "smooth blank white porcelain face with no mouth."},
    {"name": "ref_gunship", "dir": "refs", "size": "1K", "aspect": "16:9",
     "use": "hero object reference: the police gunship",
     "prompt": "A heavy brutal black police VTOL gunship seen from below and behind in heavy rain: angular "
     "armoured hull, two huge ducted fans on stub wings, underside searchlights, red strobes, wet panels."},
    {"name": "tex_iris", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "iris of the sky eye",
     "prompt": "Scientific macro photograph of a single human iris, perfectly frontal and perfectly circular, "
     "centred, the iris disc exactly touching all four edges of the square image, intense amber, rust and "
     "blood-red fibres with fine radial structure, crypts and a darker outer limbal ring, a small round black "
     "pupil in the exact centre taking one quarter of the diameter. Pure black outside the circle. Flat even "
     "lighting, absolutely no reflections, no catchlight, no eyelids, no eyelashes."},
    {"name": "tex_sclera", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "white of the sky eye",
     "prompt": "Seamless tileable macro texture of the white of an eye: pale off-white wet sclera with a network "
     "of fine branching red blood vessels, some thicker, faint yellow and pink mottling. Flat even lighting, "
     "no reflections, no iris, edge to edge."},
    {"name": "tex_skin", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "eyelid skin of the sky eye",
     "prompt": "Seamless tileable extreme macro texture of weathered wrinkled human eyelid skin: deep parallel "
     "creases, pores, mottled reddish brown and grey tones, damp. Flat even lighting, edge to edge."},
    {"name": "tex_concrete", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "wet brutalist concrete walls",
     "prompt": "Seamless tileable straight-on photograph of old dark brutalist cast concrete: formwork panel "
     "lines, tie holes, black water streaks running down, rust stains, patches of damp. Flat even overcast "
     "lighting, no shadows, edge to edge, 4 metres across."},
    {"name": "tex_rust", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "iron cradle, girders and pipes",
     "prompt": "Seamless tileable straight-on photograph of heavy blackened industrial steel plate: rows of "
     "rivets, welded seams, chipped dark paint, orange-brown rust bleeding in places, wet. Flat even lighting, "
     "edge to edge."},
    {"name": "tex_floor", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "street floor under the water",
     "prompt": "Seamless tileable top-down orthographic photograph of a grimy dark city street surface: cracked "
     "asphalt and concrete slabs, a few steel drain grates, scattered small grit and paper scraps. Flat diffuse "
     "lighting, no shadows, no reflections, edge to edge, 6 metres across."},
    {"name": "tex_tarp", "dir": "textures", "size": "1K", "aspect": "1:1", "use": "canopy tarp fabric",
     "prompt": "Seamless tileable texture of an old heavy waterproof tarpaulin in dirty charcoal with faded "
     "olive patches, creases, stitched repairs, grommet seams. Flat even lighting, edge to edge."},
    {"name": "windows_grim", "dir": "textures", "size": "2K", "aspect": "1:1", "use": "lit windows of the megablocks",
     "prompt": "A strict 4 by 4 grid of sixteen different cramped dystopian apartment windows seen perfectly "
     "straight-on at night, each cell filling exactly one quarter of the width and height with no gaps and no "
     "wall between cells: sickly fluorescent green-white rooms, dim sodium orange rooms, a cold blue screen "
     "glow, closed blinds with light leaking, a silhouette standing with bowed head, five completely dark "
     "windows. Photorealistic, grim."},
    {"name": "banner_eye", "dir": "textures", "size": "2K", "aspect": "9:16", "use": "red propaganda banners (cloth sim)",
     "prompt": BANNER.format(design="Deep blood-red cloth with a large stark black-and-cream emblem of a single "
                                    "open eye inside a circle with radiating lines, and below it in huge condensed "
                                    "cream capitals stacked on two lines the words EYES DOWN.")},
    {"name": "poster_watch", "dir": "textures", "size": "2K", "aspect": "3:4", "use": "giant wall screen",
     "prompt": "Stark dystopian propaganda poster, edge to edge: a huge stylised watching eye in red and white "
     "halftone on black, scanline screen texture, with the headline STILL IS SAFE in bold condensed capitals at "
     "the bottom. Harsh, graphic, two colours."},
    {"name": "poster_curfew", "dir": "textures", "size": "2K", "aspect": "16:9", "use": "wide wall screen",
     "prompt": "Stark dystopian public information screen, edge to edge, on black: bold white condensed capitals "
     "CURFEW IN EFFECT, a thin red bar, smaller text DO NOT LOOK UP, a simple red pictogram of a figure with a "
     "bowed head. Dot-matrix screen texture."},
    {"name": "matte_far", "dir": "textures", "size": "2K", "aspect": "21:9", "use": "far background matte of the megacity",
     "prompt": "Matte painting, very wide: an endless dystopian megacity skyline of colossal brutalist towers and "
     "smokestacks dissolving into thick grey-teal smog at blue hour, tiny scattered window lights, faint red "
     "beacon lights, a narrow band of cold pale light along the horizon, heavy storm clouds above. Eye level "
     "horizon in the lower third. No people, no text."},
    {"name": "sky_storm", "dir": "textures", "size": "2K", "aspect": "21:9", "use": "storm sky behind the towers",
     "prompt": "Wide photograph of a heavy brooding storm sky at blue hour: layered dark slate and teal clouds with "
     "dramatic structure, a few pale breaks of cold light, no ground, no buildings, no horizon, no sun."},
]


def extract_image(resp: dict) -> bytes:
    found: list[str] = []

    def walk(items):
        if not isinstance(items, list):
            return
        for it in items:
            if not isinstance(it, dict):
                continue
            if it.get("type") == "image" and isinstance(it.get("data"), str):
                found.append(it["data"])
            for k in ("inline_data", "inlineData"):
                if isinstance(it.get(k), dict) and it[k].get("data"):
                    found.append(it[k]["data"])
            walk(it.get("content"))

    walk(resp.get("outputs"))
    if not found:
        for st in resp.get("steps") or []:
            walk(st.get("content") if isinstance(st, dict) else None)
    if not found:
        raise RuntimeError("no image in response")
    return base64.b64decode(found[-1])


def generate(asset: dict, key: str) -> str:
    out = ROOT / asset["dir"] / f"{asset['name']}.png"
    payload = {
        "model": MODEL,
        "input": asset["prompt"],
        "generation_config": {"thinking_level": "medium"},
        "response_format": {"type": "image", "image_size": asset["size"], "mime_type": "image/png",
                            "aspect_ratio": asset["aspect"]},
        "stream": False,
    }
    body = json.dumps(payload).encode()
    for attempt in range(1, 6):
        t0 = time.time()
        try:
            req = urllib.request.Request(ENDPOINT, data=body, headers={
                "Content-Type": "application/json", "x-goog-api-key": key})
            resp = json.loads(urllib.request.urlopen(req, timeout=300).read())
            data = extract_image(resp)
            out.write_bytes(data)
            return f"OK   {asset['name']:<18} {len(data) / 1e6:5.1f} MB  {time.time() - t0:5.1f}s"
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace").replace(key, "<key>")[:240].replace("\n", " ")
            if e.code not in (429, 500, 502, 503, 504) or attempt == 5:
                return f"FAIL {asset['name']}: HTTP {e.code} {msg}"
        except Exception as e:  # network or parse error
            if attempt == 5:
                return f"FAIL {asset['name']}: {type(e).__name__} {e}"
        time.sleep(6 * attempt + random.random() * 3)
    return f"FAIL {asset['name']}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key-file", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    key = Path(args.key_file).read_text(encoding="utf-8").strip()
    only = {s for s in args.only.split(",") if s}
    todo = [a for a in ASSETS if (not only or a["name"] in only)
            and (args.force or not (ROOT / a["dir"] / f"{a['name']}.png").exists())]
    print(f"{len(todo)} images to generate", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        for line in concurrent.futures.as_completed([ex.submit(generate, a, key) for a in todo]):
            print(line.result(), flush=True)
    manifest = [{k: a[k] for k in ("name", "dir", "size", "aspect", "use", "prompt")} for a in ASSETS]
    (ROOT / "notes" / "nano_banana_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
