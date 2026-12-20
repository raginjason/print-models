"""Shaded iso render of the assembled parts. Usage: render_iso.py ASM_STL_DIR OUT.png"""
import sys, struct, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
def read_stl(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[80:84])[0]
    a=np.frombuffer(b[84:84+n*50],dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]))
    return a['v'].reshape(-1,3,3).astype(float)
cols={'LeftWall':'#8fa9c9','RightWall':'#8fa9c9','BackTie':'#e39b4a'}
fig=plt.figure(figsize=(11,7)); ax=fig.add_subplot(projection='3d')
L=np.array([0.4,-0.6,0.7]); L/=np.linalg.norm(L)
for n in ['LeftWall','FootTie1','FootTie2','FootTie3','FootTie4','BackTie','RightWall']:
    t=read_stl(f'{sys.argv[1]}/{n}.stl')
    nr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); nr/=np.linalg.norm(nr,axis=1)[:,None]+1e-12
    base=np.array(matplotlib.colors.to_rgb(cols.get(n,'#e39b4a')))
    sh=0.45+0.55*np.clip(nr@L,0,1)
    pc=Poly3DCollection(t,facecolors=np.clip(base[None]*sh[:,None],0,1),edgecolors='none')
    ax.add_collection3d(pc)
ax.set_xlim(0,280); ax.set_ylim(-75,210); ax.set_zlim(-70,210)
ax.set_box_aspect((280,285,280)); ax.view_init(elev=24,azim=-58); ax.set_axis_off()
plt.savefig(sys.argv[2],dpi=110,bbox_inches='tight')
