"""Shared library: haze, light wave, clock and the common building materials. Every other part links these."""
import os; os.environ['BUILD_SHARED'] = '1'
from core import *
import mats as M, arch as A
fresh(); A.mset(True); M.steel(); M.water(); M.paving(); M.ground(); clock(); wave_group(); fog_group()
for m in D.materials: m.use_fake_user = True
for g in D.node_groups: g.use_fake_user = True
save('shared')
