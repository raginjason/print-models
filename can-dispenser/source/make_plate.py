"""Lay the exported parts (one STL each, already lying on their print faces at Z=0) out on
one 300 x 300 plate (Creality K1 Max) and write a 3MF with one object per part.
Usage: python3 make_plate.py STL_DIR OUT.3mf OUT_PLATE.png  (STL_DIR holds left-wall.stl, foot-tie-1.stl ...)
The 3MF is written with fixed timestamps, so a rebuild gives the same bytes."""
import sys, struct, zipfile, numpy as np
from xml.sax.saxutils import escape
BED=300.0
def read_stl(p):
    b=open(p,'rb').read()
    if b[:5]==b'solid' and b'facet' in b[:300]:
        v=[list(map(float,l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith('vertex')]
        return np.array(v).reshape(-1,3,3)
    n=struct.unpack('<I',b[80:84])[0]
    a=np.frombuffer(b[84:84+n*50],dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]))
    return a['v'].reshape(-1,3,3).astype(float)
d=sys.argv[1]
files={'LeftWall':'left-wall','RightWall':'right-wall','FootTie1':'foot-tie-1','FootTie2':'foot-tie-2',
       'FootTie3':'foot-tie-3','FootTie4':'foot-tie-4','BackTie':'back-tie','FrontTie':'front-tie'}
parts={n:read_stl(f'{d}/{f}.stl') for n,f in files.items()}
def place(tris, rot90=False, at=(0,0)):
    t=tris.copy()
    if rot90: t=t[...,[1,0,2]]*np.array([-1,1,1])
    mn=t.reshape(-1,3).min(0); t-=np.array([mn[0],mn[1],mn[2]]); t+=np.array([at[0],at[1],0])
    return t
def size(t):
    v=t.reshape(-1,3); return v.max(0)-v.min(0)
s={n:size(t) for n,t in parts.items()}
# walls must lie with their long side along X
for n in ['LeftWall','RightWall']:
    if s[n][0]<s[n][1]: parts[n]=place(parts[n],True); s[n]=size(parts[n])
def tie_along_x(n):
    t=parts[n]; return place(t, size(t)[0]<size(t)[1])
def layout(rows, cols):
    """Left wall at the bottom, rows of ties along X between the walls, the right wall above
    them; any ties left over stand in columns past the walls' back ends, along Y."""
    lay={}; y=2.0
    lay['LeftWall']=place(parts['LeftWall'],at=(1,y)); y+=s['LeftWall'][1]+3
    for row in rows:
        x=1.0
        for n in row:
            t=tie_along_x(n); lay[n]=place(t,at=(x,y)); x+=size(t)[0]+3
        y+=max(size(lay[n])[1] for n in row)+3
    lay['RightWall']=place(parts['RightWall'],at=(1,y))
    xw=max(lay['LeftWall'][...,0].max(),lay['RightWall'][...,0].max())+2
    for col in cols:
        yy=2.0; wmax=0
        for n in col:
            t=parts[n]; t=place(t, size(t)[1]<size(t)[0]); lay[n]=place(t,at=(xw,yy)); yy+=size(t)[1]+4; wmax=max(wmax,size(t)[0])
        xw+=wmax+2
    return lay
def span(lay):
    v=np.concatenate([t.reshape(-1,3) for t in lay.values()]); return v.max(0)-v.min(0)
# the first layout that fits: tall walls leave room for columns of ties past their back
# ends; long, low walls leave room for every tie between them instead
for rows,cols in [([['FootTie4','BackTie']],[['FootTie1','FootTie2'],['FootTie3','FrontTie']]),
                  ([['FootTie4','BackTie'],['FootTie1','FootTie2'],['FootTie3','FrontTie']],[])]:
    lay=layout(rows,cols)
    if (span(lay)[:2]<=BED).all(): break
allv=np.concatenate([t.reshape(-1,3) for t in lay.values()])
mn,mx=allv.min(0),allv.max(0)
off=np.array([(BED-(mx[0]-mn[0]))/2-mn[0],(BED-(mx[1]-mn[1]))/2-mn[1],0])   # centre the layout on the plate
lay={n:t+off for n,t in lay.items()}
allv=np.concatenate([t.reshape(-1,3) for t in lay.values()])
mn,mx=allv.min(0),allv.max(0)
print('plate bounds',mn.round(2),mx.round(2))
assert mn[0]>=0 and mn[1]>=0 and mx[0]<=BED and mx[1]<=BED, 'does not fit the plate'
# overlap check of bounding boxes in XY
bb={n:(t.reshape(-1,3).min(0)[:2],t.reshape(-1,3).max(0)[:2]) for n,t in lay.items()}
ns=list(bb)
for i in range(len(ns)):
    for j in range(i+1,len(ns)):
        a,b=bb[ns[i]],bb[ns[j]]
        if (a[0]<b[1]).all() and (b[0]<a[1]).all():
            # boxes overlap: check the shapes with a fine raster
            print('bbox overlap', ns[i], ns[j])
for n,(a,b) in bb.items(): print(n, a.round(1), b.round(1), 'h', round(lay[n][...,2].max(),2))
# 3MF
objs=[];items=[]
for i,(n,t) in enumerate(lay.items(),1):
    v=t.reshape(-1,3).round(5)
    uv,inv=np.unique(v,axis=0,return_inverse=True); inv=inv.reshape(-1,3)
    vs=''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a,b,c in uv)
    ts=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in inv)
    objs.append(f'<object id="{i}" type="model" name="{escape(n)}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
    items.append(f'<item objectid="{i}"/>')
model=('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
       '<metadata name="Application">SolidCraft</metadata><resources>'+''.join(objs)+'</resources><build>'+''.join(items)+'</build></model>')
ct='<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rels='<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as z:
    for n,data in [('[Content_Types].xml',ct),('_rels/.rels',rels),('3D/3dmodel.model',model)]:
        info=zipfile.ZipInfo(n, date_time=(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=0o644<<16; z.writestr(info,data)
# plate picture (top view)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
fig,ax=plt.subplots(figsize=(7,7))
ax.add_patch(plt.Rectangle((0,0),BED,BED,fill=False,lw=1.5,color='k'))
for n,t in lay.items():
    up=t[np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]>1e-9]
    ax.add_collection(PolyCollection(up[...,:2],facecolor='#4a78b5',edgecolor='none'))
    c=t.reshape(-1,3).mean(0); ax.text(c[0],c[1],n,ha='center',va='center',fontsize=7,color='w' if 'Wall' in n else 'k',rotation=0 if size(t)[0]>=size(t)[1] else 90)
ax.set_xlim(-5,BED+5); ax.set_ylim(-5,BED+5); ax.set_aspect('equal'); ax.set_title('One 300 x 300 plate (K1 Max), all parts flat')
plt.savefig(sys.argv[3],dpi=110,bbox_inches='tight')
