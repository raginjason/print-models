"""Folds the net with the hinge films BENDING, not pivoting on a line, and measures how far every edge stays open.
Each film between its two panels (width L, thickness h) keeps its length along the neutral fibre, k*h above the bed
(k=0.5: mid-film), and wraps 90 degrees round an arc of radius L/(pi/2). So each panel's film edge ends up
  R = L/(pi/2) + (1-k)*h   short of the cube's outside corner (arc)      R = L/2 + h/2 (sharp crease mid-film)
on both sides of every hinge, and that is how far a panel edge must reach to meet its neighbour.
Reads geom.json (written by build_cmds.py); compares it with the first printed version. Writes fold_sim.json and the
section picture. Stops if a mitre is open or jammed by more than LIMIT in the arc case, or a hinge jams on the way up.
Usage: python fold_sim.py OUT.png   (everything in mm; a gap under 0 is an overlap)"""
import json, math, sys
import numpy as np
from shapely import affinity, union_all
from shapely.geometry import MultiPoint, Point, Polygon
LIMIT=0.15
# First print (commit 1140789), measured from the film's ends: 40 mm panels, 0.8 mm film gap at the bed. Its 45 degree
# walls start at the bed, so at the top of the 0.42 mm film the groove is 0.8+2*0.42 wide: that is the part that bends.
FIRST=dict(name='first print',L=1.64,h=0.42,t=2.0,sq=39.16,seam=0.72,hinge=0.42,wall=False,inset=0.58)
NEW=json.load(open('geom.json'))
CASES={'arc':lambda L,h:2*L/math.pi+h/2,'arc, warm film (k=0.35)':lambda L,h:2*L/math.pi+0.65*h,'sharp crease':lambda L,h:L/2+h/2}
PANELS=dict(Left=(0,0),Base=(1,0),Right=(2,0),Lid=(3,0),Back=(1,1),Front=(1,-1))
CELL={v:k for k,v in PANELS.items()}; DIRS=((1,0),(-1,0),(0,1),(0,-1)); UP=np.array([0,0,1.])
def frames(g,R):
    """Each folded panel: centre of its outside face, its two in-plane axes and its inward normal."""
    half=g['sq']/2+R; f={'Base':(np.zeros(3),np.array([1.,0,0]),np.array([0,1.,0]),UP)}
    def hang(src,d,dst):
        c,x,y,n=f[src]; o=d[0]*x+d[1]*y                     # o: towards the hinge, and then the new panel's inward normal reversed
        turn=lambda v:v-np.dot(v,o)*o+np.dot(v,o)*n          # in-plane direction o turns up to n
        f[dst]=(c+half*o+half*n,turn(x),turn(y),-o)
    for d,dst in (((1,0),'Right'),((-1,0),'Left'),((0,1),'Back'),((0,-1),'Front')): hang('Base',d,dst)
    hang('Right',(1,0),'Lid'); return f
def hinged(p,d): return (PANELS[p][0]+d[0],PANELS[p][1]+d[1]) in CELL
def edges(g,R):
    """Gap across the mitre at each of the cube's 12 edges, square to the mitre faces."""
    f=frames(g,R); E=[]
    for p in PANELS:
        c,x,y,n=f[p]
        for d in DIRS:
            o=d[0]*x+d[1]*y; r=g['hinge'] if hinged(p,d) else g['seam']
            E.append((p,hinged(p,d),c+(g['sq']/2+r)*o,(o+n)/math.sqrt(2)))   # a point on the mitre face and its outward normal
    out=[]; used=set()
    for i,(p,h,a,m) in enumerate(E):
        for j,(q,_,b,k) in enumerate(E):
            if j>i and np.allclose(m,-k) and abs(np.dot(a-b,np.cross(f[p][3],f[q][3])))<1e-6 and np.linalg.norm(a-b)<6:
                out.append((f'{p}-{q}','hinge' if h else 'glued',round(float(np.dot(b-a,m)),3))); used|={i,j}
    assert len(out)==12 and len(used)==24,(len(out),len(used)); return out
def reach(g,hinge,z): return (min(0,g['hinge']-z) if g['wall'] else g['hinge']-z) if hinge else g['seam']-z
def corner_holes(g,R):
    """Look down each of the cube's 8 diagonals: the widest round pin that passes straight into the cube there."""
    f=frames(g,R); half=g['sq']/2+R; mid=half*UP; solids=[]
    for p,(c,x,y,n) in f.items():
        def rect(z):
            e=[g['sq']/2+reach(g,hinged(p,d),z) for d in DIRS]
            return [c+z*n+u*x+v*y for u in (e[0],-e[1]) for v in (e[2],-e[3])]
        zs=sorted({*np.linspace(0,g['t'],21),min(g['hinge'],g['t'])}); solids+=[rect(a)+rect(b) for a,b in zip(zs,zs[1:])]
        for d in DIRS:
            if hinged(p,d) and sum(np.multiply(d,(1,1)))>0 or (p=='Base' and hinged(p,d)):   # each film once
                o=d[0]*x+d[1]*y; w=np.cross(n,o); w0=g['sq']/2-g['inset']; s=c+g['sq']/2*o+R*n
                a=np.linspace(0,math.pi/2,13); at=lambda q,r,v:s+r*(math.sin(q)*o-math.cos(q)*n)+v*w
                solids+=[[at(q,r,v) for q in (q0,q1) for r in (R,R-g['h']) for v in (-w0,w0)] for q0,q1 in zip(a,a[1:])]
    res=[]
    for k in np.ndindex(2,2,2):
        v=mid+half*(2*np.array(k)-1); ax=(mid-v)/np.linalg.norm(mid-v); u=np.cross(ax,[0,0,1.]); u/=np.linalg.norm(u); w=np.cross(ax,u)
        near=[np.array(s) for s in solids]; near=[s for s in near if min(np.linalg.norm(s-v,axis=1))<60]
        sil=union_all([MultiPoint(np.c_[(s-v)@u,(s-v)@w]).convex_hull for s in near if np.dot(s.mean(0)-mid,v-mid)>0],grid_size=1e-5)
        win=Point(0,0).buffer(4).difference(sil.buffer(1e-4)); best=0
        for h in getattr(win,'geoms',[win]):
            if h.is_empty or h.distance(Point(0,0))>1: continue
            lo,hi=0,4
            for _ in range(14):
                m=(lo+hi)/2; lo,hi=(lo,m) if h.buffer(-m).is_empty else (m,hi)
            best=max(best,2*lo)
        res.append(round(best,2))
    return res
def section(g,kind,R):
    """The two panels at one edge in cross-section, flat on the bed: the first one's film edge at x=0, body towards -x."""
    h=kind=='hinge'; zs=sorted({0,g['hinge'] if h and g['wall'] else 0,g['t']})
    return Polygon([(-6,0)]+[(reach(g,h,z),z) for z in zs]+[(-6,g['t'])])
def fold(g,kind,R,ang):
    """Both panels and the film with the hinge bent to ang degrees."""
    a=section(g,kind,R); flat=affinity.scale(a,-1,1,origin=(0,0)); h=g['h']; q=math.radians(ang)
    rn=g['L']/q; c=(0,h/2+rn); b=affinity.rotate(flat,ang,origin=c)
    s=np.linspace(-math.pi/2,-math.pi/2+q,40); film=Polygon([(c[0]+r*math.cos(i),c[1]+r*math.sin(i)) for r,ss in ((rn+h/2,s),(rn-h/2,s[::-1])) for i in ss])
    return a,b,film
def main():
    rep={}
    for g in (FIRST,NEW):
        r=rep[g['name']]={'film_width':g['L'],'outer_fibre_strain_pct':round(100*g['h']/2/(2*g['L']/math.pi),0),'cases':{}}
        for n,fn in CASES.items():
            R=fn(g['L'],g['h']); E=edges(g,R)
            r['cases'][n]=dict(reach_needed=round(R,3),cube=round(g['sq']+2*R,2),glued_gap=sorted({x[2] for x in E if x[1]=='glued'}),hinge_gap=sorted({x[2] for x in E if x[1]=='hinge'}),corner_pin=max(corner_holes(g,R)))
        r['edges_arc']=edges(g,CASES['arc'](g['L'],g['h']))
        r['hinge_overlap_while_folding_mm2']=round(max(a.intersection(b).area for a,b,_ in (fold(g,'hinge',0,q) for q in range(5,91,5))),4)
        print(f"{g['name']}: film {g['L']} mm, strain {r['outer_fibre_strain_pct']:.0f}%, overlap while folding {r['hinge_overlap_while_folding_mm2']} mm2")
        for n,c in r['cases'].items(): print(f"  {n:24s} cube {c['cube']}  glued mitres {c['glued_gap']}  hinge mitres {c['hinge_gap']}  corner pin {c['corner_pin']}")
    json.dump(rep,open('fold_sim.json','w'),indent=1)
    picture(sys.argv[1])
    bad=[e for e in rep[NEW['name']]['edges_arc'] if abs(e[2])>LIMIT]
    assert not bad,f'edges that do not meet: {bad}'
    assert rep[NEW['name']]['hinge_overlap_while_folding_mm2']<1e-3,'a hinge jams before 90 degrees'
def picture(out):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,2,figsize=(9,9.4))
    def draw(ax,shape,**k): ax.add_patch(plt.Polygon(np.array(shape.exterior.coords),**k))
    for row,g in zip(axs,(FIRST,NEW)):
        R=CASES['arc'](g['L'],g['h'])
        for ax,kind in zip(row,('hinge','glued')):
            a=section(g,kind,R); b=affinity.affine_transform(a,[0,-1,-1,0,R,R])   # mirrored in the cube's diagonal
            draw(ax,a,fc='#e9b27c',ec='#333'); draw(ax,b,fc='#8fb7df',ec='#333')
            if kind=='hinge': draw(ax,fold(g,'hinge',R,90)[2],fc='#555',ec='#333')
            gap=math.sqrt(2)*(R-g[{'hinge':'hinge','glued':'seam'}[kind]])
            ax.set_title(f"{g['name'].capitalize()}: {kind} edge, mitre open {gap:.2f} mm",fontsize=10)
            ax.set_xlim(-4,R+.4); ax.set_ylim(-.4,R+4); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle('Folded edges in section, film bent in an arc (outside corner at bottom right)',fontsize=11)
    plt.tight_layout(); plt.savefig(out,dpi=120)
if __name__=='__main__': main()
