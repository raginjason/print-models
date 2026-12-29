"""Small STL and 3MF helpers for the photo board's scripts (numpy only)."""
import struct, zipfile
import numpy as np
from xml.sax.saxutils import escape

def read_stl(p):
    """Triangles of an STL as an (n, 3, 3) array."""
    b = open(p, 'rb').read()
    if b[:5] == b'solid' and b'facet' in b[:300]:
        v = [list(map(float, l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith('vertex')]
        return np.array(v).reshape(-1, 3, 3)
    n = struct.unpack('<I', b[80:84])[0]
    a = np.frombuffer(b[84:84 + n*50], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    return a['v'].reshape(-1, 3, 3).astype(float)

def normals(t):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def _mesh_xml(t):
    v = t.reshape(-1, 3).round(5)
    uv, inv = np.unique(v, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
    vs = ''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in uv)
    ts = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in inv)
    return f'<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh>'

def write_3mf(path, objects, colors):
    """objects: list of (name, [(part_name, triangles, color_index), ...]). An object with more than one part
    is written as one object made of components, so a slicer loads it as one object with a part per colour.
    colors: list of (name, '#RRGGBBAA'). Fixed timestamps, so a rebuild gives the same bytes."""
    res = ['<basematerials id="1">' + ''.join(f'<base name="{escape(n)}" displaycolor="{c}"/>' for n, c in colors) + '</basematerials>']
    items = []; oid = 2
    for name, parts in objects:
        ids = []
        for pname, t, ci in parts:
            res.append(f'<object id="{oid}" type="model" name="{escape(pname)}" pid="1" pindex="{ci}">{_mesh_xml(t)}</object>')
            ids.append(oid); oid += 1
        if len(ids) == 1:
            items.append(f'<item objectid="{ids[0]}"/>')
        else:
            comps = ''.join(f'<component objectid="{i}"/>' for i in ids)
            res.append(f'<object id="{oid}" type="model" name="{escape(name)}"><components>{comps}</components></object>')
            items.append(f'<item objectid="{oid}"/>'); oid += 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<metadata name="Application">SolidCraft</metadata><resources>' + ''.join(res) + '</resources><build>'
             + ''.join(items) + '</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, data in [('[Content_Types].xml', ct), ('_rels/.rels', rels), ('3D/3dmodel.model', model)]:
            info = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16; z.writestr(info, data)
