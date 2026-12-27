"""Measure things in a photo of the photo board.
Finds each board in the picture (floor tile, floor tile 2, wall) by its markers, works out where the
board's plane is, and writes a straightened top-down picture of that plane with a 10 mm grid, so sizes
can be read off it. With --points, also gives the distance in mm between pairs of pixels in the photo.

Sizes are true only on the board's plane: a point that stands up off it (the top of a tall part) looks
bigger and further from the camera. Measure heights in a side shot against the wall.

Usage: python measure.py PHOTO [--out straight.png] [--board floor|floor2|wall] [--px-per-mm 5]
                         [--pad 150] [--points x1,y1,x2,y2 ...]
Prints JSON: the boards found (markers, corners, reprojection error in mm) and any distances."""
import argparse, json, sys
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).parent))
from gen_pattern import P, board

def find(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    out = {}
    for name in ('floor', 'floor2', 'wall'):
        b, _ = board(P[name])
        cc, ci, mc, mi = cv2.aruco.CharucoDetector(b).detectBoard(gray)
        if ci is None or len(ci) < 6: continue
        obj, imp = b.matchImagePoints(cc, ci)
        obj, imp = obj.reshape(-1, 3)[:, :2], imp.reshape(-1, 2)
        Hm, inl = cv2.findHomography(imp, obj, cv2.RANSAC, 3.0)    # photo pixels -> mm on the board, y down
        err = np.linalg.norm(cv2.perspectiveTransform(imp.reshape(-1, 1, 2), Hm).reshape(-1, 2) - obj, axis=1)
        mine = np.isin(mi.ravel(), b.getIds().ravel()) if mi is not None else np.zeros(0, bool)
        out[name] = {'H': Hm, 'markers': int(mine.sum()), 'corners': int(len(ci)),
                     'err_mm_mean': round(float(err.mean()), 3), 'err_mm_max': round(float(err.max()), 3)}
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('photo'); ap.add_argument('--out'); ap.add_argument('--board')
    ap.add_argument('--px-per-mm', type=float, default=5.0); ap.add_argument('--pad', type=float, default=150.0)
    ap.add_argument('--points', nargs='*', default=[])
    a = ap.parse_args()
    img = cv2.imread(a.photo)
    if img is None: sys.exit(f'cannot read {a.photo}')
    found = find(img)
    if not found: sys.exit('no board found: is the whole of at least a few squares in the picture, in focus?')
    name = a.board or max(found, key=lambda n: found[n]['corners'])
    if name not in found: sys.exit(f'{name} not found; found {list(found)}')
    Hm = found[name]['H']
    res = {'boards': {n: {k: v for k, v in d.items() if k != 'H'} for n, d in found.items()}, 'measured_on': name,
           'distances_mm': []}
    for p in a.points:
        x1, y1, x2, y2 = map(float, p.split(','))
        q = cv2.perspectiveTransform(np.float32([[[x1, y1]], [[x2, y2]]]), Hm).reshape(-1, 2)
        res['distances_mm'].append({'pixels': [x1, y1, x2, y2], 'mm': round(float(np.linalg.norm(q[1] - q[0])), 1)})
    if a.out:
        sp = P[name]; W, Hh = sp['cols']*P['sq'], sp['rows']*P['sq']; s, pad = a.px_per_mm, a.pad
        S = np.array([[s, 0, pad*s], [0, s, pad*s], [0, 0, 1]])           # mm -> output pixels
        size = (int((W + 2*pad)*s), int((Hh + 2*pad)*s))
        straight = cv2.warpPerspective(img, S @ Hm, size, flags=cv2.INTER_CUBIC)
        for k in range(-int(pad)//10*10, int(W + pad) + 1, 10):         # a 10 mm grid, darker every 50 mm
            c = (0, 0, 255) if k % 50 == 0 else (0, 160, 255)
            x = int((k + pad)*s); cv2.line(straight, (x, 0), (x, size[1]), c, 1)
        for k in range(-int(pad)//10*10, int(Hh + pad) + 1, 10):
            c = (0, 0, 255) if k % 50 == 0 else (0, 160, 255)
            y = int((k + pad)*s); cv2.line(straight, (0, y), (size[0], y), c, 1)
        cv2.imwrite(a.out, straight); res['straight'] = {'file': a.out, 'px_per_mm': s,
                                                         'origin_px': [pad*s, pad*s], 'grid_mm': 10}
    print(json.dumps(res, indent=1))

if __name__ == '__main__':
    main()
