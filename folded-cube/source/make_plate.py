"""Put the exported net (STL, lying on its bed face) in the middle of one 300 x 300 plate and write a 3MF with
its filament declared (3MF materials extension: Black PLA, on the object and its triangles), plus a picture.
Usage: python make_plate.py STL OUT.3mf OUT_PLATE.png
Change COLOR to print it in another colour. The 3MF is written with fixed timestamps, so a rebuild gives the same bytes."""
import struct, sys, zipfile
import numpy as np
BED=300.0
COLOR=('Black PLA','#1A1A1A')   # the CAD and its pictures stay light grey, so the edges show
def read_stl(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[80:84])[0]
    assert len(b)==84+50*n, f'{path} is not a binary STL'
    return np.frombuffer(b[84:],dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]))['v'].reshape(-1,3,3).astype(float)
t=read_stl(sys.argv[1]); lo,hi=t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)
t=t-lo+[(BED-hi[0]+lo[0])/2,(BED-hi[1]+lo[1])/2,0]
uv,inv=np.unique(t.reshape(-1,3).round(5),axis=0,return_inverse=True)
vs=''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a,b,c in uv)
ts=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" pid="1" p1="0"/>' for a,b,c in inv.reshape(-1,3))
head='<?xml version="1.0" encoding="UTF-8"?>\n'
model=head+('<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
  'xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02"><metadata name="Application">SolidCraft</metadata>'
  f'<resources><basematerials id="1"><base name="{COLOR[0]}" displaycolor="{COLOR[1]}FF"/></basematerials>'
  f'<object id="2" type="model" name="Folded cube" pid="1" pindex="0"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'
  '</resources><build><item objectid="2"/></build></model>')
ct=head+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rels=head+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
with zipfile.ZipFile(sys.argv[2],'w') as z:
    for n,data in [('[Content_Types].xml',ct),('_rels/.rels',rels),('3D/3dmodel.model',model)]:
        info=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=0o644<<16; z.writestr(info,data)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
fig,ax=plt.subplots(figsize=(7,7))
ax.add_patch(plt.Rectangle((0,0),BED,BED,fill=False,lw=1.5,color='k'))
ax.add_patch(plt.Rectangle((22,22),256,256,fill=False,ls='--',lw=1,color='#555'))
ax.text(150,281,'P3C bed, 256 mm',ha='center',va='bottom',fontsize=8,color='#333')
nz=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]>1e-9; up=t[nz]; up=up[np.argsort(up[...,2].mean(1))]
k=up[...,2].mean(1)/t[...,2].max(); rgb=np.maximum(matplotlib.colors.to_rgb(COLOR[1]),0.3)   # lifted so a dark filament still shows its edges
ax.add_collection(PolyCollection(up[...,:2],facecolors=rgb*(0.55+0.45*k[:,None]),edgecolors='face',linewidths=0.3))
ax.set_xlim(-5,BED+5); ax.set_ylim(-5,BED+5); ax.set_aspect('equal'); ax.set_facecolor('#9fb6cf')
ax.set_title(f'One part, flat on a 300 x 300 plate (mm); {COLOR[0]}')
plt.savefig(sys.argv[3],dpi=110,bbox_inches='tight')
