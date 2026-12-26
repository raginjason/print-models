"""Lay the two exported parts (STL, already lying on their print faces) side by side in the middle of one
300 x 300 plate and write a 3MF with one object per part, each in its own colour (3MF materials extension, on the object and its triangles).
Usage: python make_plate.py STL_DIR OUT.3mf OUT_PLATE.png
The 3MF is written with fixed timestamps, so a rebuild gives the same bytes."""
import struct, sys, zipfile
import numpy as np
BED=300.0; GAP=6.0
COLORS={'Front':'#E0893A','Back':'#6CBF4B'}   # as in build_cmds.py
def read_stl(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[80:84])[0]
    assert len(b)==84+50*n, f'{path} is not a binary STL'
    return np.frombuffer(b[84:],dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]))['v'].reshape(-1,3,3).astype(float)
parts=[(n,read_stl(f'{sys.argv[1]}/{n.lower()}.stl')) for n in ('Front','Back')]
width=sum(np.ptp(t[...,0]) for _,t in parts)+GAP*(len(parts)-1)
x=(BED-width)/2; lay=[]
for n,t in parts:
    lo,hi=t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)
    lay.append((n,t-lo+[x,(BED-hi[1]+lo[1])/2,0])); x+=hi[0]-lo[0]+GAP
objs=items=''
for i,(n,t) in enumerate(lay,1):
    uv,inv=np.unique(t.reshape(-1,3).round(5),axis=0,return_inverse=True)
    vs=''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a,b,c in uv)
    ts=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" pid="{i+100}" p1="0"/>' for a,b,c in inv.reshape(-1,3))
    objs+=f'<m:colorgroup id="{i+100}"><m:color color="{COLORS[n]}FF"/></m:colorgroup><object id="{i}" type="model" name="{n}" pid="{i+100}" pindex="0"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'
    items+=f'<item objectid="{i}"/>'
head='<?xml version="1.0" encoding="UTF-8"?>\n'
model=head+f'<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02"><metadata name="Application">SolidCraft</metadata><resources>{objs}</resources><build>{items}</build></model>'
ct=head+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rels=head+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
with zipfile.ZipFile(sys.argv[2],'w') as z:
    for n,data in [('[Content_Types].xml',ct),('_rels/.rels',rels),('3D/3dmodel.model',model)]:
        info=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=0o644<<16; z.writestr(info,data)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
fig,ax=plt.subplots(figsize=(7,5))
for n,t in lay:
    col=COLORS[n]
    nz=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]>1e-9; up=t[nz]; up=up[np.argsort(up[...,2].mean(1))]
    k=up[...,2].mean(1)/t[...,2].max(); rgb=np.array(matplotlib.colors.to_rgb(col))
    ax.add_collection(PolyCollection(up[...,:2],facecolors=rgb*(0.55+0.45*k[:,None]),edgecolors='face',linewidths=0.3))
    ax.text(t[...,0].mean(),t[...,1].min()-2.5,n,ha='center',va='top')
ax.set_xlim(105,195); ax.set_ylim(120,180); ax.set_aspect('equal'); ax.set_title('As printed, middle of the plate (mm)')
plt.savefig(sys.argv[3],dpi=110,bbox_inches='tight')
