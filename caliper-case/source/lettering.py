"""Letter outlines for the caliper case, adjusted so that a 0.4 mm nozzle can print them.

glyphs() reads text from a font as a shapely shape. printable() opens every gap and thickens every stroke that is
narrower than a printed line, and leaves the rest of the brushwork alone. It works on a fine pixel grid: the middle
line of a gap (or a stroke) is where the distance to its edges peaks, so a disc of the wanted width run along that
line gives the gap (or stroke) that width without touching its neighbours."""
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

def glyphs(t, size, prop):
    from matplotlib.textpath import TextPath
    out = Polygon()
    for q in TextPath((0, 0), t, size=size, prop=prop).to_polygons():
        out = out.symmetric_difference(Polygon(q).buffer(0))                     # counters are holes
    return out

def respace(s, size, knots):
    """Move a character's strokes apart up and down: knots are (from, to) heights as shares of the font size."""
    from shapely import transform, segmentize
    a, b = np.array(knots).T * size
    return transform(segmentize(s, .1), lambda p: np.column_stack([p[:, 0], np.interp(p[:, 1], a, b)])).buffer(0)

def pieces(s): return [q for q in getattr(s, 'geoms', [s]) if q.geom_type == 'Polygon' and q.area > 1e-6]

PX = .02          # pixel, mm
WEDGE = .35       # sine of half the angle: a sharper notch or tip than this counts as a gap or stroke, a blunter one as a corner
def _near(mask, reach):
    """Distance (mm) from each pixel to the nearest True one, up to `reach`."""
    n = int(np.ceil(reach / PX)); far = 10 * n + 10
    x = np.arange(mask.shape[1])
    left = np.maximum.accumulate(np.where(mask, x, -far), axis=1)                        # along each row first
    right = np.minimum.accumulate(np.where(mask, x, x[-1] + far)[:, ::-1], axis=1)[:, ::-1]
    row = np.pad(np.minimum(x - left, right - x).astype(float) ** 2, ((n, n), (0, 0)), constant_values=far ** 2)
    d = np.min([row[n + y:n + y + mask.shape[0]] + y * y for y in range(-n, n + 1)], axis=0)
    return np.minimum(np.sqrt(d) * PX, reach + PX)
def _midline(mask, reach):
    """Pixels along the middle of the parts of `mask` that are up to 2 x `reach` wide."""
    d = _near(~mask, reach + 3 * PX) * mask
    gy, gx = np.gradient(d, PX)
    return mask & (np.hypot(gx, gy) < WEDGE) & (d > 2.5 * PX) & (d < reach)
def _widen(mid, width): return _near(mid, width / 2) <= width / 2
def _blur(a, sigma):
    n = int(3 * sigma) + 1; k = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * sigma ** 2)); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(np.convolve, ax, a, k, 'same')
    return a

def printable(s, stroke, gap, detail=.03, rounds=4):
    """s with every stroke and gap at least as wide as asked. The outline is within `detail` mm, to keep the files small."""
    from matplotlib.path import Path
    import contourpy
    s = s.buffer(.05, quad_segs=4).buffer(-.1, quad_segs=4).buffer(.05, quad_segs=4)      # dry-brush nicks
    x0, y0, x1, y1 = s.buffer(.6).bounds
    xs, ys = np.arange(x0, x1, PX), np.arange(y0, y1, PX)
    pts = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2); ink = np.zeros(len(pts), bool)
    for q in pieces(s):
        for r in (q.exterior, *q.interiors): ink ^= Path(np.array(r.coords)).contains_points(pts)
    ink = ink.reshape(len(ys), len(xs))
    spine = _widen(_midline(ink, .7), stroke)                                            # opening a gap never cuts through a stroke
    for _ in range(rounds):
        ink &= ~_widen(_midline(~ink, gap / 2), gap)
        ink |= spine | _widen(_midline(ink, stroke / 2), stroke)
    out = Polygon()
    for q in contourpy.contour_generator(xs, ys, _blur(ink.astype(float), 1.5)).lines(.5):
        if len(q) > 3: out = out.symmetric_difference(Polygon(q).buffer(0))
    r = stroke / 2 - .03
    out = out.buffer(-r, quad_segs=6).buffer(r, quad_segs=6)                             # drop tips too fine to print
    out = out.buffer(r, quad_segs=6).buffer(-r, quad_segs=6)                             # and fill notches too fine to stay open
    return unary_union([q for q in pieces(out) if q.area > .1]).simplify(detail)

def printable_each(shapes, stroke, gap, detail=.03):
    """printable() for shapes that are at least `gap` apart, side by side on all cores; returns them in the same order."""
    import multiprocessing
    with multiprocessing.get_context('fork').Pool() as pool:
        return pool.starmap(printable, [(q, stroke, gap, detail) for q in shapes])

def too_narrow(s, width, corner=.002):
    """Area of the strokes and of the gaps in s that a circle `width` across doesn't fit into (mm2). Spots up to
    `corner` mm2 don't count: a circle never reaches into a sharp corner, and the nozzle only rounds it off."""
    def rest(a): return sum(q.area for q in pieces(a.difference(a.buffer(-width / 2, quad_segs=16).buffer(width / 2 + .02, quad_segs=16))) if q.area > corner)
    return rest(s), rest(s.buffer(3).difference(s))

def on_arc(t, size, prop, radius, gap, up=True):
    """Text along a circle, middle of the line at x=0 with its baseline at y=0 there. `up`: an arch, letter tops
    outwards; otherwise a bowl, letter tops towards the middle of the circle. The letters turn but don't bend, and
    move apart where they would be closer than `gap`. Returns one shape per word, and the angle of the line in degrees."""
    from matplotlib.textpath import TextPath
    s = 1 if up else -1; words, push, last = [[]], 0, None
    x0 = glyphs(t, size, prop).bounds[0]
    for i, c in enumerate(t):
        if c == ' ': words.append([]); last = None; continue
        end = TextPath((0, 0), t[:i + 1], size=size, prop=prop).get_extents().x1         # where the font puts this letter
        q = glyphs(c, size, prop); a, _, b, _ = q.bounds
        q = affinity.translate(q, -(a + b) / 2, s * radius)
        while True:
            k = affinity.rotate(q, -s * np.degrees((end - (b - a) / 2 - x0 + push) / radius), origin=(0, 0))
            if last is None or k.distance(last) >= gap: break
            push += .01
        words[-1].append(k); last = k
    angle = np.degrees((end - x0 + push) / radius)
    turn = lambda q: affinity.translate(affinity.rotate(q, s * angle / 2, origin=(0, 0)), 0, -s * radius)
    return [turn(unary_union(w)) for w in words], angle
