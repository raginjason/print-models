"""Cross-section profiles for the one-lane can dispenser (v7: guide ribs on the top rail), side view.
x = depth from the front (0) to the back, z = height. Units mm.
Writes profiles.json: polygons for the wall, the members (shelves, lip, back guide, feet)
the guide ribs, and the tongue (members shrunk 0.15 mm, the part that sits in the right wall's pocket)."""
import math, json
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

P = dict(R=33.0, slope_deg=2.0, base=6.0, tb=3.0, tt=3.0, xc=199.0, topb=90.0,
         lip_r=40.0, lip_h=25.0, lip_x=41.0, t=3.0, Hw=128.0, x_top_front=48.0,
         wall_front_top_x=25.0, feet=[(8,16),(111,119),(192,200),(242,250)],
         win_margin=6.0, win_member_gap=7.0, web=7.0, web_pitch=55.0, win_round=5.0,
         clear=0.15, rib_w=6.0, rib_t=1.2,
         grab_w=100.0, thumb_w=16.0, thumb_floor=21.0)
R=P['R']; s=math.tan(math.radians(P['slope_deg'])); t=P['t']
yb=lambda x: P['base']+P['tb']+x*s                 # bottom shelf top
yt=lambda x: P['topb']+(P['xc']-x)*s               # top shelf top
xc=P['xc']
U=(xc, P['topb']-P['tt']/2)                        # back cap centre
Ri=U[1]-yb(xc); Ro=Ri+t                            # back guide radii
C=(P['lip_x'], yb(P['lip_x'])+P['lip_r'])          # cradle centre
a_lip=math.degrees(math.atan2(-(P['lip_r']-P['lip_h']), -math.sqrt(P['lip_r']**2-(P['lip_r']-P['lip_h'])**2)))%360
Hw=P['Hw']

def arc(c,r,a0,a1,step=3.0):
    n=max(2,int(abs(a1-a0)/step)+1)
    return [(c[0]+r*math.cos(math.radians(a0+(a1-a0)*i/(n-1))), c[1]+r*math.sin(math.radians(a0+(a1-a0)*i/(n-1)))) for i in range(n)]

def annulus(c,r0,r1,a0,a1,step=3.0):
    return Polygon(arc(c,r1,a0,a1,step)+arc(c,r0,a1,a0,step))

def cap(c,r,a0,a1):  # small round end cap
    return Polygon(arc(c,r,a0,a1,30.0))

# members
x0=P['lip_x']-0.6; x1=xc+0.6
bottom=Polygon([(x0,yb(x0)),(x1,yb(x1)),(x1,yb(x1)-P['tb']),(x0,yb(x0)-P['tb'])]).intersection(Polygon(arc(C,P['lip_r'],180,360,1.0)+[(400,-50),(-50,-50)]).union(box(C[0],-50,400,200))).difference(Polygon(arc(U,Ri,-90,90,1.0)).difference(box(0,-50,xc,300)))
lip=annulus(C,P['lip_r'],P['lip_r']+t,a_lip,270.0)
lipend=(C[0]+(P['lip_r']+t/2)*math.cos(math.radians(a_lip)), C[1]+(P['lip_r']+t/2)*math.sin(math.radians(a_lip)))
lip=unary_union([lip, LineString([lipend,lipend]).buffer(t/2, quad_segs=3)])
th_top=math.degrees(math.asin((Hw-U[1])/Ro))+6
guide=annulus(U,Ri,Ro,-90.0,th_top).intersection(box(0,-10,400,Hw))
top=LineString([(P['x_top_front'],yt(P['x_top_front'])-P['tt']/2),(xc,U[1])]).buffer(P['tt']/2,quad_segs=3)
def underside(x):
    if x<=C[0]: return C[1]-math.sqrt((P['lip_r']+t)**2-(C[0]-x)**2)
    if x<=xc: return yb(x)-P['tb']
    return U[1]-math.sqrt(Ro**2-(x-xc)**2)
feet=[Polygon([(a,0),(b,0),(b,underside(b)+1.5),(a,underside(a)+1.5)]) for a,b in P['feet']]
members=unary_union([bottom,lip,guide,top]+feet).buffer(0)
# wall outline
a_out_top=math.degrees(math.asin((Hw-U[1])/Ro))
members=members.simplify(0.02)
# outline sits 1 mm inside the members' outer edges, so the union keeps the members' own edges there (no slivers)
# top rail (issues #1 and #3): along the top shelf the wall stops at the guide rib's top edge, half a rib
# above the top-row cans' centre line, so the rail and the rib are one piece and the rail follows the
# shelf's slope. Behind the shelf it rises to the back curve, which still stops at Hw.
rail_top=lambda x: yt(x)+R+P['rib_w']/2
outline=(arc(C,P['lip_r']+t-1,a_lip+2,270.0)+[(xc,yb(xc)-P['tb']+1)]+arc(U,Ro-1,-90.0,a_out_top)
         +[(xc,rail_top(xc)),(P['wall_front_top_x'],rail_top(P['wall_front_top_x']))])
wall=unary_union([Polygon(outline),members]).buffer(0)
# guide ribs (issue #1): a band along the can-centre path on each wall, rib_t proud of the wall's inner
# face and as deep as the wall plus rib, so it bars across the windows (the windows stay as they were).
# A can end only touches the walls at its rim; the ribs meet the rim at its front and back, keep it
# off the window edges and hold the can square (yaw at most ~1.7 deg for a 122.7 mm can).
def rib_path():
    pts=[(x, yt(x)+R) for x in [i*0.5 for i in range(0, int(xc*2)+1)]]            # top row, front to back
    for i in range(1,181):                                                         # back turn, top to bottom
        a=90-i; f=min(1.0,(90-a)/45.0)
        r=(R+P['tt']/2)+f*((Ri-R)-(R+P['tt']/2))                                    # leaves the shelf end cap, then rides the guide
        pts.append((U[0]+r*math.cos(math.radians(a)), U[1]+r*math.sin(math.radians(a))))
    pts+=[(x, yb(x)+R) for x in [xc-i*0.5 for i in range(1, int(xc*2)+1)]]         # bottom row, back to front
    return LineString(pts)
ribs=rib_path().buffer(P['rib_w']/2, cap_style=1, quad_segs=4).intersection(wall).buffer(0)
ribs=ribs.difference(members.buffer(0.5)).buffer(0)
# windows
inner=wall.buffer(-P['win_margin'],join_style=2).difference(members.buffer(P['win_member_gap'],join_style=2))
webs=unary_union([box(x,-10,x+P['web'],300) for x in [P['web_pitch']*k for k in range(1,6)]])
pieces=inner.difference(webs)
pieces=[g for g in getattr(pieces,'geoms',[pieces])]
r=P['win_round']
wins=[]
for g in pieces:
    g2=g.buffer(-r,join_style=1,quad_segs=3).buffer(r,join_style=1,quad_segs=3)
    for h in getattr(g2,'geoms',[g2]):
        if h.area>400: wins.append(h.simplify(0.05))
wall_w=wall.difference(unary_union(wins))
tongue=members.buffer(-P['clear'],join_style=2).simplify(0.02)
def rings(poly):
    out=[]
    for g in getattr(poly,'geoms',[poly]):
        out.append([list(c) for c in g.exterior.coords[:-1]])
        for i in g.interiors: out.append([list(c) for c in i.coords[:-1]])
    return out
ribs=ribs.simplify(0.02)
info=dict(Ri=Ri,Ro=Ro,U=U,C=C,a_lip=a_lip,
          wall_area=wall_w.area, members_area=members.area, tongue_area=tongue.area, rib_area=ribs.area, rib_over_windows=ribs.intersection(unary_union(wins)).area,
          wall_bounds=wall_w.bounds, windows=len(wins),
          npts={k:sum(len(r) for r in rings(v)) for k,v in dict(wall=wall_w,members=members,tongue=tongue,ribs=ribs).items()})
json.dump(dict(P=P,info=info,wall=rings(wall_w),members=rings(members),tongue=rings(tongue),ribs=rings(ribs)),open('profiles.json','w'))
print(json.dumps(info,indent=1))
# picture for a look
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(12,6.5))
for poly,col in [(wall_w,'#cfe0f5'),(members,'tab:blue'),(ribs,'tab:orange')]:
    for g in getattr(poly,'geoms',[poly]):
        ax.fill(*g.exterior.xy,color=col)
        for i in g.interiors: ax.fill(*i.xy,color='white')
ax.set_aspect('equal'); plt.savefig('profile_check.png',dpi=110)
