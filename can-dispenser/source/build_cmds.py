"""SolidCraft commands for the v7 flat-pack can dispenser, from profiles.json.
Bodies: LeftWall, RightWall (each a wall plate with rails and a guide rib), FootTie1..4, BackTie, FrontTie.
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
# foot ties: bar from z=0 under the rails, slot at each end for the wall stub
Wtot=2*w+L
for i,t in enumerate(info['ties'],1):
    a,b,h,sd=t['x0'],t['x1'],t['h'],t['slot']
    nm=f"FootTie{i}"
    c_+=[{"command":"solid.box","params":{"length":r2(b-a),"width":r2(Wtot+2*(ch+c)),"height":r2(h),"corner":[a,r2(-ch-c),0],"operation":"new","body_name":nm,"name":nm}},
         {"command":"solid.box","params":{"length":r2(b-a+2),"width":r2(w+2*c),"height":r2(sd+1),"corner":[a-1,r2(-c),r2(h-sd)],"operation":"cut","targets":[nm],"name":nm+"SlotL"}},
         {"command":"solid.box","params":{"length":r2(b-a+2),"width":r2(w+2*c),"height":r2(sd+1),"corner":[a-1,r2(w+L-c),r2(h-sd)],"operation":"cut","targets":[nm],"name":nm+"SlotR"}}]
    if h>P['tie_mid_h']+4:   # lower the middle, between the rails, to save plastic
        y0=w+P['rail']+5; y1=w+L-P['rail']-5
        c_+=[{"command":"solid.box","params":{"length":r2(b-a+2),"width":r2(y1-y0),"height":r2(h-P['tie_mid_h']+1),"corner":[a-1,r2(y0),P['tie_mid_h']],"operation":"cut","targets":[nm],"name":nm+"Relief"}}]
# hook tabs (issue #19): two tabs under one tie drop between the fridge shelf's long wires, behind its cross-wire.
# That tie prints on its back face, so the tabs need no support and bend along the layers.
hk=info['hook_tie']; T2=info['ties'][hk-1]; hx0,hx1=T2['x0'],T2['x1']; hm=(hx0+hx1)/2; hb=f"FootTie{hk}"
tw=P['tab_w']; dr=P['tab_drop']; tabs=[w+L/2+k*P['wire_pitch']*P['tab_pitches']/2 for k in (-1,1)]
c_+=[{"command":"parameters.add","params":{"name":"tab_drop","expression":f"{dr} mm"}}]
for y,sd in zip(tabs,'LR'):
    c_+=[{"command":"solid.box","params":{"length":r2(hx1-hx0),"width":tw,"height":"tab_drop","corner":[hx0,r2(y-tw/2),"-tab_drop"],"operation":"join","targets":[hb],"name":"HookTab"+sd}}]
c_+=[{"command":"solid.fillet","params":{"body":hb,"radius":2,"name":"HookRoots","edges":[[hm,r2(y+k*tw/2),0] for y in tabs for k in (-1,1)]}},
     {"command":"solid.chamfer","params":{"body":hb,"distance":2,"name":"HookLeadIn","edges":[[hm,r2(y+k*tw/2),-dr] for y in tabs for k in (-1,1)]}}]
# back tie: bar between the walls with a tenon through each wall's mortise
bt=info['back_tie']
bx0,bx1,bz0,bz1,th=bt['x0'],bt['x1'],bt['z0'],bt['z1'],bt['ten_h']
c_+=[{"command":"solid.box","params":{"length":r2(bx1-bx0),"width":L,"height":r2(bz1-bz0),"corner":[bx0,w,bz0],"operation":"new","body_name":"BackTie","name":"BackTie"}},
     {"command":"solid.box","params":{"length":r2(bx1-bx0),"width":w,"height":th,"corner":[bx0,0,bz0],"operation":"join","targets":["BackTie"],"name":"BackTenonL"}},
     {"command":"solid.box","params":{"length":r2(bx1-bx0),"width":w,"height":th,"corner":[bx0,w+L,bz0],"operation":"join","targets":["BackTie"],"name":"BackTenonR"}}]
# front tie: bar between the rows of cans with a tenon through each wall's mortise
ft=info['front_tie']
c_+=[{"command":"solid.box","params":{"length":r2(ft['x1']-ft['x0']),"width":L,"height":r2(ft['z1']-ft['z0']),"corner":[ft['x0'],w,ft['z0']],"operation":"new","body_name":"FrontTie","name":"FrontTie"}},
     {"command":"solid.box","params":{"length":r2(ft['x1']-ft['x0']),"width":w,"height":ft['ten_h'],"corner":[ft['x0'],0,ft['z0']],"operation":"join","targets":["FrontTie"],"name":"FrontTenonL"}},
     {"command":"solid.box","params":{"length":r2(ft['x1']-ft['x0']),"width":w,"height":ft['ten_h'],"corner":[ft['x0'],w+L,ft['z0']],"operation":"join","targets":["FrontTie"],"name":"FrontTenonR"}}]
# bed chamfer on the ties (AGENTS.md rule 9): the four edges of the face each tie prints on
def bed_edges(body,x0,x1,y0,y1,z):
    xm=r2((x0+x1)/2); ym=r2((y0+y1)/2)
    return [{"command":"solid.chamfer","params":{"body":body,"distance":"bed_ch","name":body+"BedChamfer",
             "edges":[[xm,r2(y0),r2(z)],[xm,r2(y1),r2(z)],[r2(x0),ym,r2(z)],[r2(x1),ym,r2(z)]]}}]
for i,t in enumerate(info['ties'],1):
    if i!=hk: c_+=bed_edges(f"FootTie{i}",t['x0'],t['x1'],-ch-c,Wtot+ch+c,0)
# the hooked tie prints on its back face: chamfer the outline of that face, except inside the slots, where it
# would open up the glue joint
q=2*(1-math.sqrt(0.5)); hy=[-ch-c,Wtot+ch+c]; hh=T2['h']
pk=[[hy[0],hh/2],[hy[1],hh/2],[w+L/2,0],[w+L/2,hh],[(hy[0]+tabs[0]-tw/2-2)/2,0],[(hy[1]+tabs[1]+tw/2+2)/2,0]]
for y in tabs:
    pk+=[[y,-dr]]
    for k in (-1,1): pk+=[[y+k*tw/2,-dr/2],[y+k*(tw/2-1),-dr+1],[y+k*(tw/2+q),-q]]
c_+=[{"command":"solid.chamfer","params":{"body":hb,"distance":"bed_ch","name":hb+"BedChamfer","edges":[[hx1,r2(a),r2(b)] for a,b in pk]}}]
c_+=bed_edges("BackTie",bx0,bx1,0,Wtot,bz0)
c_+=bed_edges("FrontTie",ft['x0'],ft['x1'],0,Wtot,ft['z0'])
json.dump({"commands":c_},open('batch_full.json','w'),separators=(',',':'))
# expected volumes (mm3)
rail=P['rail']
# rib volume added = rib area * rib + the rib's area that lies over windows * wall
v_wall=info['wall_area']*w-info['bed_perim']*P['bed_ch']**2/2+info['rails_area']*rail+info['rib_area']*P['rib_t']+info['rib_over_windows']*w
v_ties=sum((t['x1']-t['x0'])*(t['h']*(Wtot+2*(ch+c)) - 2*(w+2*c)*t['slot'] - ((L-2*P['rail']-10)*(t['h']-P['tie_mid_h']) if t['h']>P['tie_mid_h']+4 else 0)) for t in info['ties'])
v_bt=(bx1-bx0)*((bz1-bz0)*L+2*w*th)
v_ft=(ft['x1']-ft['x0'])*((ft['z1']-ft['z0'])*L+2*w*ft['ten_h'])
print(json.dumps(dict(n=len(c_),bytes=len(json.dumps(c_,separators=(',',':'))),v_wall=round(v_wall,1),v_ties=round(v_ties,1),v_back=round(v_bt,1),v_front=round(v_ft,1),total=round(2*v_wall+v_ties+2*tw*dr*(hx1-hx0)+v_bt+v_ft,1))))

# run_local.json: the build plus the checks (measure, interference, thickness) and the print faces
chk=[{"command":"inspect.measure","params":{}},
     {"command":"inspect.interference","params":{}},
     {"command":"inspect.thickness","params":{"min":2.5}},
     {"command":"body.print_face","params":{"body":"LeftWall","point":[150,0,P['Hw']-2]}},
     {"command":"body.print_face","params":{"body":"RightWall","point":[150,Wtot,P['Hw']-2]}}]
for i,t in enumerate(info['ties'],1):
    chk.append({"command":"body.print_face","params":{"body":f"FootTie{i}","point":[t['x0']+4,1.5,0] if i!=hk else [hx1,r2(w+L/2),r2(hh/2)]}})
chk.append({"command":"body.print_face","params":{"body":"BackTie","point":[bx0+4,60,bz0]}})
chk.append({"command":"body.print_face","params":{"body":"FrontTie","point":[ft['x0']+4,60,ft['z0']]}})
chk.append({"command":"body.print_faces","params":{}})
json.dump({"commands":c_+chk},open('run_local.json','w'),separators=(',',':'))

# export.json: print faces, then one STL per part laid on its print face and the STEP (paths from source/)
faces=[c for c in chk if c['command']=='body.print_face']
names={"LeftWall":"left-wall","RightWall":"right-wall","FootTie1":"foot-tie-1","FootTie2":"foot-tie-2",
       "FootTie3":"foot-tie-3","FootTie4":"foot-tie-4","BackTie":"back-tie","FrontTie":"front-tie"}
exports=[{"command":"file.export_stl","params":{"path":f"../print/{f}.stl","bodies":[b],"lay_on_print_faces":True}} for b,f in names.items()]
exports.append({"command":"file.export","params":{"path":"../cad/can-dispenser.step","format":"step"}})
json.dump({"commands":faces+exports},open('export.json','w'),indent=1)
