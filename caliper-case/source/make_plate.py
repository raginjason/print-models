"""Lay the exported parts on one 300 x 300 plate (Creality K1 Max): print/caliper-case.3mf and
images/plate.png. The 3MF has fixed timestamps, so a rebuild gives the same bytes."""
import struct, zipfile, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
BED = 300.0
def read(f):
    b = open(f'../print/{f}.stl', 'rb').read()
    if b[:5] == b'solid' and b'facet' in b[:300]:
        return np.array([l.split()[1:4] for l in b.decode().splitlines() if l.strip().startswith('vertex')], float).reshape(-1, 3, 3)
    n = struct.unpack('<I', b[80:84])[0]
    return np.frombuffer(b[84:84 + n * 50], dtype=[('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')])['v'].reshape(-1, 3, 3).astype(float)
def put(t, x, y):
    return t - t.reshape(-1, 3).min(0) + [x, y, 0]
def size(t): v = t.reshape(-1, 3); return v.max(0) - v.min(0)
parts = {f: read(f) for f in ('base', 'lid', 'insert', 'latch')}
for f, t in parts.items():
    if f != 'latch' and size(t)[0] < size(t)[1]: t = t[..., [1, 0, 2]] * [-1, 1, 1]
    print(f, 'as printed', size(t).round(2)); parts[f] = put(t, 0, 0)
gap = 4.0; y = 0; lay = []
for f in ('base', 'lid', 'insert'):
    lay.append((f, put(parts[f], 0, y))); y += size(parts[f])[1] + gap
xl = size(parts['base'])[0] + 6
lay += [('latch-1', put(parts['latch'], xl, 40)), ('latch-2', put(parts['latch'], xl, 80))]
v = np.concatenate([t.reshape(-1, 3) for _, t in lay]); shift = (BED - v.max(0) - v.min(0)) / 2; shift[2] = 0
lay = [(n, t + shift) for n, t in lay]; v = v + shift
print('plate', v.min(0).round(2), v.max(0).round(2)); assert (v[:, :2] >= 2).all() and (v[:, :2] <= BED - 2).all(), 'does not fit the plate'
objs = items = ''
for i, (n, t) in enumerate(lay, 1):
    uv, inv = np.unique(t.reshape(-1, 3).round(5), axis=0, return_inverse=True)
    vs = ''.join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(p) for p in uv)
    ts = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(p) for p in inv.reshape(-1, 3) if len(set(p)) == 3)
    objs += f'<object id="{i}" type="model" name="{n}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'
    items += f'<item objectid="{i}"/>'
X = '<?xml version="1.0" encoding="UTF-8"?>\n'; O = 'http://schemas.openxmlformats.org/package/2006/'; M = 'http://schemas.microsoft.com/3dmanufacturing/'
files = {'[Content_Types].xml': f'{X}<Types xmlns="{O}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
         '_rels/.rels': f'{X}<Relationships xmlns="{O}relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="{M}2013/01/3dmodel"/></Relationships>',
         '3D/3dmodel.model': f'{X}<model unit="millimeter" xml:lang="en-US" xmlns="{M}core/2015/02"><resources>{objs}</resources><build>{items}</build></model>'}
with zipfile.ZipFile('../print/caliper-case.3mf', 'w', zipfile.ZIP_DEFLATED) as z:
    for n, d in files.items():
        info = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
        z.writestr(info, d)
fig, ax = plt.subplots(figsize=(7, 7)); ax.add_patch(plt.Rectangle((0, 0), BED, BED, fill=False, lw=1.5))
for n, t in lay:
    nz = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); up = nz[:, 2] > 1e-9
    tt = t[up]; h = tt[..., 2].mean(1); o = np.argsort(h); c = plt.cm.Blues(.35 + .55 * h / max(h.max(), 1))
    ax.add_collection(PolyCollection(tt[o][..., :2], facecolor=c[o], edgecolor='none'))
    m = (t.reshape(-1, 3).min(0) + t.reshape(-1, 3).max(0)) / 2
    ax.text(m[0], m[1] - (16 if 'latch' in n else 0), n, ha='center', va='center', fontsize=7 if 'latch' in n else 10, bbox=dict(fc='w', ec='none', alpha=.8, pad=1))
ax.set_xlim(-5, BED + 5); ax.set_ylim(-5, BED + 5); ax.set_aspect('equal'); ax.set_title('One 300 x 300 mm plate (K1 Max)')
plt.savefig('../images/plate.png', dpi=110, bbox_inches='tight')
