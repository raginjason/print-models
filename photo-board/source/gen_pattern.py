"""Outlines of the photo board's black pattern, from the ChArUco boards OpenCV defines.
Writes pattern.json: for each board, the black regions as rings (print coordinates, mm) and the
board's outline. Checks the drawn pattern against OpenCV's own image of the board, and that OpenCV
finds every marker in a picture drawn from these outlines, before it writes anything.

Coordinates: a board is modelled the way it prints, pattern face down on the bed (z = 0) and
seen from above, so the pattern is mirrored left to right. Turned over for use, it reads true.
Usage: python gen_pattern.py   (writes pattern.json beside this file)"""
import json, math, sys
from pathlib import Path
import numpy as np
import cv2
from shapely.geometry import Polygon, box, MultiPolygon
from shapely.ops import unary_union

P = {
    'sq': 20.0,          # checker square, mm (the size a measuring script is told)
    'mk': 15.0,          # ArUco marker inside each white square, mm
    'margin': 10.0,      # white margin round the pattern, holds the ticks
    'dict': 'DICT_4X4_250',
    # every board has its own marker ids, so a picture with several boards in it tells them apart
    # sized so each board leaves a strip of the P3C's 256 mm plate free for the prime tower
    'floor': {'cols': 9, 'rows': 9, 'first_id': 0},      # 200 x 200 floor tile, ids 0-39
    'floor2': {'cols': 9, 'rows': 9, 'first_id': 40},    # second floor tile, ids 40-79
    'wall': {'cols': 9, 'rows': 7, 'first_id': 200},     # 200 x 160 back wall, ids 200-230
    # a third floor tile would take ids 80-119 (DICT_4X4_250 has 250)
    'corner_r': 6.0,     # board corner radius
    'tick_w': 1.0,       # tick line width (two 0.45 mm lines and a little)
    'tick_in': 1.5,      # ticks start this far in from the board edge (clear of the bed chamfer)
    'tick_long': 5.0,    # tick length every 10 mm
    'tick_short': 3.0,   # tick length every 5 mm
    'gap': 0.01,         # black cells that touch only at a corner are pulled 0.01 mm apart
}

def board(spec):
    d = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, P['dict']))
    n_white = (spec['cols'] * spec['rows']) // 2
    ids = np.arange(spec['first_id'], spec['first_id'] + n_white)
    return cv2.aruco.CharucoBoard((spec['cols'], spec['rows']), P['sq'], P['mk'], d, ids), d

def black_regions(spec):
    """Black regions in the board's own frame: x right, y down from the pattern's top left corner,
    as OpenCV draws it."""
    b, d = board(spec)
    sq = P['sq']; cells = []
    for r in range(spec['rows']):
        for c in range(spec['cols']):
            if (r + c) % 2 == 0:               # OpenCV's ChArUco starts with a black square at top left
                cells.append(box(c*sq, r*sq, (c+1)*sq, (r+1)*sq))
    nb = d.markerSize + 2                      # marker bits plus its one-bit black border
    for corners, mid in zip(b.getObjPoints(), b.getIds().ravel()):
        cn = np.array(corners)[:, :2]
        x0, y0 = cn.min(0); s = (cn.max(0) - cn.min(0))[0]
        img = cv2.aruco.generateImageMarker(d, int(mid), nb, borderBits=1)
        cell = s / nb
        for i in range(nb):
            for j in range(nb):
                if img[i, j] < 128:
                    cells.append(box(x0 + j*cell, y0 + i*cell, x0 + (j+1)*cell, y0 + (i+1)*cell))
    # union, then pull apart cells that touch only at a corner, so every ring is simple
    u = unary_union(cells).buffer(-P['gap'], join_style='mitre')
    return [g for g in (u.geoms if isinstance(u, MultiPolygon) else [u])]

def ticks(W, H):
    """Ruler ticks in the margin on all four sides, every 5 mm from the pattern's corner, in board
    frame coordinates relative to the outer edge (x right, y down)."""
    m = P['margin']; out = []
    def tick(pos, side):
        k = round((pos - m) / 5.0)
        L = P['tick_long'] if k % 2 == 0 else P['tick_short']
        a, b = pos - P['tick_w']/2, pos + P['tick_w']/2
        t0, t1 = P['tick_in'], P['tick_in'] + L
        return {'top': box(a, t0, b, t1), 'bottom': box(a, H - t1, b, H - t0),
                'left': box(t0, a, t1, b), 'right': box(W - t1, a, W - t0, b)}[side]
    for x in np.arange(m, W - m + 0.01, 5.0):
        out += [tick(x, 'top'), tick(x, 'bottom')]
    for y in np.arange(m, H - m + 0.01, 5.0):
        out += [tick(y, 'left'), tick(y, 'right')]
    return out

def rounded_rect(W, H, r, n=12):
    pts = []
    for cx, cy, a0 in [(W-r, r, -90), (W-r, H-r, 0), (r, H-r, 90), (r, r, 180)]:
        for k in range(n + 1):
            a = math.radians(a0 + 90*k/n); pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return pts

def raster(polys, W, H, px):
    """Picture of the pattern as seen in use (board frame, y down), white background."""
    img = np.full((int(round(H*px)), int(round(W*px))), 255, np.uint8)
    for p in polys:
        cv2.fillPoly(img, [np.round(np.array(p.exterior.coords)*px).astype(np.int32)], 0)
        for hole in p.interiors:
            cv2.fillPoly(img, [np.round(np.array(hole.coords)*px).astype(np.int32)], 255)
    return img

def check(name, spec, regions):
    b, _ = board(spec)
    px = 10
    W, H = spec['cols']*P['sq'], spec['rows']*P['sq']
    mine = raster(regions, W, H, px)
    ref = b.generateImage((int(W*px), int(H*px)), marginSize=0, borderBits=1)
    # the two pictures round cell edges differently by a pixel, so only differences wider than
    # 3 pixels (0.3 mm) count: a wrong marker bit is 25 pixels across
    d = (np.abs(mine.astype(int) - ref.astype(int)) > 127).astype(np.uint8)
    diff = float(np.mean(cv2.erode(d, np.ones((3, 3), np.uint8))))
    assert diff == 0, f'{name}: drawn pattern differs from OpenCV over {diff:.4%} of the board'
    pic = cv2.copyMakeBorder(mine, 100, 100, 100, 100, cv2.BORDER_CONSTANT, value=255)
    cc, ci, mc, mi = cv2.aruco.CharucoDetector(b).detectBoard(pic)
    n_mk = len(b.getIds()); n_cn = (spec['cols']-1)*(spec['rows']-1)
    assert mi is not None and len(mi) == n_mk, f'{name}: found {0 if mi is None else len(mi)} of {n_mk} markers'
    assert ci is not None and len(ci) == n_cn, f'{name}: found {0 if ci is None else len(ci)} of {n_cn} corners'
    assert set(mi.ravel()) == set(b.getIds().ravel())
    return {'pixel_diff': round(diff, 5), 'markers': int(len(mi)), 'corners': int(len(ci))}

def to_print(poly, W, H, m):
    """Board frame (x right, y down, from the pattern's corner) to print coordinates: the board
    turned face down about its Y axis, so x is mirrored; y up from the board's front edge."""
    def f(c): return [(round(W - (m + x), 4), round(H - (m + y), 4)) for x, y in c]
    ext = f(poly.exterior.coords)[:-1]
    return {'outer': ext, 'holes': [f(h.coords)[:-1] for h in poly.interiors]}

def main():
    out = {'P': P, 'boards': {}}
    m = P['margin']
    for name in ('floor', 'floor2', 'wall'):
        spec = P[name]
        regions = black_regions(spec)
        result = check(name, spec, regions)
        W, H = spec['cols']*P['sq'] + 2*m, spec['rows']*P['sq'] + 2*m
        # ticks are drawn in outer-edge frame; shift them into the pattern frame (subtract margin)
        tk = [Polygon([(x - m, y - m) for x, y in t.exterior.coords]) for t in ticks(W, H)]
        rings = [to_print(p, W, H, m) for p in regions + tk]
        out['boards'][name] = {'W': W, 'H': H, 'rings': rings, 'outline': rounded_rect(W, H, P['corner_r']),
                               'check': result, 'black_area': round(sum(p.area for p in regions + tk), 1)}
        print(name, W, 'x', H, 'regions', len(rings), result)
    Path(__file__).with_name('pattern.json').write_text(json.dumps(out))

if __name__ == '__main__':
    main()
