"""Checks the exported pattern meshes in print/ read as the right ChArUco boards once the printed
board is turned face up: draws each pattern mesh's bed face as a picture seen from the front,
runs OpenCV's ChArUco detector on it and measures the board from the corners it finds.
Usage: python check_print.py   (after the export; prints the results and fails on a mismatch)"""
import json, sys
from pathlib import Path
import numpy as np, cv2
here = Path(__file__).parent
sys.path.insert(0, str(here))
from gen_pattern import P, board
from meshio import read_stl, normals

def picture(tri, W, H, y0, px=8):
    bed = (np.abs(tri[:, :, 2]).max(1) < 1e-6) & (normals(tri)[:, 2] < -0.5)   # faces on the bed, z = 0
    img = np.full((int(H*px), int(W*px)), 255, np.uint8)
    for t in tri[bed]:
        # turned face up about the Y axis: x mirrors back; y from the board's back edge downwards
        u = (W - t[:, 0]) * px; w = (H - (t[:, 1] - y0)) * px
        cv2.fillPoly(img, [np.round(np.stack([u, w], 1) * 16).astype(np.int32)], 0, shift=4)
    return img, px

out = {}
meta = json.loads((here / 'build_meta.json').read_text())
pat = json.loads((here / 'pattern.json').read_text())
for name, y0 in (('floor', 0.0), ('floor2', meta['P']['floor2_at']), ('wall', meta['P']['wall_at'])):
    spec = P[name]; bd = pat['boards'][name]
    tri = read_stl(here.parent / 'print' / f'{name}-pattern.stl')
    img, px = picture(tri, bd['W'], bd['H'], y0)
    img = cv2.copyMakeBorder(img, 80, 80, 80, 80, cv2.BORDER_CONSTANT, value=255)
    b, _ = board(spec)
    cc, ci, mc, mi = cv2.aruco.CharucoDetector(b).detectBoard(img)
    n_mk, n_cn = len(b.getIds()), (spec['cols'] - 1) * (spec['rows'] - 1)
    found = 0 if mi is None else len(mi)
    obj, imp = b.matchImagePoints(cc, ci)
    Hm, _ = cv2.findHomography(imp.reshape(-1, 2), obj.reshape(-1, 3)[:, :2])
    # the board's corners in the picture, mapped back to mm: where the pattern's outer corners are
    m = P['margin']
    corners_px = np.float32([[80 + m*px, 80 + m*px], [80 + (bd['W']-m)*px, 80 + m*px], [80 + m*px, 80 + (bd['H']-m)*px]])
    mm = cv2.perspectiveTransform(corners_px.reshape(-1, 1, 2), Hm).reshape(-1, 2)
    span_x = float(np.linalg.norm(mm[1] - mm[0])); span_y = float(np.linalg.norm(mm[2] - mm[0]))
    ids_ok = mi is not None and set(mi.ravel()) == set(b.getIds().ravel())
    out[name] = {'markers': f'{found} of {n_mk}', 'corners': f'{0 if ci is None else len(ci)} of {n_cn}',
                 'ids_match': bool(ids_ok), 'pattern_mm': [round(span_x, 2), round(span_y, 2)],
                 'expected_mm': [spec['cols']*P['sq'], spec['rows']*P['sq']]}
    assert found == n_mk and ids_ok and len(ci) == n_cn, f'{name}: {out[name]}'
    assert abs(span_x - spec['cols']*P['sq']) < 0.2 and abs(span_y - spec['rows']*P['sq']) < 0.2, f'{name}: {out[name]}'
print(json.dumps(out, indent=1))
