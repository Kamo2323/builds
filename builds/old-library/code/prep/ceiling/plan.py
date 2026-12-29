"""Shared plan of the boarded ceiling. The baking script and part_ceiling.py both use these numbers.
part_ceiling.py carries its own copy."""
HALF, LENGTH, HEIGHT = 6.2, 27.6, 6.45
ROWS = (3.6, 6.8, 10., 13.2, 16.4, 19.6, 22.8, 26.)
TRUSS = tuple(round(y-.605, 3) for y in ROWS)
RIB = .11                     # half width of the rib over every truss
PURLIN = 3.70                 # the side purlins
XS = ((-6.08, -3.80, 2), (-3.60, -.14, 3), (.14, 3.60, 3), (3.80, 6.08, 2))   # fields between purlins and their panels


def fields():
    """Every field between heavy timbers: bay, x0, x1, columns, y0, y1, rows."""
    edges = (0.,)+TRUSS+(LENGTH,)
    for b, (a, c) in enumerate(zip(edges, edges[1:])):
        y0, y1 = a+(RIB if b else .06), c-(RIB if c < LENGTH else .06)
        for x0, x1, n in XS:
            yield b, x0, x1, n, y0, y1, max(2, round((y1-y0)/1.0))
