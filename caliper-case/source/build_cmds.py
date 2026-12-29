"""SolidCraft commands for the caliper case (issues #24 and #29). Edit P, then run build.sh.

World axes: x along the case (jaws at the left), y from the front (latches, y=0) to the back
(hinge), z up. Bodies: Base, Lid, LidText (one per letter), Plaque, PlaqueText, PlaqueSeal,
Insert, LatchL, LatchR. Hinge and latches turn on pieces of
1.75 mm filament.

Writes design.json (the design), check.json (sizes and interference), export.json (print faces, STLs, STEP) and
contents.json (stand-in caliper, rod and papers, for the fit check and the pictures)."""
import json, math
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
from lettering import glyphs, on_arc, pieces, printable_each, respace, too_narrow

P = dict(
    # --- what goes in (issue #24) ---
    cal_t=17.5,       # caliper at its thickest: 11/16 in
    rod_grip_d=12.2,  # calibration rod, black grip
    rod_end_d=8.0,    # calibration rod, steel ends
    rod_len=100.0,
    paper_h=5.5,      # space under the insert: 5 mm for the papers, plus 0.5
    # --- caliper outline, scaled from the issue photos (mm, x from the jaw end, y from the beam's lower edge) ---
    cal_len=233.0, beam_w=16.5, jaw_low=41.0, jaw_up=35.5,
    cal_clear=1.5,    # around the outline
    tail_clear=3.0,   # past the end of the beam
    beam_rest=2.0,    # pad under the beam's far end; the body hangs lower than the beam
    # --- case ---
    wall=2.4, floor_t=2.0, lid_t=2.0, corner_r=6.0, bed_ch=0.6,
    lid_gap=1.0,      # air between the caliper and the closed lid
    lid_h=8.6,        # lid height; the base gets the rest
    lip_t=1.6, lip_h=2.0, lip_clear=0.4,
    pad_l=20.0, pad_w=4.0,   # pads that hold the insert up over the papers
    # --- names on the lid: flat inlaid text in a second colour (company and model name, not the logo), and a line on an arc above and below them ---
    name_text='Mitutoyo', model_text='CD-6"ASX',   # the model as printed on the inspection certificate in issue #24
    font='fonts/Sancreek-Regular.ttf',             # Sancreek, SIL Open Font License (fonts/Sancreek-OFL.txt)
    model_font='DejaVu Sans', model_weight='bold', # plain, so the model is easy to read; ships with matplotlib
    name_size=15.0, model_size=11.8,               # font size in mm; capitals are 0.76 of it in Sancreek, 0.73 in DejaVu
    line_gap=4.0,                                  # top of the model name's capitals to the company name's baseline
    text_w=75.6,                                   # widest the names may be: the panel on the original case is 75.56 mm
    text_dx=-12.0, name_y=44.0,                    # middle of the English text from the lid's centre; middle of the names from the front edge
    arch_text='GLORIOUS NIPPON MEASURING STEEL', bowl_text='SUPERIOR QUALITY',   # above and below the names
    arc_size=10.0, arc_r=164.0,                    # font size, and radius of both baselines
    arc_edge=6.5,                                  # from the arch's letter tops to the back edge, and the bowl's letter bottoms to the front edge
    text_edge=4.0, text_clear=12.0,                # least room to the lid's edge, and between the arcs, the names and the columns
    inlay_d=1.0,                                   # how deep the second colour goes into the 2 mm lid
    # vertical columns, read from the top down and right to left, in brush letters
    brush_font='fonts/YujiSyuku-Regular.ttf',      # Yuji Syuku, SIL Open Font License (fonts/YujiSyuku-OFL.txt)
    lid_cols=('武州川崎住三豊作', '附検査書'), lid_col_size=10.0,   # font size; the characters are about 0.87 of it
    lid_col_pitch=9.7, lid_col_gap=12.5,           # from one character to the next, and from one column to the next
    lid_col_drop=9.7,                              # how much lower the left column starts
    lid_col_edge=8.0,                              # from the text to the right end of the lid
    stroke_min=.47, space_min=.47,                 # strokes and gaps are opened up to this, a little over one 0.42 mm line
    # --- plaque glued inside the lid, at the jaw end. It sits in a recess, because the caliper is only lid_gap below ---
    plq_cols=('公差千分之一吋', '令和八年師走'), plq_col_size=7.5, plq_col_pitch=6.75, plq_col_gap=10.0,
    plq_extra=(0, 0, 0, .6),                   # more room after a character of the left column: under 年, which hangs low
    plq_top=2.0,                                   # from the plaque's top edge to the text
    plq_w=24.5, plq_h=72.0, plq_r=2.0, plq_ch=0.4,  # size, corner radius, chamfer on its face
    # red name seal under the left column, after the date, where a maker signs: a tall block with the characters left black in it, one above the other
    seal_text='慈英尊', seal_font='fonts/MPLUSRounded1c-ExtraBold.ttf',   # M PLUS Rounded 1c, SIL Open Font License
    seal_w=10.0, seal_h=25.6, seal_drop=1.8,       # the block, and the room between it and the text above
    seal_rim=1.1, seal_gap=0.8,                    # red around the characters, and between them
    seal_open=.45, seal_min=.43,                   # red gaps inside the characters are opened up to seal_open where there is
                                                   # room; one that stays under seal_min, about one printed line, is left black
    plq_t=1.2, plq_inlay=0.6,                      # thickness, and depth of its white text and red seal
    plq_x=8.0,                                     # its left edge, from the end of the case
    plq_recess=1.0, plq_clear=0.2,                 # how far it sinks into the 2 mm lid, and the room around it
    # --- insert ---
    ins_t=1.6, ins_wall=1.6, ins_h=11.0, ins_clear=0.5,
    # finger scoops, one on each side of the beam behind the head, near the caliper's balance point. The floor is
    # open there too, so a fingertip hooks under the beam
    scoop_x=104.0, scoop_l=38.0,          # middle (from the jaw end) and length along the beam
    scoop_reach=18.0,                     # room beside the beam, each side
    scoop_under=5.0,                      # how far the floor opening goes in under the beam, each side
    scoop_r=14.0, scoop_rim=2.0,          # corner radius; floor left along the scoop's wall
    rod_x=129.0, rod_y=-26.0,             # rod's left end and axis, in caliper coordinates
    rod_lift=6.0, cup_l=12.0, cup_wall=2.0, cup_arm=7.0, rod_clear=0.3,
    # --- hinge and latch lugs ---
    fil=1.75, pin_tight=0.2, pin_loose=0.55,   # added to the filament's diameter
    lug_r=3.0, lug_a=3.5,                 # barrel radius; pin axis out from the wall
    hinge_in=52.0, h_base_w=12.0, h_lid_w=24.0, h_gap=0.4, pin_stop=1.2,
    latch_in=52.0, latch_slot=9.9, latch_side=0.25, lug_w=7.0,
    latch_t=1.8, nose_u=6.3, roof_z=-8.0, catch_t=3.0, nose_ch=0.35, cheek=4.0,
    hook_gap=0.05,    # play between the closed hook and the catch
)
g = globals(); g.update(P)

# ---- outlines -------------------------------------------------------------------------------
def rrect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=8)
def grow(s, d): return s.buffer(d, quad_segs=8)

cal = Polygon([(0, jaw_up - 16), (2, jaw_up), (13, jaw_up), (15, 27.5), (72, 27.5), (72, beam_w), (cal_len, beam_w),
               (cal_len, 0), (84, 0), (84, -11), (70, -15), (49, -15), (46, -10), (26, -10), (17.5, -jaw_low), (8, -jaw_low), (0, -8)])
pocket = unary_union([grow(cal, cal_clear), box(cal_len, -cal_clear, cal_len + tail_clear, beam_w + cal_clear)])
beam_mid = beam_w / 2
scoop = rrect(scoop_x - scoop_l / 2, -scoop_reach, scoop_x + scoop_l / 2, beam_w + scoop_reach, scoop_r)
pocket = unary_union([pocket, scoop])
pocket = pocket.buffer(-1).buffer(2, quad_segs=8).buffer(-1, quad_segs=8)       # ease the corners
off = wall + ins_clear + ins_wall
bx0, by0, bx1, by1 = pocket.bounds
ox, oy = off - bx0, off - by0
at = lambda s: affinity.translate(s, ox, oy)
pocket = at(pocket)
LO, WO = pocket.bounds[2] + off, pocket.bounds[3] + off                          # outside of the case
outer = rrect(0, 0, LO, WO, corner_r)
cavity = grow(outer, -wall)
ins = grow(cavity, -ins_clear)
ins_in = grow(ins, -ins_wall)
walls = unary_union([ins.difference(ins_in), grow(pocket, ins_wall).difference(pocket)]).intersection(ins)
walls = walls.buffer(1, quad_segs=6).buffer(-1, quad_segs=6)                      # close slits too thin to print
walls = walls.difference(pocket.buffer(-0.01)).intersection(ins)
if walls.geom_type != 'Polygon': walls = max(walls.geoms, key=lambda q: q.area)
walls = Polygon(walls.exterior, [h for h in walls.interiors if Polygon(h).area > 4])
rx, ry = rod_x + ox, rod_y + oy
under = grow(scoop, -scoop_rim).difference(box(0, scoop_under, cal_len, beam_w - scoop_under))      # a strip of floor stays under the beam
under = at(under.buffer(-1.5).buffer(1.5, quad_segs=6))
lift = [Point(55 + ox, -31 + oy).buffer(8.5, quad_segs=12),
        LineString([(185 + ox, 27.2 + oy), (203 + ox, 27.2 + oy)]).buffer(6, quad_segs=12)]   # finger holes to lift the insert
lip_o = grow(outer, -(wall + lip_clear)); lip_i = grow(lip_o, -lip_t)
P_top = floor_t + paper_h + ins_t + cal_t + lid_gap + lid_t                      # case height
RIM = P_top - lid_h

# text on the lid, seen from above with the latches towards you. The lid prints on this face, so both colours
# start on the bed and come out in one flat plane.
def text(t, size, plain=False):
    from matplotlib.font_manager import FontProperties
    out = glyphs(t, size, FontProperties(family=model_font, weight=model_weight) if plain else FontProperties(fname=font))
    x0, _, x1, _ = out.bounds
    return affinity.translate(out, -(x0 + x1) / 2, 0)
# characters whose strokes sit too close together for the nozzle get them moved apart (heights as shares of the font size)
RESPACE = {
    '豊': [(-.3, -.33), (-.07, -.09), (.22, .165), (.42, .455), (.8, .825), (1, 1.025)],
    '書': [(-.3, -.33), (-.06, -.09), (.2, .135), (.28, .248), (.52, .555), (.84, .855), (1, 1.015)],
    '師': [(-.3, -.32), (-.09, -.11), (.28, .26), (.42, .445), (.8, .815), (1, 1.015)],
    '差': [(-.3, -.31), (-.07, -.08), (.17, .15), (.58, .60), (.75, .765), (1, 1.015)]}
def column(t, size, pitch, extra=()):
    """A vertical column of brush letters, middle at x=0, top at y=0, with `extra` room after some characters."""
    from matplotlib.font_manager import FontProperties
    out = []
    for c in t:
        q = glyphs(c, size, FontProperties(fname=brush_font))
        if c in RESPACE: q = respace(q, size, RESPACE[c])
        out.append(q)
    out = unary_union([affinity.translate(q, -size / 2, -i * pitch - sum(extra[:i]))               # every character is one size wide
                       for i, q in enumerate(printable_each(out, stroke_min, space_min))])
    return affinity.translate(out, 0, -out.bounds[3])
def columns(cols, size, pitch, gap, drop=0):
    """Two columns, the first on the right, the second `drop` lower."""
    a, b = (column(c, size, pitch) for c in cols)
    return unary_union([a, affinity.translate(b, -gap, -drop)])
def centred(s, x, y):
    x0, y0, x1, y1 = s.bounds
    return affinity.translate(s, x - (x0 + x1) / 2, y - (y0 + y1) / 2)
def arc(t, up):
    """A line on the arc radius, made printable letter by letter, and the angle it spans."""
    from matplotlib.font_manager import FontProperties
    words, angle = on_arc(t, arc_size, FontProperties(fname=font), arc_r, space_min, up)
    return unary_union(printable_each([q for w in words for q in pieces(w)], stroke_min, space_min, .05)), angle
cap = text('H', model_size, True).bounds[3]
mid_x = LO / 2 + text_dx
names = unary_union([text(model_text, model_size, True), affinity.translate(text(name_text, name_size), 0, cap + line_gap)])
names = unary_union(printable_each(pieces(names), stroke_min, space_min, .05))
assert names.bounds[2] - names.bounds[0] <= text_w, 'the names are wider than text_w'
names = centred(names, mid_x, name_y)
_, o_low, _, o_top = text('O', arc_size).bounds                                  # round letters reach a little past the flat ones
arch, arch_deg = arc(arch_text, True); bowl, bowl_deg = arc(bowl_text, False)
arch = affinity.translate(arch, mid_x, WO - arc_edge - o_top)
bowl = affinity.translate(bowl, mid_x, arc_edge - o_low)                         # the Q's tail hangs lower
cols = columns(lid_cols, lid_col_size, lid_col_pitch, lid_col_gap, lid_col_drop)
cols = affinity.translate(centred(cols, 0, WO / 2), LO - lid_col_edge - (cols.bounds[2] - cols.bounds[0]) / 2, 0)
letters = unary_union([arch, names, bowl, cols])
room = {'arch to names': arch.distance(names), 'bowl to names': bowl.distance(names), 'arch to columns': arch.distance(cols),
        'names to columns': names.distance(cols), 'bowl to columns': bowl.distance(cols), 'arch to bowl': arch.distance(bowl)}
edge = min(q.distance(outer.exterior) for q in (arch, names, bowl, cols))
print("lid text clearances:", {k: round(float(v), 1) for k, v in room.items()}, f"edge {edge:.1f}")
assert min(room.values()) >= text_clear and letters.within(grow(outer, -text_edge)), 'the lid text is crowded or too near the edge'
def named(n, s): return [n] + [f"{n} ({i})" for i in range(2, len(pieces(s)) + 1)]          # SolidCraft makes one body per letter
TEXT = named("LidText", letters)
# the plaque, seen from inside the lid with the hinge at the bottom: x runs the same way as the case, y the other way
plq = rrect(plq_x, WO / 2 - plq_h / 2, plq_x + plq_w, WO / 2 + plq_h / 2, plq_r)
plq_hole = grow(plq, plq_clear)
assert plq_hole.within(lip_i), 'the plaque does not fit inside the lid'
# drawn as you read it, from the middle of the plaque's top edge
right, left = column(plq_cols[0], plq_col_size, plq_col_pitch), column(plq_cols[1], plq_col_size, plq_col_pitch, plq_extra)
plq_letters = affinity.translate(unary_union([affinity.translate(right, plq_col_gap / 2, 0), affinity.translate(left, -plq_col_gap / 2, 0)]), 0, -plq_top)
def seal(x, y):
    """The red block with its top edge's middle at x, y: the characters are stretched to their boxes and left open."""
    from matplotlib.font_manager import FontProperties
    w = seal_w - 2 * seal_rim; h = (seal_h - 2 * seal_rim - seal_gap * (len(seal_text) - 1)) / len(seal_text)
    block = box(-seal_w / 2, -seal_h, seal_w / 2, 0); chars = []
    for i, c in enumerate(seal_text):
        q = glyphs(c, 10, FontProperties(fname=seal_font)); x0, y0, x1, y1 = q.bounds
        q = affinity.scale(q, w / (x1 - x0), h / (y1 - y0), origin=(0, 0))
        chars.append(centred(q, 0, -seal_rim - h / 2 - i * (h + seal_gap)))
    red = block.difference(unary_union(printable_each(chars, stroke_min, seal_open)))
    rim = block.difference(box(-w / 2, seal_rim - seal_h, w / 2, -seal_rim))            # keeps its square corners
    red = unary_union([rim, red.buffer(-seal_min / 2, quad_segs=8).buffer(seal_min / 2, quad_segs=8)])
    return affinity.translate(unary_union([q for q in pieces(red) if q.area > .1]).simplify(.01), x, y)
date_end = affinity.translate(left, 0, -plq_top).bounds[1]
plq_seal = seal(-plq_col_gap / 2, date_end - seal_drop)
print(f"seal: top {seal_drop - date_end:.2f} mm down, {plq_h + plq_seal.bounds[1]:.2f} mm from the plaque's end, {plq_seal.distance(plq_letters):.2f} mm from the text, "
      f"{len(pieces(plq_seal))} pieces, mm2 of red and of black narrower than 0.4 mm: {[round(a, 2) for a in too_narrow(plq_seal, .4, .02)]}")
assert max(too_narrow(plq_seal, .4, .02)) < .1, 'the seal has strokes or gaps too narrow for a 0.4 mm nozzle'
plq_letters, plq_seal = (affinity.translate(affinity.scale(q, 1, -1, origin=(0, 0)), plq_x + plq_w / 2, WO / 2 - plq_h / 2) for q in (plq_letters, plq_seal))
assert unary_union([plq_letters, plq_seal]).within(grow(plq, -plq_ch - .75)), 'the plaque text runs into its edge'
SEAL = named("PlaqueSeal", plq_seal)
PLQ_TEXT = named("PlaqueText", plq_letters)
def dims(s): return f"{s.bounds[2] - s.bounds[0]:.1f} x {s.bounds[3] - s.bounds[1]:.1f} mm"
print(f"lid text: names {dims(names)}, capitals {text('H', name_size).bounds[3]:.1f} and {cap:.1f} mm; "
      f"arch {dims(arch)}, {arch_deg:.1f} deg, bowl {dims(bowl)}, {bowl_deg:.1f} deg, capitals {text('H', arc_size).bounds[3]:.1f} mm; "
      f"columns {dims(cols)}; {len(TEXT)} pieces, area {letters.area:.0f} mm2")
print(f"plaque {plq_w} x {plq_h} x {plq_t} mm, text {dims(plq_letters)}, {len(PLQ_TEXT)} pieces, area {plq_letters.area:.0f} mm2; "
      f"stands {plq_t - plq_recess:.1f} mm out of the lid, {lid_gap - plq_t + plq_recess:.1f} mm above the caliper")
for n, q, corner in (('names', names, .002), ('arch', arch, .002), ('bowl', bowl, .002), ('columns', cols, .002), ('plaque', plq_letters, .002)):
    thin = {w: [round(a, 2) for a in too_narrow(q, w, corner)] for w in (.4, .45)}
    print(f"  {n}: mm2 of strokes and gaps narrower than", thin)
    assert max(thin[.4]) < .1, 'a stroke or gap is too narrow for a 0.4 mm nozzle'

# side profiles in (u, z): u out from the wall, z from the parting line, for the part under the line
def lug(r=lug_r, a=lug_a):
    s = math.sqrt(.5) * r
    return unary_union([Point(a, 0).buffer(r, quad_segs=10),
                        Polygon([(-1, 0), (a, 0), (a + s, -s), (0, -(a + r * math.sqrt(2))), (-1, -(a + r * math.sqrt(2)))])])
def drop(d, a=lug_a):       # pin hole with a 45 degree roof towards +z
    r = d / 2; s = math.sqrt(.5) * r
    return unary_union([Point(a, 0).buffer(r, quad_segs=8), Polygon([(a - s, s), (a + s, s), (a, 2 * s)])])
flip = lambda s: affinity.scale(s, 1, -1, origin=(0, 0))
top = roof_z + catch_t
nose = [(-1, top), (nose_u - .6, top), (nose_u, top - .6), (nose_u, roof_z + nose_ch), (nose_u - nose_ch, roof_z)]
catch_mid = Polygon(nose + [(-1, roof_z)])
catch_side = Polygon(nose[:3] + [(nose_u, roof_z), (0, roof_z - nose_u), (-1, roof_z - nose_u)])
# latch: barrel on the pin, arm down past the catch, hook under it, finger tab
t = latch_t; ua = nose_u + .5 + t / 2; hz = roof_z - hook_gap - 1.0
def stroke(pts): return LineString(pts).buffer(t / 2, quad_segs=8, join_style=1)
latch = unary_union([Point(lug_a, 0).buffer(lug_r, quad_segs=10), stroke([(lug_a, 0), (ua, -3.2), (ua, hz - .85), (2.8, hz - .85)]),
                     Point(lug_a + .1, hz).buffer(1, quad_segs=8), stroke([(ua, hz - .85), (ua + 1.2, hz - 3), (ua + 4, hz - 5)])])
latch = latch.buffer(.8, quad_segs=5).buffer(-.8, quad_segs=5).simplify(.015)     # round inside corners
latch = Polygon(latch.exterior).difference(Point(lug_a, 0).buffer((fil + pin_loose) / 2, quad_segs=10))
corner = math.dist((lug_a, 0), (nose_u - nose_ch, roof_z))
SNAP = corner - math.dist((lug_a, 0), (lug_a + .1, hz)) + 1.0                     # how far the hook must spring to pass the nose

# ---- commands -------------------------------------------------------------------------------
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def rings(s):
    out = []
    for q in getattr(s, 'geoms', [s]): out += [q.exterior.coords] + [i.coords for i in q.interiors]
    return out
def sketch(name, shape, plane="XY", offset=None):
    p = dict(plane=plane, name=name)
    if offset is not None: p['offset'] = offset
    cmd("sketch.create", **p); n = 0
    for r in rings(shape):
        pts = []
        for a, b in r:
            q = [round(a, 3), round(b, 3)]
            if not pts or math.dist(q, pts[-1]) > .02: pts.append(q)
        if math.dist(pts[0], pts[-1]) <= .02: pts.pop()
        cmd("sketch.line", points=pts, closed=True); n += len(pts)
    cmd("sketch.constraint.fix", entities=[f"l{i}" for i in range(1, n + 1)], fixed=True)
    cmd("sketch.finish")
def ext(sk, name, start, dist, op, body, **k):
    p = dict(sketch=sk, name=name, start_offset=start, distance=dist, operation=op, **k)
    p['body_name' if op == 'new' else 'targets'] = body if op == 'new' else [body]
    cmd("solid.extrude", **p)
for n in "cal_t paper_h floor_t lid_t lid_gap lid_h lip_h inlay_d plq_t plq_inlay plq_recess plq_ch bed_ch ins_t ins_h beam_rest rod_lift cup_arm".split():
    cmd("parameters.add", name=n, expression=f"{P[n]} mm")
cmd("parameters.add", name="ins_z", expression="floor_t + paper_h")
cmd("parameters.add", name="case_h", expression="ins_z + ins_t + cal_t + lid_gap + lid_t")
cmd("parameters.add", name="rim", expression="case_h - lid_h")
# base
sketch("OuterIn", grow(outer, -bed_ch)); sketch("Outer", outer); sketch("Cavity", cavity)
ext("OuterIn", "BaseBed", "0", "bed_ch", "new", "Base", taper="45 deg")
ext("Outer", "BaseBlock", "bed_ch", "rim - bed_ch", "join", "Base")
ext("Cavity", "BaseCavity", "floor_t", "rim", "cut", "Base")
pads = [box(x - pad_l / 2, y0, x + pad_l / 2, y1) for x in (30, LO / 2, LO - 30)
        for y0, y1 in ((wall - .5, wall + pad_w), (WO - wall - pad_w, WO - wall + .5))]
sketch("Pads", unary_union(pads)); ext("Pads", "InsertPads", "floor_t - 0.2", "paper_h + 0.2", "join", "Base")
# lid
ext("Outer", "LidBlock", "rim", "lid_h - bed_ch", "new", "Lid")
ext("Outer", "LidBed", "case_h - bed_ch", "bed_ch", "join", "Lid", taper="-45 deg")
sketch("LipOut", lip_o); sketch("LipIn", lip_i)
ext("LipOut", "LidLip", "rim - lip_h", "lip_h + 0.5", "join", "Lid")
ext("LipIn", "LidCavity", "rim - lip_h - 1", "lid_h - lid_t + lip_h + 1", "cut", "Lid")
# lugs: profiles on planes that ride on the rim, so a height change moves them
FRONT = {"origin": ["0", "0", "rim"], "x_dir": [0, -1, 0], "y_dir": [0, 0, 1]}            # normal -x
BACK = {"origin": ["0", f"{WO:.3f} mm", "rim"], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}   # normal +x
def span(name, sk, plane, x0, x1, op, body):
    if plane is FRONT: x0, x1 = -x1, -x0
    ext(sk, name, round(x0, 3), round(x1 - x0, 3), op, body)
tight, loose = fil + pin_tight, fil + pin_loose
sketch("LugUp", lug(), BACK); sketch("LugDown", flip(lug()), BACK)
sketch("PinTight", drop(tight), BACK); sketch("PinLoose", flip(drop(loose)), BACK)
hx = [hinge_in, LO - hinge_in]
hlen = h_lid_w / 2 + h_gap + h_base_w
for i, c in enumerate(hx):
    s = 'LR'[i]; d = -1 if i == 0 else 1            # pins go in from the outer side
    for k in (-1, 1):
        a, b = sorted((c + k * (h_lid_w / 2 + h_gap), c + k * hlen))
        span(f"HingeBase{s}{'ab'[k > 0]}", "LugUp", BACK, a, b, "join", "Base")
    span(f"HingeLid{s}", "LugDown", BACK, c - h_lid_w / 2, c + h_lid_w / 2, "join", "Lid")
    a, b = sorted((c + d * (hlen + 1), c - d * (hlen - pin_stop)))
    span(f"HingePinBase{s}", "PinTight", BACK, a, b, "cut", "Base")
    span(f"HingePinLid{s}", "PinLoose", BACK, c - h_lid_w / 2 - 1, c + h_lid_w / 2 + 1, "cut", "Lid")
sketch("LatchLug", flip(lug()), FRONT); sketch("LatchPin", flip(drop(tight)), FRONT)
sketch("CatchMid", catch_mid, FRONT); sketch("CatchSide", catch_side, FRONT)
lx = [latch_in, LO - latch_in]; hs = latch_slot / 2
bodies = ["LatchL", "LatchR"]
lb = .4                                            # bed chamfer on the latch
sketch("LatchFull", latch, FRONT)
lr = [(round(u, 3), round(z, 3)) for u, z in latch.exterior.coords]
latch_mid = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(lr, lr[1:]) if math.dist(p, q) > .02]
lw = latch_slot - 2 * latch_side
for i, c in enumerate(lx):
    s = 'LR'[i]; d = -1 if i == 0 else 1
    for k in (-1, 1):
        a, b = sorted((c + k * hs, c + k * (hs + lug_w)))
        span(f"LatchLug{s}{'ab'[k > 0]}", "LatchLug", FRONT, a, b, "join", "Lid")
        a, b = sorted((c + k * hs, c + k * (hs + cheek)))
        span(f"CatchCheek{s}{'ab'[k > 0]}", "CatchSide", FRONT, a, b, "join", "Base")
    span(f"CatchBar{s}", "CatchMid", FRONT, c - hs - .5, c + hs + .5, "join", "Base")
    a, b = sorted((c + d * (hs + lug_w + 1), c - d * (hs + lug_w - pin_stop)))
    span(f"LatchPin{s}", "LatchPin", FRONT, a, b, "cut", "Lid")
    # the latch prints on the side facing +x (sketch normal is -x)
    ext("LatchFull", f"LatchArm{s}", round(-(c + lw / 2), 3), round(lw, 3), "new", bodies[i])
    cmd("solid.chamfer", body=bodies[i], distance=lb, name=f"LatchBed{s}", edges=[[round(c + lw / 2, 3), -u, round(RIM + z, 3)] for u, z in latch_mid])
# insert
sketch("InsIn", grow(ins, -bed_ch)); sketch("Ins", ins); sketch("InsWalls", walls)
ext("InsIn", "InsertBed", "ins_z", "bed_ch", "new", "Insert", taper="45 deg")
ext("Ins", "InsertFloor", "ins_z + bed_ch", "ins_t - bed_ch", "join", "Insert")
ext("InsWalls", "InsertWalls", "ins_z + ins_t - 0.2", "ins_h - ins_t + 0.2", "join", "Insert")
sketch("LiftHoles", unary_union(lift + [under])); ext("LiftHoles", "LiftHoles", "ins_z - 1", "ins_t + 2", "cut", "Insert")
bz = at(box(214, -cal_clear - .3, 226, beam_w + cal_clear + .3))
sketch("BeamRest", bz); ext("BeamRest", "BeamRest", "ins_z + ins_t - 0.2", "beam_rest + 0.2", "join", "Insert")
er = rod_end_d / 2 + rod_clear; e = .5                                            # rod cups, closed at the outer ends
cups = [box(rx - e - cup_wall, ry - er - cup_wall, rx + cup_l, ry + er + cup_wall),
        box(rx + rod_len - cup_l, ry - er - cup_wall, rx + rod_len + e + cup_wall, ry + er + cup_wall)]
sketch("RodCups", unary_union(cups)); ext("RodCups", "RodCups", "ins_z + ins_t - 0.2", "rod_lift + cup_arm + 0.2", "join", "Insert")
sketch("RodSlot", box(rx - e, ry - er, rx + rod_len + e, ry + er))
ext("RodSlot", "RodSlot", "ins_z + ins_t + rod_lift", "cup_arm + 1", "cut", "Insert")
# the plaque, then all lettering last: a feature after it would have to rework hundreds of letter faces, and export.json
# rolls the design back to PlaqueBlock for the parts without lettering
# plaque: its face is its lowest side here, and lies on the bed when it prints
cmd("parameters.add", name="plq_top", expression="case_h - lid_t + plq_recess")
sketch("PlaqueHole", plq_hole); ext("PlaqueHole", "PlaqueRecess", "case_h - lid_t - 1", "plq_recess + 1", "cut", "Lid")
sketch("PlaqueFace", grow(plq, -plq_ch)); sketch("PlaqueOutline", plq)
ext("PlaqueFace", "PlaqueBed", "plq_top - plq_t", "plq_ch", "new", "Plaque", taper="45 deg")
ext("PlaqueOutline", "PlaqueBlock", "plq_top - plq_t + plq_ch", "plq_t - plq_ch", "join", "Plaque")
sketch("LidTextSketch", letters)
ext("LidTextSketch", "TextPocket", "case_h - inlay_d", "inlay_d + 1", "cut", "Lid")
ext("LidTextSketch", "TextInlay", "case_h - inlay_d", "inlay_d", "new", "LidText")
sketch("PlaqueTextSketch", plq_letters)
ext("PlaqueTextSketch", "PlaqueTextPocket", "plq_top - plq_t - 1", "plq_inlay + 1", "cut", "Plaque")
ext("PlaqueTextSketch", "PlaqueTextInlay", "plq_top - plq_t", "plq_inlay", "new", "PlaqueText")
sketch("PlaqueSealSketch", plq_seal)
ext("PlaqueSealSketch", "PlaqueSealPocket", "plq_top - plq_t - 1", "plq_inlay + 1", "cut", "Plaque")
ext("PlaqueSealSketch", "PlaqueSealInlay", "plq_top - plq_t", "plq_inlay", "new", "PlaqueSeal")
for b, col in (("Base", "#2b2e31"), ("Lid", "#2b2e31"), ("Plaque", "#2b2e31"), ("Insert", "#e0893a"), ("LatchL", "#e0893a"), ("LatchR", "#e0893a")):
    cmd("appearance.assign", bodies=[b], color=col)
cmd("appearance.assign", bodies=TEXT + PLQ_TEXT, color="#f2f2f2")
cmd("appearance.assign", bodies=SEAL, color="#c12e1f")

faces = [{"command": "body.print_face", "params": {"body": b, "point": [round(v, 3) for v in p]}} for b, p in (
    ("Base", (LO / 2, WO / 2, 0)), ("Lid", (25, WO / 2, P_top)), ("Insert", (150 + ox, beam_mid + oy, floor_t + paper_h)),
    ("LatchL", (lx[0] + lw / 2, -ua, RIM - 6)), ("LatchR", (lx[1] + lw / 2, -ua, RIM - 6)))]
# the letters are left out: they are cut and filled from one outline, and make_plate.py checks that they fill their pockets
def inside(b): return {"command": "inspect.interference", "params": {"bodies": b}}
chk = [{"command": "inspect.measure", "params": {}}, inside(["Base", "Lid", "Plaque", "Insert"] + bodies), {"command": "body.print_faces", "params": {}}]
json.dump({"commands": C + faces}, open('design.json', 'w'), separators=(',', ':'))
json.dump({"commands": chk}, open('check.json', 'w'), indent=1)
stl = {"Base": "base", "Insert": "insert", "LatchL": "latch"}
json.dump({"commands": faces + [{"command": "file.export_stl", "params": {"path": f"../print/{f}.stl", "bodies": [b], "lay_on_print_faces": True,
           "flat_faces": "compact", "curved_faces": "chord"}} for b, f in stl.items()]
           # the lid, the plaque and their text keep their place to each other: make_plate.py turns both over together
           + [{"command": "file.export_stl", "params": {"path": f"raw-{f}.stl", "bodies": b, "lay_on_print_faces": False,
               "flat_faces": "compact", "curved_faces": "chord"}} for b, f in ((["Lid"], "lid"), (TEXT, "lid-text"), (["Plaque"], "plaque"), (PLQ_TEXT, "plaque-text"), (SEAL, "plaque-seal"))]
           + [{"command": "file.export", "params": {"path": "../cad/caliper-case.step", "format": "step"}},
              # the lid and the plaque as one piece each, for print/: from before the letters are cut out and filled in
              # (this script doesn't save the design)
              {"command": "timeline.roll_to", "params": {"feature": "PlaqueBlock"}}]
           + [{"command": "file.export_stl", "params": {"path": f"raw-{b.lower()}-whole.stl", "bodies": [b], "lay_on_print_faces": False,
               "flat_faces": "compact", "curved_faces": "chord"}} for b in ("Lid", "Plaque")]}, open('export.json', 'w'), indent=1)

# ---- stand-ins for what goes in the case ----------------------------------------------------
C.clear(); z0 = floor_t + paper_h + ins_t
sketch("cBody", at(Polygon([(10, -9), (48, -9), (50, -14.5), (69, -14.5), (71, -9), (71, 22.5), (10, 22.5)])))
ext("cBody", "cBody", z0, cal_t, "new", "Caliper")
sketch("cBeam", at(box(0, 0, cal_len, beam_w))); ext("cBeam", "cBeam", z0 + 2.6, 3.5, "join", "Caliper")
sketch("cJaw", at(Polygon([(0, 0), (0, 19.5), (2, 19.5), (9, jaw_up), (12, 19.5), (12, 0), (25, -8), (16.6, -jaw_low), (8.3, -jaw_low), (0, -8)])))
ext("cJaw", "cJaw", z0 + 1.0, 5.5, "join", "Caliper")
sketch("cWheel", at(Point(76, -5).buffer(6))); ext("cWheel", "cWheel", z0 + .6, 8.5, "join", "Caliper")
az = z0 + rod_lift + rod_end_d / 2
cmd("solid.cylinder", diameter=rod_end_d, height=rod_len, base=[rx, ry, az], axis="X", operation="new", body_name="Rod", name="cRod")
cmd("solid.cylinder", diameter=rod_grip_d, height=60, base=[rx + 20, ry, az], axis="X", operation="join", targets=["Rod"], name="cGrip")
cmd("solid.box", length=200, width=72, height=5, corner=[LO / 2 - 100, WO / 2 - 36, floor_t], operation="new", body_name="Papers", name="cPapers")
cmd("appearance.assign", bodies=["Caliper"], color="#b8bcc2"); cmd("appearance.assign", bodies=["Rod"], color="#8f9499")
cmd("appearance.assign", bodies=["Papers"], color="#f5f5f0")
contents = list(C); json.dump({"commands": contents + [inside(["Base", "Lid", "Plaque", "Insert"] + bodies + ["Caliper", "Rod", "Papers"])]}, open('contents.json', 'w'), separators=(',', ':'))
def turn(bodies, deg, y, z): return {"command": "solid.move", "params": {"bodies": bodies, "axis": [1, 0, 0], "origin": [0, round(y, 3), round(z, 3)], "angle": f"{deg} deg"}}
LIDPARTS = ["Lid", "Plaque"] + TEXT + PLQ_TEXT + SEAL + bodies
opened = turn(LIDPARTS, -115, WO + lug_a, RIM)
json.dump({"commands": contents + [opened]}, open('open_view.json', 'w'), separators=(',', ':'))
json.dump({"commands": contents + [turn(LIDPARTS, -180, WO + lug_a, RIM)]}, open('flat_view.json', 'w'), separators=(',', ':'))
json.dump({"commands": contents + [opened, {"command": "solid.move", "params": {"bodies": ["Caliper", "Rod"], "translate": [0, 0, 75]}},
           {"command": "solid.move", "params": {"bodies": ["Insert"], "translate": [0, 0, 40]}}]}, open('exploded_view.json', 'w'), separators=(',', ':'))
print(f"finger scoops {scoop_l:.0f} mm long, {scoop_reach:.0f} mm beside the beam, floor openings {[round(q.area) for q in under.geoms]} mm2; "
      f"under the beam a finger has {2.6 + ins_t:.1f} mm down to the underside of the insert, then the {paper_h} mm paper space")
print(f"case {LO:.1f} x {WO:.1f} x {P_top:.1f} mm, base {RIM:.1f}, lid {lid_h}; latch snap {SNAP:.2f} mm; "
      f"clear under the insert {LO-2*wall:.1f} x {WO-2*(wall+pad_w):.1f} x {paper_h}; "
      f"filament: hinge 2 x {2*hlen-pin_stop-.5:.0f} mm, latch 2 x {2*(hs+lug_w)-pin_stop-.5:.0f} mm")
