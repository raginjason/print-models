"""Lay the photo board's parts out on the Bambu P3C plate (256 x 256) and write two 3MF files:
  photo-board-floor.3mf  the floor tile, one object with a white base part and a black pattern part
  photo-board-floor2.3mf the second floor tile (its own marker ids), the same way
  photo-board-wall.3mf   the back wall (same two parts) and the two feet
The parts already lie on their print faces at Z=0, pattern side down. Each two-part object loads in
Bambu Studio / OrcaSlicer as one object with two parts; give the parts the filaments named in the file.
Usage: python3 make_plate.py PRINT_DIR IMAGES_DIR
Fixed timestamps, so a rebuild gives the same bytes."""
import sys, numpy as np
import meshio
BED = 256.0
COLORS = [('White PLA', '#F2F2F2FF'), ('Black PLA', '#1A1A1AFF')]
WHITE, BLACK = 0, 1
pd, imd = sys.argv[1], sys.argv[2]
rd = lambda n: meshio.read_stl(f'{pd}/{n}.stl')

def bounds(ts):
    v = np.concatenate([t.reshape(-1, 3) for t in ts]); return v.min(0), v.max(0)

def move(ts, at):
    """Move a group of meshes together so the group's min corner sits at `at` (XY), Z unchanged."""
    mn, _ = bounds(ts); d = np.array([at[0] - mn[0], at[1] - mn[1], 0.0]); return [t + d for t in ts]

def centre(groups):
    mn, mx = bounds([t for g in groups for t in g])
    d = np.array([(BED - (mx[0] - mn[0]))/2 - mn[0], (BED - (mx[1] - mn[1]))/2 - mn[1], 0.0])
    return [[t + d for t in g] for g in groups]

def check(name, groups):
    mn, mx = bounds([t for g in groups for t in g])
    print(name, 'plate bounds', mn.round(2), mx.round(2))
    assert mn[0] >= 0 and mn[1] >= 0 and mx[0] <= BED and mx[1] <= BED, f'{name} does not fit the plate'
    bb = [bounds(g) for g in groups]
    for i in range(len(bb)):
        for j in range(i + 1, len(bb)):
            a, b = bb[i], bb[j]
            assert not ((a[0][:2] < b[1][:2]).all() and (b[0][:2] < a[1][:2]).all()), f'{name}: parts {i} and {j} overlap'

# floor tiles: base and pattern move together
floors = {}
for f in ('floor', 'floor2'):
    floors[f] = centre([[rd(f'{f}-base'), rd(f'{f}-pattern')]])
    check(f, floors[f])
# wall: wall board along the bottom, the two feet side by side above it
wall = move([rd('wall-base'), rd('wall-pattern')], (0, 0))
fl = move([rd('foot-left')], (40, bounds(wall)[1][1] + 12))
fr = move([rd('foot-right')], (bounds(fl)[1][0] + 40, bounds(wall)[1][1] + 12))
wallplate = centre([wall, fl, fr])
check('wall', wallplate)

for f, label in (('floor', 'Floor tile'), ('floor2', 'Floor tile 2')):
    g = floors[f][0]
    meshio.write_3mf(f'{pd}/photo-board-{f}.3mf',
                     [(label, [(f'{label} base (white)', g[0], WHITE), (f'{label} pattern (black)', g[1], BLACK)])], COLORS)
meshio.write_3mf(f'{pd}/photo-board-wall.3mf',
                 [('Wall board', [('Wall base (white)', wallplate[0][0], WHITE), ('Wall pattern (black)', wallplate[0][1], BLACK)]),
                  ('Left foot', [('Left foot', wallplate[1][0], WHITE)]),
                  ('Right foot', [('Right foot', wallplate[2][0], WHITE)])], COLORS)

# plate pictures: seen from below, through the plate, so the pattern reads the right way round
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
def picture(groups, title, out):
    fig, ax = plt.subplots(figsize=(6.5, 6.5))
    ax.add_patch(plt.Rectangle((0, 0), BED, BED, fill=False, lw=1.5, color='k'))
    for g in groups:
        for k, t in enumerate(g):
            low = t[(meshio.normals(t)[:, 2] < -0.5) & (np.abs(t[..., 2]).max(1) < 1e-6)]   # faces on the plate
            face = '#1a1a1a' if (len(g) == 2 and k == 1) else '#e8e8e8'
            pts = low[..., :2].copy(); pts[..., 0] = BED - pts[..., 0]                     # mirror: view from below
            ax.add_collection(PolyCollection(pts, facecolor=face, edgecolor=face, linewidth=0.3))
    ax.set_xlim(-5, BED + 5); ax.set_ylim(-5, BED + 5); ax.set_aspect('equal'); ax.set_facecolor('#9fb6cf')
    ax.set_title(title, fontsize=10); ax.set_xticks([]); ax.set_yticks([])
    plt.savefig(out, dpi=110, bbox_inches='tight'); plt.close(fig)
picture(floors['floor'], 'Floor tile on the 256 x 256 P3C plate, seen from under the plate', f'{imd}/plate-floor.png')
picture(wallplate, 'Wall board and feet on the 256 x 256 P3C plate, seen from under the plate', f'{imd}/plate-wall.png')
print('written')
