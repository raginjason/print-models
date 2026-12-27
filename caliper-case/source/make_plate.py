"""Lay the exported parts on plates and write them as 3MF, black with white lid text:
- print/caliper-case.3mf: all parts on one 300 x 300 plate (Creality K1 Max)
- print/lid-p3c.3mf: the lid alone on a 256 x 256 plate (Bambu P3C), for printing it in two colours
The lid and its text are two parts of one object, so a slicer gives each its own filament and keeps them
aligned. Also writes print/lid.stl and print/lid-text.stl, which share one origin, and images/plate.png.
The 3MFs have fixed timestamps, so a rebuild gives the same bytes."""
import struct, zipfile, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
BED, P3C = 300.0, 256.0
COLORS = [('Black PLA', '#1A1A1AFF'), ('White PLA', '#F2F2F2FF')]
BLACK, WHITE = 0, 1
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

lid, text = (read(f'raw-{f}.stl') * [1, -1, -1] for f in ('lid', 'lid-text'))     # turned over: outer face on the bed
o = lo(lid); lid, text = lid - o, text - o
assert abs(lo(text)[2]) < 1e-3, 'the text does not reach the lid face'
write('../print/lid.stl', lid); write('../print/lid-text.stl', text)
parts = {f: read(f'../print/{f}.stl') for f in ('base', 'insert', 'latch')}
for f, t in parts.items():
    if f != 'latch' and size(t)[0] < size(t)[1]: t = t[..., [1, 0, 2]] * [-1, 1, 1]
    parts[f] = t - lo(t)
for f, t in [*parts.items(), ('lid', lid), ('lid-text', text)]: print(f, 'as printed', size(t).round(2))
# an object is (name, [(part name, triangles, colour), ...])
def move(ob, d): return ob[0], [(n, t + d, c) for n, t, c in ob[1]]
one = lambda n, f, x=0, y=0: (n, [(n, parts[f] + [x, y, 0], BLACK)])
lid_ob = ('lid', [('lid', lid, BLACK), ('lid-text', text, WHITE)])
def centred(obs, bed, name):
    v = np.concatenate([t.reshape(-1, 3) for _, ps in obs for _, t, _ in ps])
    d = (bed - v.max(0) - v.min(0)) / 2; d[2] = 0; v = v + d
    print(name, 'plate', v.min(0).round(2), v.max(0).round(2))
    assert (v[:, :2] >= 2).all() and (v[:, :2] <= bed - 2).all(), 'does not fit the plate'
    return [move(ob, d) for ob in obs]
gap = 4.0; y1 = size(parts['base'])[1] + gap; y2 = y1 + size(lid)[1] + gap; xl = size(parts['base'])[0] + 6
full = centred([one('base', 'base'), move(lid_ob, [0, y1, 0]), one('insert', 'insert', 0, y2),
                one('latch-1', 'latch', xl, 40), one('latch-2', 'latch', xl, 80)], BED, 'K1 Max')
p3c = centred([lid_ob], P3C, 'P3C')

X = '<?xml version="1.0" encoding="UTF-8"?>\n'; O = 'http://schemas.openxmlformats.org/package/2006/'; M = 'http://schemas.microsoft.com/3dmanufacturing/'
def write_3mf(path, obs):
    res = '<basematerials id="1">' + ''.join(f'<base name="{n}" displaycolor="{c}"/>' for n, c in COLORS) + '</basematerials>'
    items = ''; i = 1
    for name, ps in obs:
        ids = []
        for n, t, c in ps:
            uv, inv = np.unique(t.reshape(-1, 3).round(5), axis=0, return_inverse=True); i += 1; ids.append(i)
            vs = ''.join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(p) for p in uv)
            ts = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(p) for p in inv.reshape(-1, 3) if len(set(p)) == 3)
            res += f'<object id="{i}" type="model" name="{n}" pid="1" pindex="{c}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'
        if len(ids) > 1:
            i += 1; res += f'<object id="{i}" type="model" name="{name}"><components>' + ''.join(f'<component objectid="{k}"/>' for k in ids) + '</components></object>'
        items += f'<item objectid="{i}"/>'
    files = {'[Content_Types].xml': f'{X}<Types xmlns="{O}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
             '_rels/.rels': f'{X}<Relationships xmlns="{O}relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="{M}2013/01/3dmodel"/></Relationships>',
             '3D/3dmodel.model': f'{X}<model unit="millimeter" xml:lang="en-US" xmlns="{M}core/2015/02"><resources>{res}</resources><build>{items}</build></model>'}
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items():
            info = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, d)
write_3mf('../print/caliper-case.3mf', full); write_3mf('../print/lid-p3c.3mf', p3c)

fig, axes = plt.subplots(1, 2, figsize=(14, 7.4))
def picture(ax, obs, bed, title, below):
    ax.add_patch(plt.Rectangle((0, 0), bed, bed, fill=False, lw=1.5))
    for name, ps in obs:
        for n, t, c in ps:
            if c == WHITE and not below: continue                    # the text is on the underside
            nz = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]
            tt = t[nz < -1e-9] if below else t[nz > 1e-9]; h = tt[..., 2].mean(1); k = np.argsort(-h if below else h)
            shade = .9 if c == WHITE else .45 - .35 * h / 24 if below else .25 + .45 * h / 24
            col = np.repeat(np.broadcast_to(shade, h.shape)[:, None], 3, 1)
            ax.add_collection(PolyCollection(tt[k][..., :2], facecolor=col[k], edgecolor=col[k], lw=.2))
        a = np.concatenate([t.reshape(-1, 3) for _, t, _ in ps]); m = (a.min(0) + a.max(0)) / 2
        if not below: ax.text(m[0], m[1] - (14 if 'latch' in name else 0), name, ha='center', va='center', fontsize=8, bbox=dict(fc='w', ec='none', alpha=.8, pad=1))
    ax.set_xlim(-5, bed + 5); ax.set_ylim((bed + 5, -5) if below else (-5, bed + 5)); ax.set_aspect('equal'); ax.set_title(title); ax.set_facecolor('#9fb6cf')
picture(axes[0], full, BED, 'caliper-case.3mf: 300 x 300 mm plate (K1 Max), from above', False)
picture(axes[1], p3c, P3C, 'lid-p3c.3mf: 256 x 256 mm plate (P3C), from under the plate', True)
plt.tight_layout(); plt.savefig('../images/plate.png', dpi=100)
