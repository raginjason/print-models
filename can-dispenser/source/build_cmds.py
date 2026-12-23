"""SolidCraft commands for the v7 flat-pack can dispenser, from profiles.json.
Bodies: LeftWall, RightWall (each a wall plate with rails and a guide rib), FrontFoot, HookBar, BackFoot, BackTie, FrontTie.
Issue #18: the joints are keyed (shapes from gen_profiles.py) and each tie and its sockets carry a debossed number.
y = across the lane: left wall 0..wall, lane wall..wall+lane, right wall after it.
Writes batch_full.json (the design), run_local.json (the design plus checks) and export.json
(print faces and the files in print/ and cad/, run on the saved design)."""
import json, math
d=json.load(open('profiles.json'))
P=d['P']; info=d['info']
def r2(v): return round(v,3)
def sk(name, rings):
    cmds=[{"command":"sketch.create","params":{"plane":"XZ","name":name}}]
    n=0
    for r in rings:
        pts=[]
        for x,z in r:                        # points that round to the same 0.01 mm would make a zero-length line
            q=[round(x,2),round(-z,2)]
            if not pts or q!=pts[-1]: pts.append(q)
        if len(pts)>1 and pts[0]==pts[-1]: pts.pop()
        cmds.append({"command":"sketch.line","params":{"points":pts,"closed":True}})
        n+=len(pts)
    cmds.append({"command":"sketch.constraint.fix","params":{"entities":[f"l{i}" for i in range(1,n+1)],"fixed":True}})
    cmds.append({"command":"sketch.finish","params":{}})
    return cmds
w=P['wall_t']; L=P['lane']; c=P['clear']; ch=P['cheek']
c_=[{"command":"parameters.add","params":{"name":"wall","expression":f"{w} mm"}},
    {"command":"parameters.add","params":{"name":"lane","expression":f"{L} mm"}},
    {"command":"parameters.add","params":{"name":"rail","expression":f"{P['rail']} mm"}},
    {"command":"parameters.add","params":{"name":"rib","expression":f"{P['rib_t']} mm"}},
    {"command":"parameters.add","params":{"name":"bed_ch","expression":f"{P['bed_ch']} mm"}}]
c_+=sk("WallSketch",d['wall'])
c_+=sk("RailsSketch",d['rails'])
# each wall prints on its outer face, so the plate starts bed_ch in from that face; the first bed_ch is a
# 45 degree taper between the bed face inset by bed_ch and the full bed face (a chamfer on every bed edge)
c_+=[{"command":"solid.extrude","params":{"sketch":"WallSketch","start_offset":"bed_ch","distance":"wall - bed_ch","operation":"new","name":"LeftWallPlate","body_name":"LeftWall"}},
     {"command":"solid.extrude","params":{"sketch":"RailsSketch","start_offset":"wall","distance":"rail","operation":"join","targets":["LeftWall"],"name":"LeftRails"}},
     {"command":"solid.extrude","params":{"sketch":"WallSketch","start_offset":"wall + lane","distance":"wall - bed_ch","operation":"new","name":"RightWallPlate","body_name":"RightWall"}},
     {"command":"solid.extrude","params":{"sketch":"RailsSketch","start_offset":"wall + lane - rail","distance":"rail","operation":"join","targets":["RightWall"],"name":"RightRails"}}]
# guide ribs (issue #1): one band on each wall along the can-centre path, wall + rib deep, so it crosses the windows
c_+=sk("RibSketch",d['ribs'])
c_+=[{"command":"solid.extrude","params":{"sketch":"RibSketch","start_offset":"bed_ch","distance":"wall + rib - bed_ch","operation":"join","targets":["LeftWall"],"name":"LeftGuideRib"}},
     {"command":"solid.extrude","params":{"sketch":"RibSketch","start_offset":"wall + lane - rib","distance":"rib + wall - bed_ch","operation":"join","targets":["RightWall"],"name":"RightGuideRib"}}]
# bed chamfer (AGENTS.md rule 9)
c_+=sk("BedInSketch",d['bed_in'])
c_+=[{"command":"solid.extrude","params":{"sketch":"BedInSketch","distance":"bed_ch","taper":"45 deg","operation":"join","targets":["LeftWall"],"name":"LeftBedChamfer"}}]
c_+=sk("BedSketch",d['bed'])
c_+=[{"command":"solid.extrude","params":{"sketch":"BedSketch","start_offset":"2*wall + lane - bed_ch","distance":"bed_ch","taper":"-45 deg","operation":"join","targets":["RightWall"],"name":"RightBedChamfer"}}]
# easier to grab (issue #2): a V notch at the front of the top shelf, grab_w wide at the shelf's front and
# closing at 45 degrees, so a hand fits over the front can. It trims the front of each top rail; the rest of
# the V is the open middle of the lane. Seen in print (each wall on its outer face) the cut leans away from
# the bed, so it needs no support. The thumb notch in the lip from #2 has nothing to cut here: the lip is
# only on the rails, and the middle of the lane is already open below it.
yc=w+L/2; gx=P['x_top_front']-3; h=P['grab_w']/2
gpts=[(20,yc-h),(gx,yc-h),(gx+h,yc),(gx,yc+h),(20,yc+h)]
c_+=[{"command":"sketch.create","params":{"plane":"XY","offset":"80 mm","name":"GrabSketch"}},
     {"command":"sketch.line","params":{"points":[[r2(a),r2(b)] for a,b in gpts],"closed":True}},
     {"command":"sketch.constraint.fix","params":{"entities":[f"l{i}" for i in range(1,len(gpts)+1)],"fixed":True}},
     {"command":"sketch.finish","params":{}},
     {"command":"solid.extrude","params":{"sketch":"GrabSketch","distance":25,"operation":"cut","targets":["LeftWall","RightWall"],"name":"GrabNotch"}}]
# foot ties: bar from z=0 under the rails, a closed pocket at each end for the wall's keyed stub (issue #18)
Wtot=2*w+L
FEET={'tongue':'FrontFoot','plain':'HookBar','fork':'BackFoot'}
for t in info['ties']:
    a,b,x0,x1,h,sd,ss=t['a'],t['b'],t['x0'],t['x1'],t['h'],t['slot'],t['shallow']
    nm=FEET[t['kind']]
    c_+=[{"command":"solid.box","params":{"length":r2(x1-x0),"width":r2(Wtot+2*(ch+c)),"height":r2(h),"corner":[x0,r2(-ch-c),0],"operation":"new","body_name":nm,"name":nm}}]
    if t['kind']=='tongue':
        xm=(a+b)/2; tw=P['tongue_w']
        deep=[(xm-tw/2-c, xm+tw/2+c)]
    elif t['kind']=='plain': deep=[(a-c, b+c)]
    else:
        pw=P['prong_w']; deep=[(a-c, a+pw+c), (b-pw-c, b+c)]
    for side,y0 in [('L',-c),('R',w+L-c)]:
        c_+=[{"command":"solid.box","params":{"length":r2(b-a+2*c),"width":r2(w+2*c),"height":r2(ss+1),"corner":[r2(a-c),r2(y0),r2(h-ss)],"operation":"cut","targets":[nm],"name":f"{nm}Pocket{side}"}}]
        for k,(d0,d1) in enumerate(deep,1):
            c_+=[{"command":"solid.box","params":{"length":r2(d1-d0),"width":r2(w+2*c),"height":r2(sd-ss+0.5),"corner":[r2(d0),r2(y0),r2(h-sd)],"operation":"cut","targets":[nm],"name":f"{nm}Key{side}{k}"}}]
    if h>P['tie_mid_h']+4:   # lower everything but the pocket walls to tie_mid_h, to save plastic (the rails rest on the walls, not on the tie)
        y0=w+c+P['relief_wall']; y1=w+L-c-P['relief_wall']
        c_+=[{"command":"solid.box","params":{"length":r2(x1-x0+2),"width":r2(y1-y0),"height":r2(h-P['tie_mid_h']+1),"corner":[x0-1,r2(y0),P['tie_mid_h']],"operation":"cut","targets":[nm],"name":nm+"Relief"}}]
# hook tabs (issue #19): two tabs under the hook bar drop between the fridge shelf's long wires, behind its
# cross-wire. The bar prints on its back face, so the tabs need no support and bend along the layers; the
# pocket roofs are then bridges as wide as the wall is thick.
HB=[t for t in info['ties'] if t['kind']=='plain'][0]; hx0,hx1,hh=HB['x0'],HB['x1'],HB['h']; hm=(hx0+hx1)/2
tab=P['tab_w']; dr=P['tab_drop']; tabs=[w+L/2+k*P['wire_pitch']*P['tab_pitches']/2 for k in (-1,1)]
c_+=[{"command":"parameters.add","params":{"name":"tab_drop","expression":f"{dr} mm"}}]
for y,sd in zip(tabs,'LR'):
    c_+=[{"command":"solid.box","params":{"length":r2(hx1-hx0),"width":tab,"height":"tab_drop","corner":[hx0,r2(y-tab/2),"-tab_drop"],"operation":"join","targets":["HookBar"],"name":"HookTab"+sd}}]
c_+=[{"command":"solid.fillet","params":{"body":"HookBar","radius":2,"name":"HookRoots","edges":[[r2(hm),r2(y+k*tab/2),0] for y in tabs for k in (-1,1)]}},
     {"command":"solid.chamfer","params":{"body":"HookBar","distance":2,"name":"HookLeadIn","edges":[[r2(hm),r2(y+k*tab/2),-dr] for y in tabs for k in (-1,1)]}}]
# back and front ties: bar between the walls with a keyed tenon (stacked boxes, bottom up) through each wall
def tenon(body, x0, x1, z0, parts):
    out=[]; z=z0; xm=(x0+x1)/2
    for k,(tw,th) in enumerate(parts,1):
        for side,y0 in [('L',0),('R',w+L)]:
            out.append({"command":"solid.box","params":{"length":r2(tw),"width":w,"height":r2(th),"corner":[r2(xm-tw/2),r2(y0),r2(z)],"operation":"join","targets":[body],"name":f"{body}Tenon{side}{k}"}})
        z+=th
    return out
bt=info['back_tie']
bx0,bx1,bz0,bz1=bt['x0'],bt['x1'],bt['z0'],bt['z1']
c_+=[{"command":"solid.box","params":{"length":r2(bx1-bx0),"width":L,"height":r2(bz1-bz0),"corner":[bx0,w,bz0],"operation":"new","body_name":"BackTie","name":"BackTie"}}]
c_+=tenon("BackTie",bx0,bx1,bz0,bt['ten'])
ft=info['front_tie']
c_+=[{"command":"solid.box","params":{"length":r2(ft['x1']-ft['x0']),"width":L,"height":r2(ft['z1']-ft['z0']),"corner":[ft['x0'],w,ft['z0']],"operation":"new","body_name":"FrontTie","name":"FrontTie"}}]
c_+=tenon("FrontTie",ft['x0'],ft['x1'],ft['z0'],ft['ten'])
# bed chamfer on the ties (AGENTS.md rule 9): the four edges of the face each tie prints on
def bed_edges(body,x0,x1,y0,y1,z):
    xm=r2((x0+x1)/2); ym=r2((y0+y1)/2)
    return [{"command":"solid.chamfer","params":{"body":body,"distance":"bed_ch","name":body+"BedChamfer",
             "edges":[[xm,r2(y0),r2(z)],[xm,r2(y1),r2(z)],[r2(x0),ym,r2(z)],[r2(x1),ym,r2(z)]]}}]
for t in info['ties']:
    if t['kind']!='plain': c_+=bed_edges(FEET[t['kind']],t['x0'],t['x1'],-ch-c,Wtot+ch+c,0)
# the hook bar prints on its back face: chamfer that face's outline, tabs included
q=2*(1-math.sqrt(0.5)); hy=[-ch-c,Wtot+ch+c]
pk=[[hy[0],hh/2],[hy[1],hh/2],[w+L/2,0],[w+L/2,hh],[(hy[0]+tabs[0]-tab/2-2)/2,0],[(hy[1]+tabs[1]+tab/2+2)/2,0]]
for y in tabs:
    pk+=[[y,-dr]]
    for k in (-1,1): pk+=[[y+k*tab/2,-dr/2],[y+k*(tab/2-1),-dr+1],[y+k*(tab/2+q),-q]]
pk+=[[y,hh] for y in (-c-ch/2,Wtot+c+ch/2)]      # top edge outside the pockets
c_+=[{"command":"solid.chamfer","params":{"body":"HookBar","distance":"bed_ch","name":"HookBarBedChamfer","edges":[[hx1,r2(a),r2(b)] for a,b in pk]}}]
c_+=bed_edges("BackTie",bx0,bx1,0,Wtot,bz0)
c_+=bed_edges("FrontTie",ft['x0'],ft['x1'],0,Wtot,ft['z0'])
# numbers (issue #18): each tie and its socket on both walls carry the same number, 1 to 5 from the front.
# Debossed label_d deep: into each wall's inner face next to the socket (reading from inside the lane) and
# into the face of each tie that faces up when it prints, reading along the tie.
# The digits are drawn here as strokes label_stroke wide (the built-in font's strokes are too thin to deboss
# cleanly), so the build needs no installed font.
from shapely.geometry import LineString as _LS
from shapely.ops import unary_union as _uu
from shapely import affinity as _aff
lh=P['label_h']; ld=P['label_d']; st=P['label_stroke']
STROKES={1:[[(-1.0,1.3),(0.2,2.4),(0.2,-2.4)],[(-1.2,-2.4),(1.4,-2.4)]],
         2:[[(-1.5,1.4),(-1.0,2.2),(0,2.4),(1.0,2.2),(1.5,1.4),(1.4,0.6),(-1.6,-2.4),(1.6,-2.4)]],
         3:[[(-1.5,1.9),(-0.8,2.4),(0.8,2.4),(1.5,1.8),(1.5,0.8),(0.7,0.1),(-0.3,0.1)],
            [(0.7,0.1),(1.6,-0.7),(1.6,-1.8),(0.9,-2.4),(-0.9,-2.4),(-1.6,-1.9)]],
         4:[[(-1.4,2.4),(-1.4,-0.6),(1.7,-0.6)],[(0.9,1.3),(0.9,-2.4)]],
         5:[[(1.4,2.4),(-1.3,2.4),(-1.4,0.4),(0.5,0.5),(1.4,0.0),(1.6,-1.0),(1.1,-2.0),(0,-2.4),(-1.5,-2.1)]]}   # open top: no island in the groove
def glyph(num, at, angle):
    """Rings of digit `num` (strokes scaled so the digit is lh tall overall), turned by angle about its centre, centred at `at`."""
    k=(lh-st)/4.8
    g=_uu([_LS([(x*k,y*k) for x,y in path]).buffer(st/2,quad_segs=4,join_style=1) for path in STROKES[num]]).simplify(0.02)
    g=_aff.rotate(g,angle,origin=(0,0)); g=_aff.translate(g,at[0],at[1])
    rs=[]
    for q in getattr(g,'geoms',[g]):
        rs.append(list(q.exterior.coords)[:-1]); rs+=[list(i.coords)[:-1] for i in q.interiors]
    return rs
def label(name, plane, at, angle, target, num):
    cmds=[{"command":"sketch.create","params":{"plane":plane,"name":name+"Sketch"}}]
    n=0
    for r in glyph(num, at, angle):
        cmds.append({"command":"sketch.line","params":{"points":[[r2(a),r2(b)] for a,b in r],"closed":True}}); n+=len(r)
    cmds+=[{"command":"sketch.constraint.fix","params":{"entities":[f"l{i}" for i in range(1,n+1)],"fixed":True}},
           {"command":"sketch.finish","params":{}},
           {"command":"solid.extrude","params":{"sketch":name+"Sketch","distance":ld,"operation":"cut","targets":[target],"name":name}}]
    return cmds
for l in info['labels']:
    n,lx,lz=l['num'],l['x'],l['z']
    c_+=label(f"LeftLabel{n}",{"origin":[0,r2(w-ld),0],"x_dir":[-1,0,0],"y_dir":[0,0,1]},(-lx,lz),0,"LeftWall",n)
    c_+=label(f"RightLabel{n}",{"origin":[0,r2(w+L+ld),0],"x_dir":[1,0,0],"y_dir":[0,0,1]},(lx,lz),0,"RightWall",n)
yc=w+L/2
for t in info['ties']:
    nm=FEET[t['kind']]; top=P['tie_mid_h'] if t['h']>P['tie_mid_h']+4 else t['h']
    if t['kind']=='plain':   # its front face is the one that prints facing up
        c_+=label(nm+"Label",{"origin":[r2(hx0+ld),0,0],"x_dir":[0,-1,0],"y_dir":[0,0,1]},(-yc,hh/2),0,nm,t['num'])
        continue
    c_+=label(nm+"Label",{"origin":[0,0,r2(top-ld)],"x_dir":[1,0,0],"y_dir":[0,1,0]},((t['x0']+t['x1'])/2,yc),90,nm,t['num'])
c_+=label("BackTieLabel",{"origin":[0,0,r2(bz1-ld)],"x_dir":[1,0,0],"y_dir":[0,1,0]},((bx0+bx1)/2,yc),90,"BackTie",bt['num'])
c_+=label("FrontTieLabel",{"origin":[0,0,r2(ft['z1']-ld)],"x_dir":[1,0,0],"y_dir":[0,1,0]},((ft['x0']+ft['x1'])/2,yc),90,"FrontTie",ft['num'])
json.dump({"commands":c_},open('batch_full.json','w'),separators=(',',':'))
# expected volumes (mm3)
rail=P['rail']
# rib volume added = rib area * rib + the rib's area that lies over windows * wall
v_wall=info['wall_area']*w-info['bed_perim']*P['bed_ch']**2/2+info['rails_area']*rail+info['rib_area']*P['rib_t']+info['rib_over_windows']*w
v_ties=sum((t['x1']-t['x0'])*t['h']*(Wtot+2*(ch+c)) for t in info['ties'])   # rough: the solid bars, before pockets and relief
v_bt=(bx1-bx0)*(bz1-bz0)*L+2*w*sum(a*b for a,b in bt['ten'])
v_ft=(ft['x1']-ft['x0'])*(ft['z1']-ft['z0'])*L+2*w*sum(a*b for a,b in ft['ten'])
print(json.dumps(dict(n=len(c_),bytes=len(json.dumps(c_,separators=(',',':'))),v_wall=round(v_wall,1),v_ties=round(v_ties,1),v_back=round(v_bt,1),v_front=round(v_ft,1),total=round(2*v_wall+v_ties+v_bt+v_ft,1))))

# run_local.json: the build plus the checks (measure, interference, thickness) and the print faces
chk=[{"command":"inspect.measure","params":{}},
     {"command":"inspect.interference","params":{}},
     {"command":"inspect.thickness","params":{"min":2.5}},
     {"command":"body.print_face","params":{"body":"LeftWall","point":[150,0,P['Hw']-2]}},
     {"command":"body.print_face","params":{"body":"RightWall","point":[150,Wtot,P['Hw']-2]}}]
for t in info['ties']:
    chk.append({"command":"body.print_face","params":{"body":FEET[t['kind']],"point":[t['x0']+4,1.5,0] if t['kind']!='plain' else [hx1,r2(w+L/2),r2(hh/2)]}})
chk.append({"command":"body.print_face","params":{"body":"BackTie","point":[bx0+4,60,bz0]}})
chk.append({"command":"body.print_face","params":{"body":"FrontTie","point":[ft['x0']+4,60,ft['z0']]}})
chk.append({"command":"body.print_faces","params":{}})
json.dump({"commands":c_+chk},open('run_local.json','w'),separators=(',',':'))

# export.json: print faces, then one STL per part laid on its print face and the STEP (paths from source/)
faces=[c for c in chk if c['command']=='body.print_face']
names={"LeftWall":"left-wall","RightWall":"right-wall","FrontFoot":"front-foot","BackFoot":"back-foot","HookBar":"hook-bar",
       "BackTie":"back-tie","FrontTie":"front-tie"}
exports=[{"command":"file.export_stl","params":{"path":f"../print/{f}.stl","bodies":[b],"lay_on_print_faces":True}} for b,f in names.items()]
exports.append({"command":"file.export","params":{"path":"../cad/can-dispenser.step","format":"step"}})
json.dump({"commands":faces+exports},open('export.json','w'),indent=1)
