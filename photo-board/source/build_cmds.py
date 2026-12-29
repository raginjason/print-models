"""SolidCraft commands for the photo board, from pattern.json (run gen_pattern.py first).
Bodies, each modelled the way it prints (z = 0 is the bed):
  FloorBase, FloorPattern   200 x 200 floor tile: white base, black pattern 0.6 mm deep in its face
  Floor2Base, Floor2Pattern a second floor tile, the same with its own marker ids
  WallBase, WallPattern     200 x 160 back wall, the same way, with its own marker ids
  FootLeft, FootRight       two feet that hold the wall upright, printed on their side
A board prints face down, so its pattern sits in the first layers and the face comes out flat.
Writes batch_full.json (the design), run_local.json (design plus checks) and export.json (print/ and cad/)."""
import json, math
from pathlib import Path
from shapely.geometry import Polygon

here = Path(__file__).parent
pat = json.loads((here / 'pattern.json').read_text())
P = {
    'T': 3.0,            # board thickness
    'pat_t': 0.6,        # pattern depth: three 0.2 mm layers of black
    'bed_ch': 0.6,       # 45 degree chamfer round each board's face (AGENTS.md rule 9)
    'wall_at': 270.0,    # where the wall sits in the design (y), clear of the floor board
    'floor2_at': -270.0, # where the second floor tile sits (y)
    'foot_at': 260.0,    # where the feet sit (x)
    'slot_clear': 0.2,   # per side, snug fit for the wall in the feet (rule 8)
    'foot_w': 16.0,      # foot width along the wall
    'foot_base': 5.0,    # foot base height
    'front_h': 14.0,     # front lip top; the wall's pattern starts 15 mm up, above it
    'back_h': 35.0,      # back post top
    'foot_d': 50.0,      # foot depth front to back
}
slot = P['T'] + 2 * P['slot_clear']

def r2(v): return round(v, 3)

def ring_cmds(rings):
    cmds = []; n = 0
    for r in rings:
        pts = []
        for x, y in r:
            q = [r2(x), r2(y)]
            if not pts or q != pts[-1]: pts.append(q)
        if pts[0] == pts[-1]: pts.pop()
        cmds.append({"command": "sketch.line", "params": {"points": pts, "closed": True}})
        n += len(pts)
    return cmds, n

def sketch(name, rings, z=0.0):
    c = [{"command": "sketch.create", "params": {"plane": "XY", "offset": f"{z} mm", "name": name}}]
    body, n = ring_cmds(rings)
    c += body
    c.append({"command": "sketch.constraint.fix", "params": {"entities": [f"l{i}" for i in range(1, n + 1)], "fixed": True}})
    c.append({"command": "sketch.finish", "params": {}})
    return c

def shift(pts, dx=0, dy=0): return [(x + dx, y + dy) for x, y in pts]

def inset(pts, d):
    return list(Polygon(pts).buffer(-d, join_style='mitre').exterior.coords)[:-1]

c_ = [{"command": "parameters.add", "params": {"name": "T", "expression": f"{P['T']} mm"}},
      {"command": "parameters.add", "params": {"name": "pat_t", "expression": f"{P['pat_t']} mm"}},
      {"command": "parameters.add", "params": {"name": "bed_ch", "expression": f"{P['bed_ch']} mm"}}]

def board(name, b, dy):
    out = []
    rings = []
    for g in b['rings']:
        rings.append(shift(g['outer'], 0, dy)); rings += [shift(h, 0, dy) for h in g['holes']]
    outline = shift(b['outline'], 0, dy)
    out += sketch(f"{name}PatternSketch", rings)
    out += sketch(f"{name}BedSketch", [inset(outline, P['bed_ch'])])
    out += sketch(f"{name}OutlineSketch", [outline], z=P['bed_ch'])
    out += [
        # the base: a 45 degree taper for the first bed_ch, then the full outline up to T
        {"command": "solid.extrude", "params": {"sketch": f"{name}BedSketch", "distance": "bed_ch", "taper": "45 deg",
                                                "operation": "new", "name": f"{name}BedChamfer", "body_name": f"{name}Base"}},
        {"command": "solid.extrude", "params": {"sketch": f"{name}OutlineSketch", "distance": "T - bed_ch",
                                                "operation": "join", "targets": [f"{name}Base"], "name": f"{name}Plate"}},
        # the pattern: cut its pockets in the base, then fill them with the black body
        {"command": "solid.extrude", "params": {"sketch": f"{name}PatternSketch", "distance": "pat_t",
                                                "operation": "cut", "targets": [f"{name}Base"], "name": f"{name}PatternPockets"}},
        {"command": "solid.extrude", "params": {"sketch": f"{name}PatternSketch", "distance": "pat_t",
                                                "operation": "new", "name": f"{name}PatternFill", "body_name": f"{name}Pattern"}},
    ]
    return out

c_ += board("Floor", pat['boards']['floor'], 0.0)
c_ += board("Floor2", pat['boards']['floor2'], P['floor2_at'])
c_ += board("Wall", pat['boards']['wall'], P['wall_at'])

# feet: the side profile (x = front to back, y = up, the wall stands in the slot), extruded foot_w;
# each prints lying on this profile, so the slot's walls bend along the layers, not across them
fb, fh, bh, D = P['foot_base'], P['front_h'], P['back_h'], P['foot_d']
s0 = 14.0; s1 = s0 + slot; b1 = s1 + 7.6
prof = [(1, 0), (D - 1, 0), (D, 1), (D, fb - 1), (D - 1, fb), (b1, fb), (b1, bh - 1), (b1 - 1, bh),
        (s1 + 1, bh), (s1, bh - 1), (s1, fb), (s0, fb), (s0, fh - 1), (s0 - 1, fh), (9, fh), (8, fh - 1),
        (8, fb), (1, fb), (0, fb - 1), (0, 1)]
# round the inside corners (rule 9): close by 0.5 mm, which leaves the convex chamfers as they are
prof = list(Polygon(prof).buffer(0.5, join_style='round', quad_segs=4).buffer(-0.5, join_style='mitre').exterior.coords)[:-1]
feet = {}
for nm, y0 in (("FootLeft", 0.0), ("FootRight", 60.0)):
    pts = shift(prof, P['foot_at'], y0)
    c_ += sketch(f"{nm}BedSketch", [inset(pts, P['bed_ch'])])
    c_ += sketch(f"{nm}Sketch", [pts], z=P['bed_ch'])
    c_ += [{"command": "solid.extrude", "params": {"sketch": f"{nm}BedSketch", "distance": "bed_ch", "taper": "45 deg",
                                                   "operation": "new", "name": f"{nm}BedChamfer", "body_name": nm}},
           {"command": "solid.extrude", "params": {"sketch": f"{nm}Sketch", "distance": f"{P['foot_w']} mm - bed_ch",
                                                   "operation": "join", "targets": [nm], "name": f"{nm}Block"}}]
    feet[nm] = y0

(here / 'batch_full.json').write_text(json.dumps({"commands": c_}, separators=(',', ':')))
checks = [{"command": "inspect.measure", "params": {}},
          {"command": "inspect.interference", "params": {}}]
(here / 'run_local.json').write_text(json.dumps({"commands": c_ + checks}, separators=(',', ':')))
BODIES = {"FloorBase": "floor-base", "FloorPattern": "floor-pattern", "Floor2Base": "floor2-base",
          "Floor2Pattern": "floor2-pattern", "WallBase": "wall-base",
          "WallPattern": "wall-pattern", "FootLeft": "foot-left", "FootRight": "foot-right"}
# an extrude of many separate regions makes one body per region: FloorPattern, FloorPattern (2), ...
n_regions = {"FloorPattern": len(pat['boards']['floor']['rings']),
             "Floor2Pattern": len(pat['boards']['floor2']['rings']), "WallPattern": len(pat['boards']['wall']['rings'])}
def members(b):
    return [b] + [f"{b} ({i})" for i in range(2, n_regions[b] + 1)] if b in n_regions else [b]
exp = [{"command": "file.export_stl", "params": {"path": f"../print/{f}.stl", "bodies": members(b)}} for b, f in BODIES.items()]
exp += [{"command": "file.export", "params": {"path": "../cad/photo-board.step"}}]
(here / 'export.json').write_text(json.dumps({"commands": exp}, indent=1))
meta = {'P': P, 'slot': slot, 'profile': prof, 'bodies': BODIES}
(here / 'build_meta.json').write_text(json.dumps(meta, indent=1))
print('commands', len(c_), 'bytes', len(json.dumps(c_)))
