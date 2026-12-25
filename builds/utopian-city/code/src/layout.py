"""Every shared position and time in the film. Metres and seconds. +Y runs down the canal toward the joint tower at the origin."""
from math import sin, cos, radians, pi, sqrt
FPS = 30; DUR = 30.0; NF = 900
JOINT_Z = 204.0            # height where the two towers meet
RING_C = (0.0, 450.0); RING_R = 450.0; RING_Z = 352.0   # centre line of the ring body
RING_W = 58.0              # width of the ring body
import os; SUN_AZ, SUN_EL = map(float, os.environ.get('SUN', '-22.5,12.9').split(','))      # the sun in the sky: degrees, azimuth measured from +Y toward +X
KEY_AZ, KEY_EL = map(float, os.environ.get('KEY', '-78,20').split(','))      # the light itself comes from further round, so walls get a sunny side and still agree with the sun you see
def direction(az, el): return (sin(radians(az)) * cos(radians(el)), cos(radians(az)) * cos(radians(el)), sin(radians(el)))
SUN, KEY = direction(SUN_AZ, SUN_EL), direction(KEY_AZ, KEY_EL)
KEY2 = direction(*map(float, os.environ.get('KEY2', '-82,24').split(','))); KEY_CUT = 345      # until this frame, deep inside the tower, the light comes from further round so the city faces the camera in the sun. After it KEY takes over
KEY3 = direction(*map(float, os.environ.get('KEY3', '-115,31').split(',')))      # until the same frame, the city below the ring has its own, more frontal sun. Otherwise the camera sees only shaded walls from above
T_LOCK = 27.3; WAVE_V = 190.0    # the towers lock, then light spreads at this speed. This is the end of the film
HOOP = (-366.0, 32.0, 22.0)      # flower ring over the canal: y, height of its middle, radius
T_RING = 1.0; T_BLOOM = 6.5; T_GATE = 13.4; T_CANOPY = 13.9; T_PROM = 16.0; T_BRIDGE = 15.1; T_CANAL = 19.0      # when the camera passes: ring people, the lower flower opens, the gate, the first canopy leaves, the middle of the promenade, the bridge closes, the canal
CANAL_W = 56.0; BANK_Z = 2.6; WATER_Z = 0.0
PROM_X = -44.0             # centre line of the promenade on the left bank
PROM_Y = (-190.0, -62.0)
TERRACE = (-62.0, -434.0, 138.0)
BRIDGE_Y = -262.0
def ring_pt(deg, r=None, z=None):
    """Point on the ring. 0 degrees is right above the joint tower, positive goes toward +X."""
    r = RING_R if r is None else r; a = radians(deg)
    return (RING_C[0] + r * sin(a), RING_C[1] - r * cos(a), RING_Z if z is None else z)
def wave_t(p):
    """Second at which the light wave reaches point p."""
    return T_LOCK + sqrt(p[0]**2 + p[1]**2 + (p[2] - JOINT_Z)**2) / WAVE_V

# waterways as signed distance (negative is water). The city outside the canal corridor uses these on one flat ground.
RCANAL = (0.0, 450.0, 262.0, 19.0)      # round canal under the ring: centre, radius, half width
COAST = 1720.0
DECK = (-114.0, -24.0)      # part of the ring garden that the camera flies over, in degrees: full detail, people and boats
STREETS = (72.0, 297.0, 96.0)          # street plan round the lake: distance between ring roads, one road's radius, block length
FAR_RINGS = [   # x, y, height, radius, tilt x, tilt y (degrees), second when it lights up
 (-1150, 3300, 470, 470,  7, -4, 28.85), (1250, 3900, 520, 560,  6, 7, 27.78), (-3300, 5200, 700, 800, 9, 5, 28.85), (150, 6100, 820, 900, 10, -5, 28.2), (3600, 6900, 900, 1000, 9, -4, 28.55)]      # near ones first
