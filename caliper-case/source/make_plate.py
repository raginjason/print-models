"""Lay the exported parts on two 256 x 256 plates (Bambu P3C) and write them as 3MF, black with white text and a red seal:
- print/plate-1-lid-plaque.3mf: the lid with its text and the plaque with its text and seal, both face down (three colours)
- print/plate-2-base-insert-latches.3mf: the base, the insert and both latches (one colour)
The lid and the plaque are each one object with the lettering and the seal built in: these are parts of it, only so that a slicer
can give them their own filament, and they print fused into it. Also writes print/lid.stl and plaque.stl, each
as one mesh (an STL holds no colours), and images/plates.png. The colours use the 3MF materials extension, on
the object and its triangles, as in trash-can-handle-mount.
The 3MFs have fixed timestamps, so a rebuild gives the same bytes."""
import struct, zipfile, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
BED = 256.0
FRONT = 3.5       # plate 1 starts this far back, with the plaque, right of the corner that Bambu printers keep free at the front left
FRONT2 = 30.0     # and plate 2 behind that corner
COLORS = [('Black PLA', '#1A1A1AFF'), ('White PLA', '#F2F2F2FF'), ('Red PLA', '#C12E1FFF')]
BLACK, WHITE, RED = 0, 1, 2
STL = np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')])
def read(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]
    assert len(b) == 84 + 50 * n, f'{path} is not a binary STL'
    return np.frombuffer(b[84:], dtype=STL)['v'].reshape(-1, 3, 3).astype(float)
def write(path, t):
    a = np.zeros(len(t), dtype=STL); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a['n'] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; a['v'] = t.reshape(-1, 9)
    open(path, 'wb').write(b'caliper case'.ljust(80) + struct.pack('<I', len(t)) + a.tobytes())
def lo(t): return t.reshape(-1, 3).min(0)
def hi(t): return t.reshape(-1, 3).max(0)
def size(t): return hi(t) - lo(t)

def inlaid(name, inlays, turn, upright=True):
    """A part, its inlays (the second and third colours), and all of it as one mesh, face down on the bed."""
    ts = [read(f'raw-{f}.stl') * turn for f in (f'{name}-whole', name, *(f'{name}-{i}' for i in inlays))]
    if not upright: ts = [t[..., [1, 0, 2]] * [-1, 1, 1] for t in ts]                          # a quarter turn
    whole, *ts = [t - lo(ts[0]) for t in ts]
    assert abs(sum(map(vol, ts)) - vol(whole)) < 1, f'the inlays do not fill their pockets in the {name}'
    assert all(abs(lo(t)[2]) < 1e-3 for t in ts), f'an inlay does not reach the face of the {name}'
    write(f'../print/{name}.stl', whole)
    return whole, *ts
vol = lambda t: np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
whole, lid, text = inlaid('lid', ['text'], [1, -1, -1])                      # turned over: outer face on the bed
plq_whole, plaque, plq_text, seal = inlaid('plaque', ['text', 'seal'], [1, 1, 1], False)   # its face already points down
parts = {f: read(f'../print/{f}.stl') for f in ('base', 'insert', 'latch')}
for f, t in parts.items():
    if f != 'latch' and size(t)[0] < size(t)[1]: t = t[..., [1, 0, 2]] * [-1, 1, 1]
    parts[f] = t - lo(t)
for f, t in [*parts.items(), ('lid', whole), ('lettering', text), ('plaque', plq_whole), ('plaque-lettering', plq_text), ('plaque-seal', seal)]: print(f, 'as printed', size(t).round(2))
# an object is (name, [(part name, triangles, colour), ...])
def move(ob, d): return ob[0], [(n, t + d, c) for n, t, c in ob[1]]
one = lambda n, f, x=0, y=0: (n, [(n, parts[f] + [x, y, 0], BLACK)])
plq_at = [90, -size(plaque)[1] - 2.5, 0]              # in the strip in front of the lid, right of the corner Bambu printers keep free
plq_ob = ('plaque', [('plaque', plaque + plq_at, BLACK), ('plaque-lettering', plq_text + plq_at, WHITE), ('plaque-seal', seal + plq_at, RED)])
lid_ob = ('lid', [('lid', lid, BLACK), ('lettering', text, WHITE)])
def placed(obs, name, front=None):
    """Centre the objects on the plate, or put them `front` mm from its front edge."""
    v = np.concatenate([t.reshape(-1, 3) for _, ps in obs for _, t, _ in ps])
    d = (BED - v.max(0) - v.min(0)) / 2; d[2] = 0
    if front is not None: d[1] = front - v.min(0)[1]
    v = v + d
    print(name, v.min(0).round(2), v.max(0).round(2))
    assert (v[:, :2] >= 2).all() and (v[:, :2] <= BED - 2).all(), 'does not fit the plate'
    return [move(ob, d) for ob in obs]
gap = 4.0; yi = size(parts['base'])[1] + gap; yb = yi + size(parts['insert'])[1] + gap
plate1 = placed([plq_ob, lid_ob], 'plate 1', FRONT)
plate2 = placed([one('base', 'base'), one('insert', 'insert', 0, yi), one('latch-1', 'latch', 90, yb), one('latch-2', 'latch', 140, yb)], 'plate 2', FRONT2)

X = '<?xml version="1.0" encoding="UTF-8"?>\n'; O = 'http://schemas.openxmlformats.org/package/2006/'; M = 'http://schemas.microsoft.com/3dmanufacturing/'
def write_3mf(path, obs):
    res = ''.join(f'<m:colorgroup id="{101 + k}"><m:color color="{c}"/></m:colorgroup>' for k, (_, c) in enumerate(COLORS))
    items = ''; i = 1
    for name, ps in obs:
        ids = []
        for n, t, c in ps:
            uv, inv = np.unique(t.reshape(-1, 3).round(5), axis=0, return_inverse=True); i += 1; ids.append(i)
            vs = ''.join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(p) for p in uv)
            ts = ''.join('<triangle v1="%d" v2="%d" v3="%d" ' % tuple(p) + f'pid="{101 + c}" p1="0"/>' for p in inv.reshape(-1, 3) if len(set(p)) == 3)
            res += f'<object id="{i}" type="model" name="{n}" pid="{101 + c}" pindex="0"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'
        if len(ids) > 1:
            i += 1; res += f'<object id="{i}" type="model" name="{name}"><components>' + ''.join(f'<component objectid="{k}"/>' for k in ids) + '</components></object>'
        items += f'<item objectid="{i}"/>'
    files = {'[Content_Types].xml': f'{X}<Types xmlns="{O}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
             '_rels/.rels': f'{X}<Relationships xmlns="{O}relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="{M}2013/01/3dmodel"/></Relationships>',
             '3D/3dmodel.model': f'{X}<model unit="millimeter" xml:lang="en-US" xmlns="{M}core/2015/02" xmlns:m="{M}material/2015/02"><resources>{res}</resources><build>{items}</build></model>'}
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items():
            info = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, d)
write_3mf('../print/plate-1-lid-plaque.3mf', plate1); write_3mf('../print/plate-2-base-insert-latches.3mf', plate2)

fig, axes = plt.subplots(1, 3, figsize=(20, 7))
def picture(ax, obs, bed, title, below):
    ax.add_patch(plt.Rectangle((0, 0), bed, bed, fill=False, lw=1.5))
    for name, ps in obs:
        for n, t, c in ps:
            if c != BLACK and not below: continue                    # the text and the seal are on the underside
            nz = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]
            tt = t[nz < -1e-9] if below else t[nz > 1e-9]; h = tt[..., 2].mean(1); k = np.argsort(-h if below else h)
            shade = .9 if c == WHITE else .45 - .35 * h / 24 if below else .25 + .45 * h / 24
            col = np.tile([.76, .18, .12], (len(k), 1)) if c == RED else np.repeat(np.broadcast_to(shade, h.shape)[:, None], 3, 1)
            ax.add_collection(PolyCollection(tt[k][..., :2], facecolor=col[k], edgecolor=col[k], lw=.2))
        a = np.concatenate([t.reshape(-1, 3) for _, t, _ in ps]); m = (a.min(0) + a.max(0)) / 2
        if not below: ax.text(m[0], m[1] + (14 if 'latch' in name else 0), name, ha='center', va='center', fontsize=8, bbox=dict(fc='w', ec='none', alpha=.8, pad=1))
    ax.set_xlim(-5, bed + 5); ax.set_ylim((bed + 5, -5) if below else (-5, bed + 5)); ax.set_aspect('equal'); ax.set_title(title); ax.set_facecolor('#9fb6cf')
picture(axes[0], plate1, BED, 'Plate 1 from above: plaque and lid, face down', False)
picture(axes[1], plate1, BED, 'Plate 1 from under the plate: the text and the seal lie face down on it', True)
picture(axes[2], plate2, BED, 'Plate 2 from above: base, insert and latches', False)
plt.tight_layout(); plt.savefig('../images/plates.png', dpi=90)
