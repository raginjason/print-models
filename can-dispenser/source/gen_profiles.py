"""Cross-section profiles for the one-lane can dispenser (v7, flat-pack), side view.
x = depth from the front (0) to the back, z = height. Units mm.

v7 prints every part flat (issue #4): each side wall lies on its outer face, with
rails that stand `rail` mm in from the wall and carry the can ends. The cans roll on
the rails, so no surface spans the whole lane. Five cross pieces (a front and a back foot,
a hook bar between them, one tie behind the back curve and one between the two rows of cans) hold the walls
127 mm apart.

Issue #18: every joint is keyed, so each tie fits only its own socket and only one way
up. The front foot's stub ends in a centre tongue and the back foot's in two prongs, in
closed pockets; the back tie's tenon is an inverted T (8 wide at the bottom) and the
front tie's a wide, low base under a 6 mm stem, so neither goes into the other's
mortise or in upside down. The hook bar (issue #19) has a short plain stub: the feet's
stubs are too long for its pocket, and it is too wide for their keys. Each cross piece
and its sockets carry the same number (1 to 5, front to back).

Writes profiles.json: polygons for the wall (outline, windows, stubs for the feet,
lug with the back tie's mortise) and the rails, plus the tie sizes."""
import math, json
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

P = dict(R=33.0, slope_deg=2.0, base=6.0, tb=3.0, tt=3.0, xc=199.0, topb=90.0,
         lip_r=40.0, lip_h=25.0, lip_x=41.0, t=3.0, Hw=128.0, x_top_front=48.0,
         wall_front_top_x=25.0, feet=[(8,18),(138.6,144.6),(241,251)],   # wall stubs of the front foot, hook bar and back foot (x0, x1)
         win_margin=6.0, win_member_gap=7.0, web=7.0, web_pitch=55.0, win_round=5.0,
         clear=0.2, rib_w=6.0, rib_t=1.2,             # clear: per side on glued joints (AGENTS.md rule 8)
         bed_ch=0.6,                              # 45 degree chamfer on every edge on the bed (AGENTS.md rule 9)
         grab_w=100.0,                            # issue #2: V notch at the top shelf's front, this wide at the front
         # issue #19: slow the can at the back. A round back turns the whole drop into forward speed; here the can
         # lands in a corner (its radius is under the can's, so the can meets both faces at once) and loses about half
         facet=40.0, pocket=3.0, pocket_x=212.0, corner_r=10.0, back_t=5.0,   # facet: degrees off vertical; pocket: depth below
                                                  # the shelf at its foot, front edge at pocket_x; back_t: rail thickness where the can lands.
                                                  # A pocket deeper than 3 mm can stall a can
         # issue #19: tabs under the hook bar drop between the fridge shelf's long wires, behind its cross-wire.
         # The bar's front face (its stub less the pocket's end wall and clearance, x = 136) meets the wire
         wire_pitch=16.8, tab_pitches=6, tab_w=8.0, tab_drop=10.0,   # tabs are tab_pitches wires apart
         # v7 flat-pack
         wall_t=3.0, lane=127.0, rail=20.0,       # rail = how far each rail reaches in from its wall: past the can's
                                                  # top shoulder (about 16 mm long), so cans roll on their body
         tie_gap=0.3,                             # gap between a foot tie's top and the rail above it
         slot_max=8.0, slot_floor=3.5, cheek=3.0, # foot tie: slot depth (max), material under the slot, outer cheek
         key_shallow=4.0,                         # issue #18: foot stub's full-length depth; its key goes down to the slot depth
         tongue_w=4.0, prong_w=3.0, tie_end=2.4,  # front foot: centre tongue; back foot: a prong at each end; pocket end walls
         btie_t=8.0, btie_h=10.0,                 # back tie: thickness (x), height (z)
         bten=((8.0,3.6),(4.0,3.4)),              # back tie tenon, bottom up: (width in x, height) of base and stem (inverted T)
         ften=((8.0,2.0),(6.0,3.0)),              # front tie tenon, bottom up: a low 8 mm base under a 6 mm stem
         label_h=6.0, label_d=1.0, label_stroke=1.2,  # numbers on ties and sockets: height, deboss depth (AGENTS.md rule 6), stroke width
         btie_top_gap=3.0, btie_clear=0.8, lug_margin=4.0, fpad_margin=5.0, lug_label=9.0,   # lug_label: room under the back mortise for its number
         label_pads=((20.0,28.0,6.0),(141.6,22.0,6.0)),   # solid discs (x, z, r) in the windows above the front foot and the hook bar, for their numbers
         tie_mid_h=8.0, relief_wall=3.0,          # foot ties taller than tie_mid_h+4 are cut down to this, all but relief_wall inside each pocket
         front_tie=(100.0,108.0,82.0,89.0))       # tie between the two rows of cans: x0, x1, z0, z1; tenons through both walls
R=P['R']; s=math.tan(math.radians(P['slope_deg'])); t=P['t']
yb=lambda x: P['base']+P['tb']+x*s                 # bottom shelf top (rolling surface)
yt=lambda x: P['topb']+(P['xc']-x)*s               # top shelf top
xc=P['xc']
U=(xc, P['topb']-P['tt']/2)                        # back curve centre
Ri=U[1]-yb(xc); Ro=Ri+t                            # back guide radii
C=(P['lip_x'], yb(P['lip_x'])+P['lip_r'])          # cradle centre
# back guide below the curve's centre (issue #19): floor, pocket, facet, upright back, all but the pocket
# tangent to the circle Ri, so the channel past the top shelf's end stays as wide as the round one was
def meet(l1,l2):
    (a,b,e),(c_,d,g)=l1[:3],l2[:3]; q=a*d-b*c_
    return ((e*d-b*g)/q,(a*g-e*c_)/q)
def mitre(pts,ds):                                 # polyline with each side moved its d to the right (outwards, going back and up)
    L=[]
    for (x0_,z0_),(x1_,z1_),d in zip(pts[:-1],pts[1:],ds):
        h=math.hypot(x1_-x0_,z1_-z0_); n=((z1_-z0_)/h,-(x1_-x0_)/h); L.append((n[0],n[1],n[0]*x0_+n[1]*z0_+d,d))
    end=lambda l,p: (p[0]+l[3]*l[0],p[1]+l[3]*l[1])
    return [end(L[0],pts[0])]+[meet(a,b) for a,b in zip(L[:-1],L[1:])]+[end(L[-1],pts[-1])]
def rounded(a,v,b,r):                              # the corner at v between a and b, as an arc of radius r
    u=[((p[0]-v[0])/math.dist(p,v),(p[1]-v[1])/math.dist(p,v)) for p in (a,b)]
    half=math.acos(u[0][0]*u[1][0]+u[0][1]*u[1][1])/2; m=(u[0][0]+u[1][0],u[0][1]+u[1][1]); k=r/math.sin(half)/math.hypot(*m)
    o=(v[0]+m[0]*k,v[1]+m[1]*k); T=[(v[0]+w_[0]*r/math.tan(half),v[1]+w_[1]*r/math.tan(half)) for w_ in u]
    a0,a1=[math.degrees(math.atan2(q[1]-o[1],q[0]-o[0])) for q in T]
    return arc(o,r,a0,a0+(a1-a0+180)%360-180,6.0)
fn=(math.cos(math.radians(P['facet'])),-math.sin(math.radians(P['facet'])))
zp=yb(P['pocket_x'])-P['pocket']
fl=(fn[0],fn[1],fn[0]*U[0]+fn[1]*U[1]+Ri)
back=[(xc,yb(xc)),(P['pocket_x'],yb(P['pocket_x'])),meet((0,1,zp),fl),meet((1,0,U[0]+Ri),fl),(U[0]+Ri,U[1])]
a_lip=math.degrees(math.atan2(-(P['lip_r']-P['lip_h']), -math.sqrt(P['lip_r']**2-(P['lip_r']-P['lip_h'])**2)))%360
Hw=P['Hw']; c=P['clear']

def arc(c0,r,a0,a1,step=3.0):
    n=max(2,int(abs(a1-a0)/step)+1)
    return [(c0[0]+r*math.cos(math.radians(a0+(a1-a0)*i/(n-1))), c0[1]+r*math.sin(math.radians(a0+(a1-a0)*i/(n-1)))) for i in range(n)]

def annulus(c0,r0,r1,a0,a1,step=3.0):
    return Polygon(arc(c0,r1,a0,a1,step)+arc(c0,r0,a1,a0,step))

back_in=back[:2]+rounded(back[1],back[2],back[3],P['corner_r'])+rounded(back[2],back[3],back[4],P['corner_r'])+back[4:]
back_d=[t,P['back_t'],P['back_t'],t]               # floor, pocket, facet, upright back
back_out=mitre(back,back_d)

# rails (the rolling surfaces: bottom shelf, front lip, back curve, top shelf)
x0=P['lip_x']-0.6; x1=xc+0.6
bottom=Polygon([(x0,yb(x0)),(x1,yb(x1)),(x1,yb(x1)-P['tb']),(x0,yb(x0)-P['tb'])]).intersection(Polygon(arc(C,P['lip_r'],180,360,1.0)+[(400,-50),(-50,-50)]).union(box(C[0],-50,400,200))).difference(Polygon(arc(U,Ri,-90,90,1.0)).difference(box(0,-50,xc,300)))
lip=annulus(C,P['lip_r'],P['lip_r']+t,a_lip,270.0)
lipend=(C[0]+(P['lip_r']+t/2)*math.cos(math.radians(a_lip)), C[1]+(P['lip_r']+t/2)*math.sin(math.radians(a_lip)))
lip=unary_union([lip, LineString([lipend,lipend]).buffer(t/2, quad_segs=3)])
th_top=math.degrees(math.asin((Hw-U[1])/Ro))+6
guide=unary_union([Polygon(back_in+back_out[::-1]), annulus(U,Ri,Ro,-0.2,th_top)]).intersection(box(0,-10,400,Hw))
top=LineString([(P['x_top_front'],yt(P['x_top_front'])-P['tt']/2),(xc,U[1])]).buffer(P['tt']/2,quad_segs=3)
def underside(x):
    if x<=C[0]: return C[1]-math.sqrt((P['lip_r']+t)**2-(C[0]-x)**2)
    if x<=xc: return yb(x)-P['tb']
    for (xa,za),(xb,zb) in zip(back_out[:-1],back_out[1:]):
        if xa<=x<=xb and xb>xa: return za+(zb-za)*(x-xa)/(xb-xa)
rails=unary_union([bottom,lip,guide,top]).buffer(0).simplify(0.02)

# foot ties: bars across the lane under the rails, from z=0. Each end has a closed pocket that takes a
# stub of the wall (glued). The stub reaches key_shallow down over its whole length and a key goes on
# down to the slot depth: a centre tongue on the front foot, a prong at each end on the back foot.
# A tongue lands on the back foot's centre ridge and prongs on the front foot's shallow ends, so the
# feet can't be swapped; each is symmetric, so it goes in either way round.
def tee(x0,x1,z0,parts,grow=0.0):
    """A tenon or mortise centred on x0..x1: boxes stacked from z0, each (width, height)."""
    xm=(x0+x1)/2; out=[]; z=z0
    for w_,h_ in parts:
        out.append(box(xm-w_/2-grow, z-grow, xm+w_/2+grow, z+h_+grow)); z+=h_
    return unary_union(out)
def key_boxes(kind,a,b,z_lo,z_hi,grow=0.0):
    """x ranges of the key below the stub's full-length part (grown by `grow` for the pocket)."""
    xm=(a+b)/2
    if kind=='plain': return [box(a-grow, z_lo, b+grow, z_hi)]
    if kind=='tongue': return [box(xm-P['tongue_w']/2-grow, z_lo, xm+P['tongue_w']/2+grow, z_hi)]
    return [box(a-grow, z_lo, a+P['prong_w']+grow, z_hi), box(b-P['prong_w']-grow, z_lo, b+grow, z_hi)]
ties=[]; stubs=[]
for (a,b),kind,num in zip(P['feet'],['tongue','plain','fork'],[1,3,4]):
    e=P['tie_end']+c
    us=min(underside(a-e+(b-a+2*e)*i/40) for i in range(41))       # the tie, end walls included, stays under the rails
    hf=round(us-P['tie_gap'],2)
    d=round(min(P['slot_max'], hf-P['slot_floor']),2); ds=P['key_shallow']
    ties.append(dict(x0=round(a-e,2),x1=round(b+e,2),a=a,b=b,h=hf,slot=d,shallow=ds,kind=kind,num=num))
    stubs.append(unary_union([Polygon([(a,hf-ds),(b,hf-ds),(b,underside(b)+1.5),(a,underside(a)+1.5)])]
                             +key_boxes(kind,a,b,hf-d,hf-ds+0.01)))

# back tie: a bar behind the back curve near the top, with a tenon at each end that goes
# through a mortise in a lug on each wall
bz1=Hw-P['btie_top_gap']; bz0=bz1-P['btie_h']
bx=xc
while math.hypot(bx-U[0], bz0-U[1]) < Ro+P['btie_clear']: bx+=0.05
bx=round(bx+0.05,2)
btie=dict(x0=bx,x1=bx+P['btie_t'],z0=bz0,z1=bz1,ten=P['bten'],num=5)
m=P['lug_margin']
a_lug0=math.degrees(math.atan2(bz0-m-U[1], bx-m-U[0]))-3          # tie the lug into the back curve
a_top_wall=math.degrees(math.asin((Hw-U[1])/Ro))
lug=unary_union([box(bx-m, bz0-m-P['lug_label'], bx+P['btie_t']+m, Hw)]+[LineString(arc(U,Ro-0.5,a_lug0,a_top_wall,1.0)).buffer(0.01)]).convex_hull.intersection(box(0,0,400,Hw))
mortise=tee(bx,bx+P['btie_t'],bz0,P['bten'],c)

# front tie: a bar across the lane between the two rows of cans, with a tenon at each end that goes through
# a mortise in a pad on each wall. With rails only `rail` wide, it holds the upper walls square.
fx0,fx1,fz0,fz1=P['front_tie']
ftie=dict(x0=fx0,x1=fx1,z0=fz0,z1=fz1,ten=P['ften'],num=2)
fm=P['fpad_margin']
fpad=box(fx0-fm,fz0-fm,fx1+fm,fz1+fm)
fmortise=tee(fx0,fx1,fz0,P['ften'],c)

# wall outline (1 mm inside the rails' outer edges, so the union keeps the rails' own edges: no slivers)
# top rail (issues #1 and #3): along the top shelf the wall stops at the guide rib's top edge, half a rib
# above the top-row cans' centre line, so the rail and the rib are one piece and the rail follows the
# shelf's slope. Behind the shelf it rises to the back curve, which still stops at Hw.
rail_top=lambda x: yt(x)+R+P['rib_w']/2
a_out_top=math.degrees(math.asin((Hw-U[1])/Ro))
outline=(arc(C,P['lip_r']+t-1,a_lip+2,270.0)+[(xc,yb(xc)-P['tb']+1)]+mitre(back,[d-1 for d in back_d])[1:]+arc(U,Ro-1,0.0,a_out_top)
         +[(xc,rail_top(xc)),(P['wall_front_top_x'],rail_top(P['wall_front_top_x']))])
lpad=unary_union([LineString([q[:2],q[:2]]).buffer(q[2],quad_segs=8) for q in P['label_pads']])
solid_bits=unary_union([rails]+stubs+[lug,fpad,lpad])
wall=unary_union([Polygon(outline),solid_bits]).buffer(0)
# guide ribs (issue #1): a band along the can-centre path on each wall, rib_t proud of the wall's inner
# face and as deep as the wall plus rib, so it bars across the windows (the windows stay as they were).
# A can end only touches the walls at its rim; the ribs meet the rim at its front and back, keep it
# off the window edges and hold the can square.
def rib_path():
    pts=[(x, yt(x)+R) for x in [i*0.5 for i in range(0, int(xc*2)+1)]]            # top row, front to back
    for i in range(1,91):                                                          # back turn: round to the upright back,
        a=90-i; f=min(1.0,(90-a)/45.0)
        r=(R+P['tt']/2)+f*((Ri-R)-(R+P['tt']/2))                                    # leaves the shelf end cap, then rides the guide
        pts.append((U[0]+r*math.cos(math.radians(a)), U[1]+r*math.sin(math.radians(a))))
    pts+=mitre(back,[-R]*4)[1:-1][::-1]                                             # then along the facet and the pocket
    pts+=[(x, yb(x)+R) for x in [xc-i*0.5 for i in range(1, int(xc*2)+1)]]         # bottom row, back to front
    return LineString(pts)
ribs=rib_path().buffer(P['rib_w']/2, cap_style=1, quad_segs=4).intersection(wall).buffer(0)
ribs=ribs.difference(rails.buffer(0.5)).buffer(0)
# windows
inner=wall.buffer(-P['win_margin'],join_style=2).difference(solid_bits.buffer(P['win_member_gap'],join_style=2))
webs=unary_union([box(x,-10,x+P['web'],300) for x in [P['web_pitch']*k for k in range(1,6)]])
pieces=inner.difference(webs)
pieces=[g for g in getattr(pieces,'geoms',[pieces])]
r=P['win_round']
wins=[]
for g in pieces:
    g2=g.buffer(-r,join_style=1,quad_segs=3).buffer(r,join_style=1,quad_segs=3)
    for h in getattr(g2,'geoms',[g2]):
        if h.area>400: wins.append(h.simplify(0.05))
wall_w=wall.difference(unary_union(wins)).difference(mortise).difference(fmortise).simplify(0.02)
ribs=ribs.simplify(0.02)
# issue #18: where each socket's number goes on the wall's inner face. The plate there must be clear of
# the rails, the guide ribs and the mortises, with room for a label_h digit: the clear spot nearest the socket.
tie_zone=unary_union([box(t['x0']-1,-1,t['x1']+1,t['h']+1.5) for t in ties])      # hidden inside the foot ties
clear_face=wall_w.difference(unary_union([rails,ribs]).buffer(1.0)).difference(unary_union([mortise,fmortise]).buffer(1.5)).difference(tie_zone)
room=clear_face.buffer(-(P['label_h']/2+1.2),join_style=2)
sockets=[(t['num'],((t['a']+t['b'])/2, t['h'])) for t in ties]+[(2,((fx0+fx1)/2,(fz0+fz1)/2)),(5,((bx+bx+P['btie_t'])/2,(bz0+bz1)/2))]
from shapely.geometry import Point
from shapely.ops import nearest_points
labels=[]
for num,(sx,sz) in sorted(sockets):
    q=nearest_points(room, Point(sx,sz))[0]
    labels.append(dict(num=num, x=round(q.x,2), z=round(q.y,2), dist=round(q.distance(Point(sx,sz)),1)))
# bed face of each wall (it prints on its outer face): the plate plus the ribs where they cross the windows.
# bed_in is that face inset by bed_ch; a 45 degree taper from it back out to the bed face makes the chamfer.
bed=unary_union([wall_w,ribs]).buffer(0)
bed_in=bed.buffer(-P['bed_ch'],join_style=2,mitre_limit=20).simplify(0.02)

def rings(poly):
    out=[]
    for g in getattr(poly,'geoms',[poly]):
        out.append([list(c) for c in g.exterior.coords[:-1]])
        for i in g.interiors: out.append([list(c) for c in i.coords[:-1]])
    return out
info=dict(Ri=Ri,Ro=Ro,U=U,C=C,a_lip=a_lip,
          wall_area=wall_w.area, rails_area=rails.area, rib_area=ribs.area, rib_over_windows=ribs.intersection(unary_union(wins)).area,
          wall_bounds=wall_w.bounds, windows=len(wins), ties=ties, back_tie=btie, front_tie=ftie, labels=labels,
          wall_parts=len(getattr(wall_w,'geoms',[wall_w])), bed_perim=bed.length, bed_area=bed.area, bed_in_area=bed_in.area,
          bed_in_parts=len(getattr(bed_in,'geoms',[bed_in])), bed_rings=len(rings(bed)), bed_in_rings=len(rings(bed_in)),
          npts={k:sum(len(r) for r in rings(v)) for k,v in dict(wall=wall_w,rails=rails,ribs=ribs).items()})
json.dump(dict(P=P,info=info,wall=rings(wall_w),rails=rings(rails),ribs=rings(ribs),bed=rings(bed),bed_in=rings(bed_in)),open('profiles.json','w'))
print(json.dumps(info,indent=1))
# picture for a look
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(12,6.5))
for poly,col in [(wall_w,'#cfe0f5'),(rails,'tab:blue'),(ribs,'tab:green')]:
    for g in getattr(poly,'geoms',[poly]):
        ax.fill(*g.exterior.xy,color=col)
        for i in g.interiors: ax.fill(*i.xy,color='white')
for tdef in ties:
    ax.add_patch(plt.Rectangle((tdef['x0'],0),tdef['x1']-tdef['x0'],tdef['h'],color='tab:orange',alpha=.8))
ax.add_patch(plt.Rectangle((btie['x0'],btie['z0']),P['btie_t'],P['btie_h'],color='tab:orange',alpha=.8))
for l in labels: ax.text(l['x'],l['z'],str(l['num']),ha='center',va='center',color='red',fontsize=12)
ax.set_aspect('equal'); plt.savefig('profile_check.png',dpi=110)
