"""Pictures of the photo board for images/ (run after the export and make_plate.py):
  face.png    the faces of the three boards as seen in use, drawn from the exported pattern meshes
  setup.png   the boards as they are used: floor tiles face up, the wall standing in its feet
Usage: python render.py"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2
here = Path(__file__).parent
sys.path.insert(0, str(here))
from meshio import read_stl, normals
pat = json.loads((here / 'pattern.json').read_text())
meta = json.loads((here / 'build_meta.json').read_text()); P = meta['P']
img_dir = here.parent / 'images'
venv = here.parent.parent / '.venv' / 'bin'

# --- face.png: each board's bed face, turned face up (x mirrors back), on a grey background
px = 4
def face(name, y0):
    bd = pat['boards'][name]; W, H = bd['W'], bd['H']
    tri = read_stl(here.parent / 'print' / f'{name}-pattern.stl')
    bed = (np.abs(tri[:, :, 2]).max(1) < 1e-6) & (normals(tri)[:, 2] < -0.5)
    img = np.full((int(H*px), int(W*px)), 255, np.uint8)
    for t in tri[bed]:
        u = (W - t[:, 0]) * px; w = (H - (t[:, 1] - y0)) * px
        cv2.fillPoly(img, [np.round(np.stack([u, w], 1) * 16).astype(np.int32)], 0, shift=4)
    mask = np.zeros_like(img)                       # the rounded outline
    o = np.array(bd['outline']); o[:, 1] = H - o[:, 1]
    cv2.fillPoly(mask, [np.round(o*px*16).astype(np.int32)], 255, shift=4)
    img = np.where(mask > 0, img, 200).astype(np.uint8)
    return img
g = 20*px
tiles = [face('floor', 0.0), face('floor2', P['floor2_at']), face('wall', P['wall_at'])]
Hmax = max(t.shape[0] for t in tiles)
row = [np.full((Hmax, g), 200, np.uint8)]
for t in tiles:
    row += [np.vstack([np.full((Hmax - t.shape[0], t.shape[1]), 200, np.uint8), t]), np.full((Hmax, g), 200, np.uint8)]
canvas = np.hstack(row); canvas = cv2.copyMakeBorder(canvas, g, g + 60, 0, 0, cv2.BORDER_CONSTANT, value=200)
x = g
for t, label in zip(tiles, ['Floor tile (ids 0-59)', 'Floor tile 2 (ids 60-119)', 'Wall (ids 200-237)']):
    cv2.putText(canvas, label, (x, canvas.shape[0] - 30), cv2.FONT_HERSHEY_SIMPLEX, 1.3, 40, 3, cv2.LINE_AA)
    x += t.shape[1] + g
cv2.imwrite(str(img_dir / 'face.png'), canvas)

# --- setup.png: move the printed bodies into their places of use, then a snapshot
n_regions = {b: len(pat['boards'][k]['rings']) for b, k in (('FloorPattern', 'floor'), ('Floor2Pattern', 'floor2'), ('WallPattern', 'wall'))}
def members(b): return [b] + [f"{b} ({i})" for i in range(2, n_regions[b] + 1)] if b in n_regions else [b]
def mv(bodies, **kw): return {"command": "solid.move", "params": {"bodies": bodies, **kw}}
T = P['T']; cmds = []
W0 = pat['boards']['floor']['W']            # every board is this wide
floor = members('FloorBase') + members('FloorPattern')
floor2 = members('Floor2Base') + members('Floor2Pattern')
wall = members('WallBase') + members('WallPattern')
# a board turns face up about its Y axis: x mirrors back to how it reads, the face comes to the top
cmds += [mv(floor, axis=[0, 1, 0], origin=[W0/2, 0, T/2], angle="180 deg")]
cmds += [mv(floor2, axis=[0, 1, 0], origin=[W0/2, 0, T/2], angle="180 deg"),
         mv(floor2, translate=[0, -(W0 + 4) - P["floor2_at"], 0])]
# the wall: face up, then stood up about its bottom edge so its face looks at the floor, then into the feet
fy = pat['boards']['floor']['H'] + 3.0      # the feet's front edge, just behind the floor tiles
slot0 = 14.0                                 # the slot starts 14 mm back from a foot's front
cmds += [mv(wall, axis=[0, 1, 0], origin=[W0/2, 0, T/2], angle="180 deg"),
         mv(wall, axis=[1, 0, 0], origin=[0, P['wall_at'], 0], angle="90 deg"),
         mv(wall, translate=[0, fy + slot0 + P['slot_clear'] + T - P['wall_at'], P['foot_base']])]
# a foot prints on its side profile (x front to back, y up, z along the wall): stand it up and turn it
for nm, xl in (('FootLeft', 25.0), ('FootRight', W0 - 25.0 - P['foot_w'])):
    y0 = 0.0 if nm == 'FootLeft' else 60.0
    cmds += [mv([nm], axis=[1, 0, 0], origin=[P['foot_at'], y0, 0], angle="90 deg"),
             mv([nm], axis=[0, 0, 1], origin=[P['foot_at'], y0, 0], angle="90 deg"),
             mv([nm], translate=[xl - P['foot_at'], fy - y0, 0])]
black = members('FloorPattern') + members('Floor2Pattern') + members('WallPattern')
white = ['FloorBase', 'Floor2Base', 'WallBase', 'FootLeft', 'FootRight']
cmds += [{"command": "appearance.assign", "params": {"bodies": black, "color": "#1a1a1a"}},
         {"command": "appearance.assign", "params": {"bodies": white, "color": "#efefef"}}]
view = here / 'setup_view.json'
view.write_text(json.dumps({"commands": cmds}, separators=(',', ':')))
sc = str(venv / 'solidcraft')
subprocess.run([sc, 'snapshot', str(view), '--in', str(here.parent / 'cad' / 'photo-board.sc'), '--out', str(img_dir / 'setup.png'),
                '--no-axes', '--no-grid', '--camera', json.dumps({"target": [W0/2, 30, 20], "yaw": -0.45, "pitch": 0.75, "distance": 660}),
                '--width', '1400', '--height', '850'], check=True)
print('pictures written')
