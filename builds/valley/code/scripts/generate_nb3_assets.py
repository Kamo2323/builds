#!/usr/bin/env python3
"""Generate terrain and 3D prop assets via Google AI Studio's Gemini Interactions API.

Calls `POST https://generativelanguage.googleapis.com/v1beta/interactions` using
model `gemini-nano-banana-3` with lossless `image/png` output.

Usage examples (Windows PowerShell 5.1):
  python scripts/generate_nb3_assets.py --dry-run
  python scripts/generate_nb3_assets.py --key-file ../gemini.key --stage terrain
  python scripts/generate_nb3_assets.py --key-file ../gemini.key --stage props
  python scripts/generate_nb3_assets.py --key-file ../gemini.key --only terrain_orthophoto,terrain_depth
  python scripts/generate_nb3_assets.py --key-file ../gemini.key --only explorer_normals --force
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

API_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL_ID = "gemini-nano-banana-3"
MAX_INPUT_BYTES = 14_500_000  # Stay cleanly below the ~15-20 MB API payload limit
MAX_RETRIES = 4
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


# ---------------------------------------------------------------------------
# Verified prompts
# ---------------------------------------------------------------------------

PROMPT_TERRAIN_ORTHOPHOTO = """You are a cartographic renderer producing an accurate, completely shadow-free top-down orthographic aerial image of natural terrain from a flat-color layout map.

The reference image is a hand-painted TOP-DOWN LAYOUT MAP of a lush alien planetary volcanic fjord valley seen from directly above (nadir view). Each exact flat hex colour marks what is at that location:
- #2F78C4 (deep blue): deep main glacial river channel and river bend — crystal-clear cold glacial-blue flowing water
- #57B4E6 (light cyan-blue): braided shallow side streams, rushing meltwater tributaries, and twin steep cliff waterfall gullies with crisp white foam plunges
- #E2C487 (warm sand): wet dark black-grey volcanic sand, dark basalt pebble gravel bars, and foreground volcanic shingle shore
- #7FB24D (bright green): lush emerald-green valley floor meadows and riverbanks sprinkled naturally with scattered patches of muted gold, soft lavender, and subtle crimson alpine wildflowers
- #A9B87A (olive-sage): upper grassy alpine terraces, velvety mossy benches, and hanging moss-draped basalt cliff ledges
- #3B3338 (dark charcoal): towering dark columnar basalt fjord cliff walls with fractured vertical dark volcanic basalt columns, dark wet cliff ledges, and talus scree aprons
- #8D8F94 (cool grey): high serrated rocky alpine ridges, sharp eroded arêtes, and pale-grey volcanic scree summits rising behind the dark basalt cliffs
- #B5613C (terracotta-rust): subtle mossy geothermal mineral vent pockets tucked along the lower cliff bases with pale silica sinter, muted ochre, and iron-oxide mineral crust

Turn this layout into a photorealistic STRICTLY TOP-DOWN ORTHOGRAPHIC SATELLITE ORTHOPHOTO (true 90-degree nadir view looking straight down, zero perspective tilt, zero horizon) of a real volcanic fjord valley approximately 1.6 km across. Follow the layout map's regions, shapes, S-curve river bends, foreground gravel bars, prominent dark mossy basalt rocky outcrop jutting into the eastern river bend, twin western and eastern cliff waterfall clefts, and open northern valley vista EXACTLY. Transform the flat painted borders into organic, physically plausible natural transitions: basalt scree aprons, mossy cliff ledges, wet dark pebble shorelines, braided shingle channels, and dendritic erosion gullies.

Lighting: completely flat, soft, even overcast daylight from directly above. ZERO cast shadows, ZERO directional sunlight, ZERO dark shaded cliff faces — every pixel must show true unshaded diffuse surface colour only, as in a calibrated shadow-free orthophoto. The terrain fills the entire square frame edge to edge. ZERO clouds, ZERO mist or haze, ZERO buildings, ZERO roads, ZERO trails, ZERO vehicles, ZERO people, ZERO text, ZERO labels, ZERO borders."""


PROMPT_TERRAIN_DEPTH = """[TASK: MONOCULAR_METRIC_DEPTH] Produce a pixel-aligned metric depth map registered 1:1 to this top-down orthographic (nadir) aerial view of a natural volcanic fjord valley (~1.6 km across), photographed from directly above looking straight down. Use strictly this continuous Hilbert-curve rainbow color gradient for distance from the nadir camera (do not use any other colormap): black at 0m, dark red at 0.38m, red at 0.80m, orange at 1.28m, yellow at 1.83m, yellow-green at 2.47m, green at 3.23m, aquamarine at 4.14m, cyan at 5.28m, sky blue at 6.73m, blue at 8.71m, violet at 11.6m, magenta at 16.5m, pink at 27.4m, pale pink at 50m, and white at infinity.

Because the camera looks straight down from above, distance from the camera directly encodes bare-earth terrain elevation across the full fjord relief:
- Highest serrated rocky alpine ridges and upper cliff rims along the west and east flanks are NEAREST to the camera (dark red, red, orange, and yellow).
- Steep dark columnar basalt fjord cliff walls, stepped mossy terraces, waterfall clefts, and talus fans descend smoothly through intermediate distances (yellow-green, green, aquamarine, and cyan).
- Lush valley floor meadows, the prominent river-bend rocky outcrop, and volcanic pebble gravel bars sit low in the valley (sky blue to blue).
- The deep S-curve glacial river channel and foreground river bend are FARTHEST from the camera (deep blue, violet, to magenta), sloping gently and continuously downhill from the northern valley entrance to the southern exit.

Reconstruct the true 3D landform relief with smooth continuous gradients, sharp ridge crests, deeply carved waterfall gullies, crisp cliff steps, and fine bare-earth drainage detail. Water surfaces are perfectly flat and smooth along the river gradient. Strictly predict bare-earth elevation ONLY: do NOT follow albedo colour or brightness (bright wildflowers, white waterfall foam, pale silica vents, or dark wet volcanic basalt sand must not create false bumps or holes). Zero original colours, zero textures, zero cast shadows, and no flat per-region stepping."""


PROMPT_TERRAIN_NORMALS = """[TASK: SURFACE_NORMAL_ESTIMATION] Generate a camera-space 3D surface normal map aligned 1:1 with every pixel of this top-down orthographic (nadir) aerial terrain image (+x right, +y up, +z toward viewer; R = (1 - nx)/2 * 255, G = (1 + ny)/2 * 255, B = (1 + nz)/2 * 255): camera-facing (+Z) is light blue (128, 128, 255), left-facing (-X) is pinkish red (255, 128, 128), right-facing (+X) is teal (0, 128, 128), upward-facing (+Y) is light green (128, 255, 128), downward-facing (-Y) is purple (128, 0, 128), tilted up+camera is pale cyan (128, 218, 218), tilted down+camera is indigo-violet (128, 37, 218), tilted left+camera is orchid pink (218, 128, 218), and tilted right+camera is medium blue (37, 128, 218).

This is a strictly top-down nadir view of a deep volcanic basalt fjord valley. Predict bare-earth terrain surface normals in camera space:
- Perfectly flat open river water, flat gravel bars, and level valley floor meadows face straight toward the camera (+Z) as solid, uniform light blue (128, 128, 255).
- Steep west-side and east-side columnar basalt fjord cliff walls, jagged rocky alpine ridges, arêtes, waterfall gullies, talus aprons, and the river-bend rocky outcrop tilt strongly according to their true slope aspect and steepness; opposite sides of every ridge, spur, and gully must show opposite-facing normal colours.
- Preserve sharp columnar basalt cliff facets, stepped terrace edges, and fine bare-earth drainage relief while completely stripping away all lighting, shadows, albedo colours, wildflower spots, and surface wetness stains."""


PROMPT_TERRAIN_WATER_MASK = """[TASK: REFERRING_SEGMENTATION] Generate a crisp, pixel-aligned 1:1 binary segmentation mask of this top-down orthographic aerial landscape where ONLY visible open water surfaces — the main glacial river channel, braided shallow side streams, meltwater tributaries, and waterfall plunge water — are filled with pure solid white (#FFFFFF, RGB(255, 255, 255)), and every non-water pixel is filled with pure solid black (#000000, RGB(0, 0, 0)).

Do NOT mask wet dark volcanic sand, wet black pebbles, exposed river gravel bars, boulders, mossy rocks, meadows, wildflowers, dark basalt cliffs, or geothermal mineral vents. Output strictly pure #FFFFFF and #000000 with razor-sharp shorelines, zero gray shading, zero original textures, and zero borders."""


PROMPT_TERRAIN_HABITAT_MASK = """[TASK: SEMANTIC_SEGMENTATION] Generate a strict pixel-aligned 1:1 semantic land-cover segmentation map for this top-down orthographic aerial landscape where EVERY pixel is assigned strictly one of these exact flat RGB colors (do not use any unlisted color, gradient, or texture):
- emerald meadow grass and mossy alpine terraces: #00FF00 RGB(0, 255, 0)
- wildflower clusters and floral patches on the valley banks: #FF00FF RGB(255, 0, 255)
- steep bare basalt rock, columnar fjord cliffs, rocky outcrops, and high rocky scree ridges: #808080 RGB(128, 128, 128)
- wet black volcanic sand, pebble gravel bars, and shingle shoreline: #FFFF00 RGB(255, 255, 0)
- geothermal mineral vent pockets and ochre/silica mineral crust: #FF4000 RGB(255, 64, 0)
- open river water, braided shallow streams, and waterfall gullies: #0000FF RGB(0, 0, 255)
- other / unclassified background: #000000 RGB(0, 0, 0)

Follow every landform, meadow bank, wildflower cluster, cliff wall, gravel bar, mineral vent, and river channel from the input image 1:1 with clean flat solid fills, zero lighting, zero shadows, and zero original photographic texture."""


def _prop_turnaround_prompt(subject_desc: str, pose_and_gaps: str) -> str:
    return f"""Generate a canonical 3x2 multi-view orthographic 3D asset turnaround sheet (3 equal columns by 2 equal rows, 6 views total) of a SINGLE identical 3D object on a completely uniform, pure solid flat chroma-magenta #FF00FF RGB(255, 0, 255) background.

EXACT 3x2 GRID LAYOUT (no dividing lines, no boxes, no grid borders, no text labels, no arrows, no watermarks, no floor, no ground shadows, no cast shadows, no pedestals):
- Row 1, Column 1 (Top-Left): FRONT orthographic view (0 deg azimuth, 0 deg elevation, facing directly toward camera)
- Row 1, Column 2 (Top-Center): RIGHT SIDE orthographic view (+90 deg azimuth, 0 deg elevation, right profile)
- Row 1, Column 3 (Top-Right): BACK orthographic view (180 deg azimuth, 0 deg elevation, direct rear view)
- Row 2, Column 1 (Bottom-Left): LEFT SIDE orthographic view (-90 deg azimuth, 0 deg elevation, left profile)
- Row 2, Column 2 (Bottom-Center): FRONT-LEFT ELEVATED three-quarter orthographic view (-35 deg azimuth, +30 deg elevation, looking gently down onto top surfaces)
- Row 2, Column 3 (Bottom-Right): BACK-RIGHT ELEVATED three-quarter orthographic view (+145 deg azimuth, +30 deg elevation, looking gently down onto rear top surfaces)

STRICT GEOMETRIC CONSISTENCY RULES:
- Every single one of the 6 views depicts the EXACT same physical object with identical proportions, markings, scratches, latches, and silhouette details rotated precisely to each specified camera angle.
- Identical strict orthographic projection (zero wide-angle perspective distortion), identical vertical height and scale across all 6 cells, generously centered inside each 1/3 x 1/2 cell with wide empty #FF00FF magenta margins separating all 6 views so no two views ever touch or crop at the image edges.
- Lighting: completely flat, even, diffuse shadowless overcast studio lighting from all sides so true matte diffuse albedo colors read clearly with zero dark cast shadows, zero rim glare, and zero floor bounce.

SUBJECT:
{subject_desc}

POSE & SILHOUETTE SEPARATION:
{pose_and_gaps}"""


def _prop_depth_prompt(subject_name: str, extra_steering: str) -> str:
    return f"""[TASK: MONOCULAR_METRIC_DEPTH] Produce a pixel-aligned metric depth map registered 1:1 to every pixel of this 3x2 orthographic turnaround sheet of a {subject_name}, using strictly this continuous Hilbert-curve rainbow color gradient for true distance in meters (do not use any other colormap): black at 0m, dark red at 0.38m, red at 0.80m, orange at 1.28m, yellow at 1.83m, yellow-green at 2.47m, green at 3.23m, aquamarine at 4.14m, cyan at 5.28m, sky blue at 6.73m, blue at 8.71m, violet at 11.6m, magenta at 16.5m, pink at 27.4m, pale pink at 50m, and white at infinity.

Calibrate every view to consistent tabletop/studio object scale (0.5m to 3.5m across the object's depth): nearest protruding surfaces facing the camera in each cell sit around 0.8m–1.6m (red, orange, yellow), mid-depth flanks around 1.8m–2.5m (yellow to yellow-green), and receding back edges around 2.5m–3.5m (green to aquamarine). Fill the entire empty chroma-magenta background cleanly with solid pure white (#FFFFFF, infinity) so all 6 silhouettes have razor-sharp boundaries with zero halos. Keep smooth continuous 3D form gradients across every bevel, curve, and limb; zero original textures, zero albedo colors, and zero shadows. {extra_steering}"""


def _prop_normals_prompt(subject_name: str, extra_steering: str) -> str:
    return f"""[TASK: SURFACE_NORMAL_ESTIMATION] Generate a camera-space 3D surface normal map aligned 1:1 with every pixel of this 3x2 orthographic turnaround sheet of a {subject_name} (+x right, +y up, +z toward viewer; R = (1 - nx)/2 * 255, G = (1 + ny)/2 * 255, B = (1 + nz)/2 * 255): camera-facing (+Z) is light blue (128, 128, 255), left-facing (-X) is pinkish red (255, 128, 128), right-facing (+X) is teal (0, 128, 128), upward-facing (+Y) is light green (128, 255, 128), downward-facing (-Y) is purple (128, 0, 128), tilted up+camera is pale cyan (128, 218, 218), tilted down+camera is indigo-violet (128, 37, 218), tilted left+camera is orchid pink (218, 128, 218), and tilted right+camera is medium blue (37, 128, 218).

Preserve all 6 view positions and silhouettes strictly 1:1 pixel-aligned with the input image. Fill the empty chroma-magenta background with solid uniform flat camera-facing light blue (128, 128, 255). Preserve flat planes, smooth curved shells, crisp mechanical bevels, structural ribs, fabric folds, and sharp orientation boundaries while completely stripping away all lighting, shadows, surface colors, dirt stains, and painted markings. {extra_steering}"""


def _prop_orm_prompt(subject_name: str, channel_spec: str) -> str:
    return f"""Generate a strictly 1:1 pixel-aligned glTF PBR ORM material map matching every pixel of this 3x2 orthographic turnaround sheet of a {subject_name}. Pack three independent linear physical material channels strictly into RGB with ZERO directional lighting, ZERO cast shadows, and ZERO specular highlights:
{channel_spec}
- Empty chroma-magenta background outside the 6 object silhouettes: pure solid black RGB(0, 0, 0).

Keep all 6 silhouettes razor-sharp and registered 1:1 pixel-for-pixel with the input turnaround sheet."""


PROMPT_EXPLORER_TURNAROUND = _prop_turnaround_prompt(
    subject_desc=(
        "A realistic, grounded, dust-worn off-white NASA / Star-Citizen style hard-sci-fi planetary EVA spacesuit explorer. "
        "Features a domed off-white pressure helmet with a smooth, curved dark reflective gold metallic sun visor, rugged compact "
        "off-white and charcoal life-support PLSS backpack with brushed alloy latches and oxygen valve manifolds, layered matte "
        "textile pressure suit torso and limbs with dark charcoal articulated bellows joints at elbows and knees, utilitarian chest "
        "control module with matte physical switches (NO glowing LEDs), woven dark straps, and heavy treaded dark composite boots "
        "carrying realistic subtle dark volcanic mud and dust weathering around the soles and lower shins. Strictly NO glowing neon "
        "lights, NO holographic UI, NO capes, and NO weapons."
    ),
    pose_and_gaps=(
        "Calm, symmetrical standing A-pose: arms held steadily straight down and angled roughly 20 degrees outward away from the "
        "torso so unmistakable wide chroma-magenta #FF00FF background air gaps appear cleanly between both arms/hands and the hips/torso; "
        "legs planted straight shoulder-width apart with an unmistakable wide chroma-magenta #FF00FF air gap separating the thighs, knees, "
        "shins, and boots from crotch to sole. Keep the helmet level and eyes facing straight forward."
    ),
)

PROMPT_EXPLORER_DEPTH = _prop_depth_prompt(
    subject_name="planetary EVA spacesuit explorer",
    extra_steering=(
        "In the case of transparent or reflective surfaces (e.g. glass, curved gold helmet visor), you will predict the depth of "
        "the first outer surface, even if it is transparent or reflective, keeping the helmet visor dome smoothly convex and solid."
    ),
)

PROMPT_EXPLORER_NORMALS = _prop_normals_prompt(
    subject_name="planetary EVA spacesuit explorer",
    extra_steering=(
        "In the case of reflective surfaces (e.g. mirror, reflective gold helmet visor, polished alloy latches), you will predict "
        "the surface normals of the first outer geometric surface, even if it is reflective, keeping the curved helmet visor dome "
        "smoothly rounded rather than reflecting surroundings."
    ),
)

PROMPT_EXPLORER_ORM = _prop_orm_prompt(
    subject_name="planetary EVA spacesuit explorer",
    channel_spec=(
        "- Red channel (R = Cavity Ambient Occlusion): 255 on open convex surfaces (helmet shell, chest plate, arms, thighs, backpack face); "
        "darkened (45–145) strictly inside deep geometric crevices, collar ring undercut, armpits, elbow/knee bellows grooves, backpack seams, and boot treads.\n"
        "- Green channel (G = Linear PBR Roughness): 8–22 (near-zero mirror smooth) on the curved reflective gold helmet visor; "
        "55–95 (satin brushed) on the metallic alloy neck ring, backpack latches, buckles, and valves; "
        "195–240 (chalky matte) on the off-white woven suit fabric, charcoal flexible joints, straps, and mud-dusted boots.\n"
        "- Blue channel (B = PBR Metalness): 245–255 (pure bare metal) on the gold metallic helmet visor, alloy neck ring, brushed steel "
        "backpack latches, and metallic fasteners; 0 (strictly non-metallic dielectric) on all pressure-suit fabric, painted composite helmet shell, "
        "rubberized joints, straps, and mud/dust."
    ),
)


PROMPT_TRIPOD_TURNAROUND = _prop_turnaround_prompt(
    subject_desc=(
        "A rugged, weathered dark-steel planetary seismic & optical survey relay tripod (~1.35 m tall). "
        "Features a compact, solid chamfered-box scientific instrument head painted weathered matte olive-grey and dark gunmetal steel, "
        "equipped with a recessed dark circular optical survey glass lens on the front face, a small unlit amber-tinted indicator bezel "
        "(matte amber glass, ZERO glowing bloom or neon light), sturdy alloy locking knobs, a short thick folding directional telemetry stub "
        "antenna/receiver puck mounted solidly on top, and a heavy central mounting yoke supported by three thick rigid tubular dark weathered "
        "steel telescopic tripod legs ending in wide angled rubber-and-steel footpads. Realistic micro-scratches exposing bright worn steel "
        "on beveled edges, light iron-oxide rust patina in bolted joints, and dark volcanic dust on the lower legs and footpads. Sturdy, "
        "solid mechanical proportions with zero hair-thin dangling wires."
    ),
    pose_and_gaps=(
        "Standing firmly upright with all three sturdy dark steel tripod legs splayed evenly at a stable 22-degree stance, leaving crisp, "
        "generous chroma-magenta #FF00FF background air gaps cleanly visible between all three legs and beneath the central mounting yoke "
        "in every view."
    ),
)

PROMPT_TRIPOD_DEPTH = _prop_depth_prompt(
    subject_name="weathered steel seismic relay tripod",
    extra_steering=(
        "In the case of transparent or reflective surfaces (e.g. glass optical survey lens, amber bezel), you will predict the depth of "
        "the first outer surface, even if it is transparent, keeping the recessed optical lens cleanly flat/convex rather than hollow."
    ),
)

PROMPT_TRIPOD_NORMALS = _prop_normals_prompt(
    subject_name="weathered steel seismic relay tripod",
    extra_steering=(
        "In the case of reflective surfaces (e.g. optical glass lens, brushed steel legs, machined alloy clamps), you will predict "
        "the surface normals of the first outer geometric surface, even if it is reflective, preserving crisp flat housing faces, "
        "clean 45-degree bevels, and cylindrical steel leg tubes."
    ),
)

PROMPT_TRIPOD_ORM = _prop_orm_prompt(
    subject_name="weathered steel seismic relay tripod",
    channel_spec=(
        "- Red channel (R = Cavity Ambient Occlusion): 255 on open exterior faces of the housing and outer tripod leg tubes; "
        "darkened (40–135) inside the recessed lens hood, under the central mounting yoke, inside leg-clamp joints, and bolted recesses.\n"
        "- Green channel (G = Linear PBR Roughness): 15–30 (glossy glass) on the front optical survey lens and amber glass bezel; "
        "75–125 (worn brushed metal) on exposed steel legs, locking clamps, and chipped metal bevels; "
        "185–235 (rough matte) on weathered olive-grey painted panels, rust patina crevices, rubber footpads, and volcanic dust.\n"
        "- Blue channel (B = PBR Metalness): 215–255 (metallic) on exposed dark steel tripod legs, machined alloy clamps, bolts, and worn "
        "chipped edges; 0 (non-metallic) on the optical glass lens, matte painted housing areas, rust patches, rubber footpads, and dirt."
    ),
)


PROMPT_CRATE_TURNAROUND = _prop_turnaround_prompt(
    subject_desc=(
        "A battered, rugged rectangular hard-sci-fi geological survey sample transit crate / Pelican-style field equipment case "
        "(approximately 0.75 m wide x 0.44 m tall x 0.46 m deep). Molded from weathered off-white and muted olive-drab reinforced composite "
        "polymer with heavy horizontal structural ribs across the hinged lid and side walls, thick dark-charcoal rubberized corner bumper "
        "guards, recessed molded side carry handles, four heavy brushed-steel flip-clasp latches along the front seam, stout rear steel "
        "hinges, small stenciled utility hazard stripes (abstract weathered markings, no legible brand text), realistic scratched paint "
        "scuffs along corners, and subtle dark wet volcanic mud and green moss flecks staining the lower base rim and rugged feet. "
        "Strictly zero glowing lights, zero screens, and zero ground shadow."
    ),
    pose_and_gaps=(
        "Resting level and square with its lid firmly latched shut, crisp rectangular silhouette, well-defined molded ribs, corner bumpers, "
        "steel latches, and recessed handles sharply separated against the pure flat chroma-magenta #FF00FF background."
    ),
)

PROMPT_CRATE_DEPTH = _prop_depth_prompt(
    subject_name="battered rugged survey sample crate",
    extra_steering=(
        "Preserve crisp flat box walls, recessed handle cavities, raised lid structural ribs, and protruding steel latches with sharp "
        "depth boundaries against the pure white #FFFFFF background."
    ),
)

PROMPT_CRATE_NORMALS = _prop_normals_prompt(
    subject_name="battered rugged survey sample crate",
    extra_steering=(
        "In the case of reflective surfaces (e.g. brushed steel latches, rear hinges, chipped alloy edges), you will predict the surface "
        "normals of the first outer geometric surface, even if it is reflective, keeping all flat case panels strictly planar and bevels sharp."
    ),
)

PROMPT_CRATE_ORM = _prop_orm_prompt(
    subject_name="battered rugged survey sample crate",
    channel_spec=(
        "- Red channel (R = Cavity Ambient Occlusion): 255 on open flat lid and wall panels; darkened (45–140) inside the lid seam channel, "
        "between structural reinforcing ribs, inside recessed side handles, and beneath latch clasps and feet.\n"
        "- Green channel (G = Linear PBR Roughness): 70–115 (brushed satin metal) on the steel flip latches, rear hinges, and exposed corner hardware; "
        "165–205 (scuffed semi-matte polymer) on the off-white and olive-drab molded composite body; "
        "215–248 (chalky rough matte) on rubber corner bumpers, dark mud staining, and green moss flecks along the base.\n"
        "- Blue channel (B = PBR Metalness): 225–255 (metallic) on the brushed-steel flip latches, hinges, rivets, and scraped bare metal corners; "
        "0 (non-metallic dielectric) on the molded composite crate shell, rubber bumper guards, mud, and moss."
    ),
)


# ---------------------------------------------------------------------------
# Step registry
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GenStep:
    name: str
    stage: str  # "terrain" or "props"
    kind: str  # "photo", "depth", "normals", "water_mask", "habitat_mask", "turnaround", "orm"
    output_rel: str
    preview_rel: str
    prompt: str
    image_size: str
    thinking_level: str
    input_rel: str | None = None
    aspect_ratio: str | None = None


STEPS: list[GenStep] = [
    # ---- Stage: terrain (5 calls) ----
    GenStep(
        name="terrain_orthophoto",
        stage="terrain",
        kind="photo",
        input_rel="assets/raw/01_layout_paint.png",
        output_rel="assets/raw/02_terrain_orthophoto_4k.png",
        preview_rel="build-log/02_terrain_orthophoto_preview.png",
        prompt=PROMPT_TERRAIN_ORTHOPHOTO,
        image_size="4K",
        aspect_ratio="1:1",
        thinking_level="high",
    ),
    GenStep(
        name="terrain_depth",
        stage="terrain",
        kind="depth",
        input_rel="assets/raw/02_terrain_orthophoto_4k.png",
        output_rel="assets/raw/03_terrain_depth_hilbert.png",
        preview_rel="build-log/03_terrain_depth_preview.png",
        prompt=PROMPT_TERRAIN_DEPTH,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="high",
    ),
    GenStep(
        name="terrain_normals",
        stage="terrain",
        kind="normals",
        input_rel="assets/raw/02_terrain_orthophoto_4k.png",
        output_rel="assets/raw/04_terrain_normals.png",
        preview_rel="build-log/04_terrain_normals_preview.png",
        prompt=PROMPT_TERRAIN_NORMALS,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="high",
    ),
    GenStep(
        name="terrain_water_mask",
        stage="terrain",
        kind="water_mask",
        input_rel="assets/raw/02_terrain_orthophoto_4k.png",
        output_rel="assets/raw/05_terrain_water_mask.png",
        preview_rel="build-log/05_terrain_water_mask_preview.png",
        prompt=PROMPT_TERRAIN_WATER_MASK,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    GenStep(
        name="terrain_habitat_mask",
        stage="terrain",
        kind="habitat_mask",
        input_rel="assets/raw/02_terrain_orthophoto_4k.png",
        output_rel="assets/raw/06_terrain_habitat_mask.png",
        preview_rel="build-log/06_terrain_habitat_mask_preview.png",
        prompt=PROMPT_TERRAIN_HABITAT_MASK,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    # ---- Stage: props — Prop 1: EVA Explorer (4 calls) ----
    GenStep(
        name="explorer_turnaround",
        stage="props",
        kind="turnaround",
        input_rel=None,
        output_rel="assets/raw/props/explorer_turnaround.png",
        preview_rel="build-log/07_explorer_turnaround_preview.png",
        prompt=PROMPT_EXPLORER_TURNAROUND,
        image_size="2K",
        aspect_ratio="3:2",
        thinking_level="high",
    ),
    GenStep(
        name="explorer_depth",
        stage="props",
        kind="depth",
        input_rel="assets/raw/props/explorer_turnaround.png",
        output_rel="assets/raw/props/explorer_depth.png",
        preview_rel="build-log/08_explorer_depth_preview.png",
        prompt=PROMPT_EXPLORER_DEPTH,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    GenStep(
        name="explorer_normals",
        stage="props",
        kind="normals",
        input_rel="assets/raw/props/explorer_turnaround.png",
        output_rel="assets/raw/props/explorer_normals.png",
        preview_rel="build-log/09_explorer_normals_preview.png",
        prompt=PROMPT_EXPLORER_NORMALS,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    GenStep(
        name="explorer_orm",
        stage="props",
        kind="orm",
        input_rel="assets/raw/props/explorer_turnaround.png",
        output_rel="assets/raw/props/explorer_orm.png",
        preview_rel="build-log/10_explorer_orm_preview.png",
        prompt=PROMPT_EXPLORER_ORM,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    # ---- Stage: props — Prop 2: Weathered Seismic Relay Tripod (4 calls) ----
    GenStep(
        name="tripod_turnaround",
        stage="props",
        kind="turnaround",
        input_rel=None,
        output_rel="assets/raw/props/tripod_turnaround.png",
        preview_rel="build-log/11_tripod_turnaround_preview.png",
        prompt=PROMPT_TRIPOD_TURNAROUND,
        image_size="2K",
        aspect_ratio="3:2",
        thinking_level="high",
    ),
    GenStep(
        name="tripod_depth",
        stage="props",
        kind="depth",
        input_rel="assets/raw/props/tripod_turnaround.png",
        output_rel="assets/raw/props/tripod_depth.png",
        preview_rel="build-log/12_tripod_depth_preview.png",
        prompt=PROMPT_TRIPOD_DEPTH,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    GenStep(
        name="tripod_normals",
        stage="props",
        kind="normals",
        input_rel="assets/raw/props/tripod_turnaround.png",
        output_rel="assets/raw/props/tripod_normals.png",
        preview_rel="build-log/13_tripod_normals_preview.png",
        prompt=PROMPT_TRIPOD_NORMALS,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    GenStep(
        name="tripod_orm",
        stage="props",
        kind="orm",
        input_rel="assets/raw/props/tripod_turnaround.png",
        output_rel="assets/raw/props/tripod_orm.png",
        preview_rel="build-log/14_tripod_orm_preview.png",
        prompt=PROMPT_TRIPOD_ORM,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    # ---- Stage: props — Prop 3: Battered Survey Sample Crate (4 calls) ----
    GenStep(
        name="crate_turnaround",
        stage="props",
        kind="turnaround",
        input_rel=None,
        output_rel="assets/raw/props/crate_turnaround.png",
        preview_rel="build-log/15_crate_turnaround_preview.png",
        prompt=PROMPT_CRATE_TURNAROUND,
        image_size="2K",
        aspect_ratio="3:2",
        thinking_level="high",
    ),
    GenStep(
        name="crate_depth",
        stage="props",
        kind="depth",
        input_rel="assets/raw/props/crate_turnaround.png",
        output_rel="assets/raw/props/crate_depth.png",
        preview_rel="build-log/16_crate_depth_preview.png",
        prompt=PROMPT_CRATE_DEPTH,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    GenStep(
        name="crate_normals",
        stage="props",
        kind="normals",
        input_rel="assets/raw/props/crate_turnaround.png",
        output_rel="assets/raw/props/crate_normals.png",
        preview_rel="build-log/17_crate_normals_preview.png",
        prompt=PROMPT_CRATE_NORMALS,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
    GenStep(
        name="crate_orm",
        stage="props",
        kind="orm",
        input_rel="assets/raw/props/crate_turnaround.png",
        output_rel="assets/raw/props/crate_orm.png",
        preview_rel="build-log/18_crate_orm_preview.png",
        prompt=PROMPT_CRATE_ORM,
        image_size="2K",
        aspect_ratio=None,
        thinking_level="medium",
    ),
]

STEP_BY_NAME = {s.name: s for s in STEPS}


# ---------------------------------------------------------------------------
# API key loading (never printed or logged)
# ---------------------------------------------------------------------------

def load_api_key(key_file: str | None) -> str:
    """Read API key cleanly from --key-file or GEMINI_API_KEY env var. Never prints key."""
    if key_file:
        path = Path(key_file).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Key file not found: {path}")
        key = path.read_text(encoding="utf-8").strip()
        # Handle files that accidentally contain KEY=... or multiple lines
        if "\n" in key:
            for line in key.splitlines():
                stripped = line.strip()
                if stripped and not stripped.startswith("#"):
                    key = stripped
                    break
        if "=" in key and key.split("=", 1)[0].strip().upper() in {"GEMINI_API_KEY", "GOOGLE_API_KEY"}:
            key = key.split("=", 1)[1].strip().strip('"').strip("'")
        if not key:
            raise ValueError(f"Key file is empty: {path}")
        return key

    env_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if not env_key:
        raise ValueError(
            "No API key provided. Pass --key-file <path> or set GEMINI_API_KEY in the environment."
        )
    return env_key


# ---------------------------------------------------------------------------
# Input image preparation & request payload construction
# ---------------------------------------------------------------------------

def encode_input_image(path: Path, max_bytes: int = MAX_INPUT_BYTES) -> tuple[str, str, int]:
    """Prepare input image per Cookbook rules: EXIF transpose, strip ICC, RGB, PNG (<15 MB) else JPEG."""
    with Image.open(path) as raw:
        img = ImageOps.exif_transpose(raw).convert("RGB")
        # Recreate clean image without ICC profile or ancillary metadata
        clean = Image.frombytes("RGB", img.size, img.tobytes())

    buf = io.BytesIO()
    clean.save(buf, format="PNG", optimize=True)
    png_bytes = buf.getvalue()
    if len(png_bytes) <= max_bytes:
        return base64.b64encode(png_bytes).decode("ascii"), "image/png", len(png_bytes)

    # Fallback for >14.5 MB images (e.g. 4K lossless PNG orthophoto)
    for quality, subsampling in [(95, 0), (92, 0), (92, 2), (88, 2), (84, 2), (76, 2)]:
        jbuf = io.BytesIO()
        clean.save(jbuf, format="JPEG", quality=quality, subsampling=subsampling, optimize=True)
        jpg_bytes = jbuf.getvalue()
        if len(jpg_bytes) <= max_bytes:
            return base64.b64encode(jpg_bytes).decode("ascii"), "image/jpeg", len(jpg_bytes)

    raise ValueError(f"Input image {path} still exceeds {max_bytes:,} bytes even after JPEG compression.")


def build_request_payload(
    step: GenStep,
    input_b64: str | None = None,
    input_mime: str | None = None,
) -> dict[str, Any]:
    """Build exact Gemini Interactions REST API JSON payload."""
    response_format: dict[str, Any] = {
        "type": "image",
        "image_size": step.image_size,
        "mime_type": "image/png",
    }
    if step.aspect_ratio is not None:
        response_format["aspect_ratio"] = step.aspect_ratio

    if step.input_rel is None:
        input_field: Any = step.prompt
    else:
        assert input_b64 is not None and input_mime is not None
        input_field = [
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "image",
                        "data": input_b64,
                        "mime_type": input_mime,
                        "resolution": "high",
                    },
                    {
                        "type": "text",
                        "text": step.prompt,
                    },
                ],
            }
        ]

    return {
        "model": MODEL_ID,
        "input": input_field,
        "generation_config": {
            "thinking_level": step.thinking_level,
        },
        "response_format": response_format,
        "stream": False,
    }


# ---------------------------------------------------------------------------
# Response parsing & metadata sanitization
# ---------------------------------------------------------------------------

def _extract_image_from_part(part: Any) -> tuple[str, str] | None:
    if not isinstance(part, dict):
        return None
    if part.get("type") == "image":
        data = part.get("data")
        if isinstance(data, str) and len(data) > 64:
            return data, str(part.get("mime_type") or part.get("mimeType") or "image/png")
    for key in ("inline_data", "inlineData"):
        inline = part.get(key)
        if isinstance(inline, dict):
            data = inline.get("data")
            if isinstance(data, str) and len(data) > 64:
                return data, str(inline.get("mime_type") or inline.get("mimeType") or "image/png")
    return None


def extract_image_and_texts(response_json: dict[str, Any]) -> tuple[bytes, str, list[str]]:
    """Extract final generated image from outputs[], outputs[].content[], and steps[].content[]."""
    found_images: list[tuple[str, str, str]] = []
    texts: list[str] = []

    def inspect_container(items: Any, source: str) -> None:
        if not isinstance(items, list):
            return
        for item in items:
            if not isinstance(item, dict):
                continue
            img = _extract_image_from_part(item)
            if img is not None:
                found_images.append((img[0], img[1], source))
            if item.get("type") == "text" and isinstance(item.get("text"), str):
                texts.append(item["text"])
            nested = item.get("content")
            if isinstance(nested, list):
                inspect_container(nested, f"{source}.content")

    # Check outputs[] first (final outputs), then steps[].content[] as
    inspect_container(response_json.get("outputs"), "outputs")
    if not found_images:
        steps = response_json.get("steps")
        if isinstance(steps, list):
            for idx, st in enumerate(steps):
                if isinstance(st, dict):
                    inspect_container(st.get("content"), f"steps[{idx}].content")

    if not found_images:
        # Extra defensive fallback: search candidates[].content.parts[] if API wrapper differs
        candidates = response_json.get("candidates")
        if isinstance(candidates, list):
            for idx, cand in enumerate(candidates):
                if isinstance(cand, dict) and isinstance(cand.get("content"), dict):
                    inspect_container(cand["content"].get("parts"), f"candidates[{idx}].parts")

    if not found_images:
        snippet = " | ".join(t[:160] for t in texts[:3]) if texts else "(no text output)"
        raise RuntimeError(f"No image data found in Gemini Interactions response. Texts: {snippet}")

    # Prefer the last image in outputs (or last step image) so intermediate drafts are skipped
    b64_data, mime_type, _ = found_images[-1]
    raw_bytes = base64.b64decode(b64_data)
    return raw_bytes, mime_type, texts


def strip_base64_blobs(obj: Any) -> Any:
    """Recursively replace large base64 strings so saved metadata JSON stays compact."""
    if isinstance(obj, dict):
        cleaned: dict[str, Any] = {}
        for k, v in obj.items():
            if k in {"data", "imageBytes", "b64_json"} and isinstance(v, str) and len(v) > 256:
                cleaned[k] = f"<omitted base64: {len(v)} chars>"
            else:
                cleaned[k] = strip_base64_blobs(v)
        return cleaned
    if isinstance(obj, list):
        return [strip_base64_blobs(x) for x in obj]
    if isinstance(obj, str) and len(obj) > 4096:
        return f"<omitted long string: {len(obj)} chars>"
    return obj


# ---------------------------------------------------------------------------
# Lightweight quality diagnostics & build-log labeled preview generator
# ---------------------------------------------------------------------------

_HILBERT_CTRL = np.array(
    [
        [0, 0, 0],
        [1, 0, 0],
        [1, 1, 0],
        [0, 1, 0],
        [0, 1, 1],
        [0, 0, 1],
        [1, 0, 1],
        [1, 1, 1],
    ],
    dtype=np.float32,
)


def compute_diagnostics(img: Image.Image, kind: str) -> dict[str, Any]:
    """Compute fast non-blocking perception quality metrics for logs and previews."""
    rgb = np.asarray(img.convert("RGB"), dtype=np.uint8)
    h, w, _ = rgb.shape
    diag: dict[str, Any] = {"width": w, "height": h, "mode": img.mode}

    # Subsample large images by stride for sub-50ms diagnostics
    stride = max(1, min(h, w) // 512)
    sample = rgb[::stride, ::stride, :]

    if kind == "depth":
        px = sample.reshape(-1, 3).astype(np.float32) / 255.0
        non_bg = np.max(1.0 - px, axis=1) > 0.03  # exclude pure white infinity bg
        eval_px = px[non_bg] if np.any(non_bg) else px
        best_d = np.full(len(eval_px), np.inf, dtype=np.float32)
        for k in range(7):
            a, d = _HILBERT_CTRL[k], _HILBERT_CTRL[k + 1] - _HILBERT_CTRL[k]
            t = np.clip((eval_px - a) @ d, 0.0, 1.0)
            dist = np.linalg.norm(eval_px - (a + t[:, None] * d), axis=1)
            best_d = np.minimum(best_d, dist)
        diag["hilbert_on_curve_pct"] = round(float(np.mean(best_d < 0.12) * 100.0), 2)
        diag["hilbert_p95_err"] = round(float(np.percentile(best_d, 95)), 4)
        diag["summary"] = (
            f"Hilbert on-curve {diag['hilbert_on_curve_pct']:.1f}% | p95 err {diag['hilbert_p95_err']:.3f}"
        )
    elif kind == "normals":
        v = sample.astype(np.float32) / 127.5 - 1.0
        norms = np.linalg.norm(v, axis=-1)
        unit_frac = float(np.mean(np.abs(norms - 1.0) < 0.22))
        diag["unit_norm_frac"] = round(unit_frac, 4)
        diag["is_degenerate"] = bool(unit_frac < 0.50)
        flag = " [DEGENERATE!]" if diag["is_degenerate"] else ""
        diag["summary"] = f"unit_norm_frac {unit_frac * 100.0:.1f}%{flag}"
    elif kind == "water_mask":
        white_frac = float(np.mean(sample.max(axis=-1) > 127))
        diag["water_coverage_pct"] = round(white_frac * 100.0, 2)
        diag["summary"] = f"water mask coverage {diag['water_coverage_pct']:.2f}%"
    elif kind == "habitat_mask":
        palette = np.array(
            [
                [0, 255, 0],
                [255, 0, 255],
                [128, 128, 128],
                [255, 255, 0],
                [255, 64, 0],
                [0, 0, 255],
                [0, 0, 0],
            ],
            dtype=np.float32,
        )
        names = ["meadow", "flower", "basalt", "sand", "vent", "water", "other"]
        px = sample.reshape(-1, 3).astype(np.float32)
        d2 = np.sum((px[:, None, :] - palette[None, :, :]) ** 2, axis=-1)
        idx = np.argmin(d2, axis=1)
        pcts = {names[i]: round(float(np.mean(idx == i) * 100.0), 1) for i in range(len(names))}
        diag["class_pct"] = pcts
        diag["summary"] = " ".join(f"{k}:{v:.0f}%" for k, v in pcts.items() if v >= 0.5)
    elif kind == "turnaround":
        # Check chroma-magenta (#FF00FF) background fraction
        s = sample.astype(np.int32)
        is_mag = (s[..., 0] > 210) & (s[..., 1] < 55) & (s[..., 2] > 210)
        bg_pct = float(np.mean(is_mag) * 100.0)
        diag["chroma_magenta_bg_pct"] = round(bg_pct, 2)
        diag["summary"] = f"chroma-magenta bg {bg_pct:.1f}% | fg {100.0 - bg_pct:.1f}%"
    elif kind == "orm":
        fg = sample.max(axis=-1) > 8
        if np.any(fg):
            fg_px = sample[fg].astype(np.float32) / 255.0
            ao, rough, metal = fg_px.mean(axis=0)
            diag["fg_mean_ao"] = round(float(ao), 3)
            diag["fg_mean_roughness"] = round(float(rough), 3)
            diag["fg_mean_metalness"] = round(float(metal), 3)
            diag["summary"] = f"FG mean AO:{ao:.2f} R:{rough:.2f} M:{metal:.2f}"
        else:
            diag["summary"] = "warning: empty ORM"
    else:
        diag["summary"] = f"{w}x{h} {img.mode}"

    return diag


def save_labeled_preview(
    img: Image.Image,
    preview_path: Path,
    step: GenStep,
    diag: dict[str, Any],
) -> None:
    """Save a crisp labeled preview PNG into world/build-log/ with metadata banner."""
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    max_w = 1280
    w, h = img.size
    if w > max_w:
        scale = max_w / float(w)
        resample = (
            Image.Resampling.NEAREST
            if step.kind in {"depth", "water_mask", "habitat_mask"}
            else Image.Resampling.LANCZOS
        )
        resized = img.convert("RGB").resize((max_w, max(1, int(round(h * scale)))), resample=resample)
    else:
        resized = img.convert("RGB")

    banner_h = 54
    canvas = Image.new("RGB", (resized.width, resized.height + banner_h), (18, 20, 24))
    canvas.paste(resized, (0, banner_h))

    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, banner_h - 2, resized.width, banner_h - 1], fill=(72, 168, 224))
    font = ImageFont.load_default()
    line1 = f"{step.name}  |  {Path(step.output_rel).name}  ({w}x{h}, {step.image_size}, thinking={step.thinking_level})"
    line2 = diag.get("summary", "")
    draw.text((14, 10), line1, fill=(242, 246, 250), font=font)
    draw.text((14, 30), line2, fill=(166, 212, 245), font=font)

    canvas.save(preview_path, format="PNG", optimize=True)


# ---------------------------------------------------------------------------
# HTTP execution with exponential backoff retry
# ---------------------------------------------------------------------------

def call_interactions_api(
    session: requests.Session,
    api_key: str,
    payload: dict[str, Any],
    timeout_s: int,
) -> dict[str, Any]:
    """POST to Gemini Interactions REST API with exponential backoff on 429/5xx."""
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
    }
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.post(
                API_ENDPOINT,
                headers=headers,
                json=payload,
                timeout=(30, timeout_s),
            )
            if resp.status_code == 200:
                return resp.json()

            # Safe error body snippet (never touches api_key)
            body_preview = resp.text[:500].replace("\n", " ")
            if resp.status_code in RETRYABLE_STATUS_CODES and attempt < MAX_RETRIES:
                retry_after = resp.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    delay = min(90.0, float(retry_after))
                else:
                    delay = (4.0 * (2.2 ** (attempt - 1))) + random.uniform(0.5, 2.0)
                print(
                    f"  [retry {attempt}/{MAX_RETRIES}] HTTP {resp.status_code}; "
                    f"waiting {delay:.1f}s ({body_preview[:160]})",
                    flush=True,
                )
                time.sleep(delay)
                continue

            raise RuntimeError(f"Gemini Interactions API HTTP {resp.status_code}: {body_preview}")

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            last_error = exc
            if attempt < MAX_RETRIES:
                delay = (4.0 * (2.2 ** (attempt - 1))) + random.uniform(0.5, 2.0)
                print(
                    f"  [retry {attempt}/{MAX_RETRIES}] Network error ({type(exc).__name__}); "
                    f"waiting {delay:.1f}s",
                    flush=True,
                )
                time.sleep(delay)
                continue
            raise RuntimeError(
                f"Gemini Interactions API failed after {MAX_RETRIES} attempts: {type(exc).__name__}"
            ) from exc

    raise RuntimeError(f"Exhausted retries: {last_error}")


# ---------------------------------------------------------------------------
# CLI selection & orchestration
# ---------------------------------------------------------------------------

def select_steps(stage: str, only_args: list[str] | None) -> list[GenStep]:
    if only_args:
        wanted: list[str] = []
        for entry in only_args:
            for item in entry.split(","):
                name = item.strip()
                if name:
                    wanted.append(name)
        unknown = [n for n in wanted if n not in STEP_BY_NAME]
        if unknown:
            valid = ", ".join(s.name for s in STEPS)
            raise ValueError(f"Unknown --only step(s): {', '.join(unknown)}. Valid steps: {valid}")
        wanted_set = set(wanted)
        return [s for s in STEPS if s.name in wanted_set]

    if stage == "all":
        return list(STEPS)
    return [s for s in STEPS if s.stage == stage]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Nano Banana 3 terrain & 3D prop assets via Gemini Interactions REST API."
    )
    parser.add_argument(
        "--key-file",
        default=None,
        help="Path to text file containing Google AI Studio API key (falls back to GEMINI_API_KEY).",
    )
    parser.add_argument(
        "--stage",
        choices=("terrain", "props", "all"),
        default="all",
        help="Which generation stage to run (default: all).",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=None,
        help="Run only specific step name(s) (comma-separated or repeatable).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate assets even if output PNG already exists on disk.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print all planned requests, prompts, and file paths without calling the API or needing a key.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all defined generation steps and exit.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=240,
        help="HTTP read timeout in seconds per API call (default: 240).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    script_dir = Path(__file__).resolve().parent
    world_root = script_dir.parent

    if args.list:
        print(f"Defined steps ({len(STEPS)} total):")
        for idx, step in enumerate(STEPS, 1):
            in_str = step.input_rel or "(text-only)"
            ar_str = step.aspect_ratio or "match-input"
            print(
                f"  {idx:2d}. {step.name:<22s} stage={step.stage:<7s} "
                f"size={step.image_size:<2s} ar={ar_str:<11s} think={step.thinking_level:<6s} "
                f"{in_str} -> {step.output_rel}"
            )
        return 0

    try:
        selected = select_steps(args.stage, args.only)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if not selected:
        print("No steps selected.")
        return 0

    api_key: str | None = None
    if not args.dry_run:
        try:
            api_key = load_api_key(args.key_file)
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    print(
        f"Nano Banana 3 Asset Generator | endpoint={API_ENDPOINT} | model={MODEL_ID} | "
        f"steps={len(selected)} | dry_run={args.dry_run} | force={args.force}"
    )

    session = requests.Session()
    generated = 0
    skipped = 0

    for idx, step in enumerate(selected, 1):
        out_path = world_root / step.output_rel
        preview_path = world_root / step.preview_rel
        meta_path = out_path.with_suffix(".meta.json")
        in_path = (world_root / step.input_rel) if step.input_rel else None

        exists = out_path.is_file() and out_path.stat().st_size > 0

        if args.dry_run:
            status = "SKIP (exists)" if (exists and not args.force) else "WOULD RUN"
            placeholder_payload = build_request_payload(
                step,
                input_b64=f"<base64 of {step.input_rel}>" if step.input_rel else None,
                input_mime="image/png" if step.input_rel else None,
            )
            in_exists_note = ""
            if in_path is not None:
                in_exists_note = " [present]" if in_path.is_file() else " [pending upstream step]"
            print(f"\n=== [{idx}/{len(selected)}] {step.name} ({step.stage}) — {status} ===")
            print(f"  POST     : {API_ENDPOINT}")
            print(f"  Headers  : Content-Type: application/json | X-Goog-Api-Key: <REDACTED>")
            print(f"  Input    : {in_path if in_path else '(text-only)'}{in_exists_note}")
            print(f"  Output   : {out_path}")
            print(f"  Metadata : {meta_path}")
            print(f"  Preview  : {preview_path}")
            # Show exact payload skeleton (with prompt printed cleanly below)
            preview_json = dict(placeholder_payload)
            if isinstance(preview_json["input"], str):
                preview_json["input"] = f"<prompt: {len(step.prompt)} chars>"
            else:
                preview_json["input"] = [
                    {
                        "type": "user_input",
                        "content": [
                            {
                                "type": "image",
                                "data": f"<base64 of {step.input_rel}>",
                                "mime_type": "image/png (or jpeg if >14.5MB)",
                                "resolution": "high",
                            },
                            {"type": "text", "text": f"<prompt: {len(step.prompt)} chars>"},
                        ],
                    }
                ]
            print(f"  Payload  : {json.dumps(preview_json, indent=2)}")
            print(f"  Prompt   :\n{step.prompt}")
            continue

        if exists and not args.force:
            print(f"[{idx}/{len(selected)}] SKIP {step.name} (already exists: {out_path})")
            skipped += 1
            continue

        if in_path is not None and not in_path.is_file():
            print(
                f"ERROR: Missing required input for {step.name}: {in_path}",
                file=sys.stderr,
            )
            return 1

        print(
            f"[{idx}/{len(selected)}] RUN  {step.name} "
            f"(size={step.image_size}, think={step.thinking_level}, ar={step.aspect_ratio or 'match'})...",
            flush=True,
        )

        input_b64: str | None = None
        input_mime: str | None = None
        input_bytes_len = 0
        if in_path is not None:
            input_b64, input_mime, input_bytes_len = encode_input_image(in_path)
            print(
                f"  input encoded: {in_path.name} ({input_mime}, {input_bytes_len / 1024:.1f} KB)",
                flush=True,
            )

        payload = build_request_payload(step, input_b64=input_b64, input_mime=input_mime)

        t0 = time.perf_counter()
        assert api_key is not None
        response_json = call_interactions_api(session, api_key, payload, timeout_s=args.timeout)
        elapsed_s = time.perf_counter() - t0

        raw_img_bytes, returned_mime, response_texts = extract_image_and_texts(response_json)

        with Image.open(io.BytesIO(raw_img_bytes)) as decoded:
            decoded.load()
            final_img = decoded.copy()

        out_path.parent.mkdir(parents=True, exist_ok=True)
        final_img.save(out_path, format="PNG", optimize=True)

        diag = compute_diagnostics(final_img, step.kind)
        save_labeled_preview(final_img, preview_path, step, diag)

        meta_record = {
            "step": step.name,
            "stage": step.stage,
            "kind": step.kind,
            "model": MODEL_ID,
            "endpoint": API_ENDPOINT,
            "input_file": step.input_rel,
            "input_mime": input_mime,
            "input_bytes": input_bytes_len,
            "output_file": step.output_rel,
            "preview_file": step.preview_rel,
            "returned_mime": returned_mime,
            "image_size_requested": step.image_size,
            "aspect_ratio_requested": step.aspect_ratio,
            "thinking_level": step.thinking_level,
            "elapsed_sec": round(elapsed_s, 2),
            "diagnostics": diag,
            "response_texts": response_texts,
            "raw_response_sanitized": strip_base64_blobs(response_json),
        }
        meta_path.write_text(json.dumps(meta_record, indent=2), encoding="utf-8")

        generated += 1
        print(
            f"  OK   {out_path.name} ({final_img.size[0]}x{final_img.size[1]}, "
            f"{out_path.stat().st_size / 1024:.1f} KB, {elapsed_s:.1f}s) | {diag.get('summary', '')}",
            flush=True,
        )

    if args.dry_run:
        print(f"\nDry run complete: {len(selected)} steps inspected, 0 API calls made.")
    else:
        print(f"\nDone: {generated} generated, {skipped} skipped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
