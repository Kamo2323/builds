"""The hall is put together here. Each part has its own file."""
import kit
import part_books, part_cases, part_ceiling, part_floor, part_small, part_windows
from kit import Geometry

PARTS = {'floor':part_floor, 'windows':part_windows, 'ceiling':part_ceiling,
         'cases':part_cases, 'books':part_books, 'small':part_small}


def arrange(g):
    """Build all parts in a fixed order. Return the places of the lit bulbs."""
    lamps = []
    for part in PARTS.values():
        g.use(part)
        lamps += part.build(g) or []
    g.chunk('End')
    return lamps


def build(grey=True):
    """Return world coordinates of lit lamp bulbs for the lighting pass."""
    lamps = arrange(Geometry(grey,kit.blender_writer(grey)))
    for part in PARTS.values():
        # A part may add Blender objects of its own, for example instances or sculpted meshes.
        if hasattr(part,'objects'):
            part.objects(grey)
    return lamps
