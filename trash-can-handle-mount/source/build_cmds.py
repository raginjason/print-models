"""SolidCraft commands for the trash can handle mount (issue #22). Edit P, then run build.sh.
Axes: the wire's axis is the origin, x across the wall, y up, z out of the can. The wall's outer
face is z=0 and its inner face z=-wall_t.
Bodies: Front (outside: plain plate, plug that fills the broken opening, slot
that slides down over the wire) and Back (inside: a dinosaur whose mouth passes over the wire's head, pad and tongue).
Writes run_local.json (the design plus checks), export.json (print faces and exports), and
assembly_check.json (the parts with a stand-in wall and wire) and *_view.json (for the pictures)."""
import json, math
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
P=dict(
    # measured by the maintainer
    wire_d=4.0, head_d=6.1, wire_run=5.0,      # wire, its head ("barely over 6"), straight run from the head to the bend
    wall_t=3.64, open_w=14.09, open_h=9.5,     # the wall and the broken opening
    # read off the photos (the plug is drawn well inside them)
    arch_r=3.6,                                # radius of the arch at the top of the opening
    shoulder=4.2,                              # depth below the arch's top where the opening is wider than plug_w
    # read off the photos of the first test print, against its 6.4 mm tongue. From the wire axis, seen from outside
    block_x=6.2,                               # raised block to the right of the opening starts here
    lip_y=0.4, lip_l=4.4, lip_r=4.6,           # below lip_y the wall curves outward, left and right of these
    # fits
    clear=0.2,                                 # per side: plug in the wall, tongue in the slot (measured to its top)
    wire_clear=0.3,                            # per side: wire turns in its seat
    head_clear=0.35,                           # per side: head through the back ring
    glue_gap=0.1,                              # end of the plug to the pad, so the flanges close on the wall first
    # shape
    seat_drop=4.2,                             # wire axis below the top of the opening
    land_out=1.2, land_t=4.0,                  # the seat: from z=land_out, land_t long (must be under wire_run)
    pad_w=9.4, key_drop=3.4,                   # width of the back's pad; centre of the arc that rounds the tongue
    leg_w=8.4, leg_clear=0.15,                 # the front below the shoulder, between the lips; per side, legs to tongue
    front_t=2.6, back_t=2.4,                   # flanges
    pl_l=11.0, pl_r=5.4, pl_bot=0.8, lap_top=4.3, pl_rad=1.5,   # front plate: reach left and right, lower edge, overlap above the opening, corners
    bed_ch=0.6, face_d=1.0,                    # bed chamfer; depth of the dinosaur's features
)
top=P['seat_drop']; bot=top-P['open_h']                       # opening, from the wire axis
seat_r=P['wire_d']/2+P['wire_clear']; key_r=P['head_d']/2+P['head_clear']
land_in=P['land_out']-P['land_t']
assert P['land_t']<P['wire_run'], 'the seat is longer than the straight wire'
assert P['pad_w']<P['open_w']-2*P['clear']
assert P['leg_w']/2<P['lip_l'] and P['pl_r']<P['block_x'] and P['pl_bot']>P['lip_y'], 'the front runs into the outside of the bucket'
circ=lambda x,y,r:Point(x,y).buffer(r,quad_segs=16)
c=P['clear']
# plug: a dome under the arch, then a little wider below the shoulder
pb=bot+0.3; sh=top-P['shoulder']; dome_r=P['arch_r']-c
def plug_of(w,ch):
    return unary_union([circ(0,top-P['arch_r'],dome_r), box(-dome_r,sh-1,dome_r,top-P['arch_r']),
                        Polygon([(-w,sh),(-w,pb+ch),(-w+ch,pb),(w-ch,pb),(w,pb+ch),(w,sh)])])
lw=P['leg_w']/2; plug=plug_of(lw,0); pad_shape=plug_of(P['pad_w']/2,1.2)
# tongue: closes the slot under the wire. Its top clears the head while the wire is pushed up in its seat
tongue_top=-(P['head_d']/2-P['wire_clear']+0.25)
tongue=circ(0,-P['key_drop'],key_r-c).intersection(box(-9,pb,9,tongue_top))
tongue_w=tongue.bounds[2]
# slot in the front: open at the bottom, so the front slides down over the wire; it widens round the tongue
slot=unary_union([circ(0,0,seat_r), box(-seat_r,-9,seat_r,0), box(-tongue_w-P['leg_clear'],-9,tongue_w+P['leg_clear'],tongue_top+c)])
ring_hole=circ(0,0,key_r).intersection(box(-9,tongue_top,9,9))
pad=pad_shape.intersection(box(-9,-20,9,0)).difference(circ(0,0,key_r))
pad=unary_union([pad,tongue])
# dinosaur: the back part's outline, a T. rex in profile with the wire's head in its jaws. Drawn as seen
# from inside the bucket (u to the right, y up), then mirrored, because x runs the other way from there
cap=lambda pts,r:LineString(pts).buffer(r,quad_segs=12)
smooth=lambda g,r:g.buffer(r,quad_segs=8).buffer(-2*r,quad_segs=8).buffer(r,quad_segs=8)
skull=Polygon([(-13.0,2.6),(-13.8,4.6),(-12.8,7.0),(-9.5,7.9),(-4,7.4),(0,8.5),(8,8.5),(12,6.8),(13.8,3),(14.6,-3),(16.5,-9),
               (4,-12),(3.5,-9.6),(-4,-9.2),(-9.5,-8.6),(-12.2,-6.6),(-12.4,-4.4),(-10.6,-3.0),(-10.2,-0.6),(-10.8,1.6)])
body=affinity.scale(Point(0,0).buffer(1,quad_segs=24),8.2,9.6); body=affinity.translate(body,9.6,-17.5)
tail=Polygon([(13,-10),(18.5,-15.5),(23,-17.2),(27.5,-15.8),(31,-11.5),(30.6,-17.5),(26,-22.5),(19,-24.8),(12,-26)])
legs=unary_union([g for a in (3.6,14.4) for g in (cap([(a+0.8,-23),(a+0.4,-29.5)],2.5),cap([(a,-30.6),(a-3.2,-30.6)],1.5))])
arms=unary_union([cap([(4,-14.5),(-0.6,-15.4),(-1.8,-13.6)],1.3)])
spikes=unary_union([Polygon([(x-1.8*dy,y+1.8*dx),(x+2.6*dx,y+2.6*dy),(x+1.8*dy,y-1.8*dx),(x-3*dx,y-3*dy)])
                    for x,y,dx,dy in ((13.9,0.8,0.99,0.12),(15.3,-5.0,0.96,0.28),(17.4,-10.6,0.87,0.5))])
dino=smooth(unary_union([smooth(unary_union([skull,body,tail]),1.5),legs,arms,spikes]),0.7)
assert not dino.interiors, 'the dinosaur has a hole in it'
# cut into its face: the open mouth with teeth left standing, eye, nostril and the line of the thigh
jaws=Polygon([(-16,2.3),(-10.8,1.7),(-3,2.6),(3,1.2),(7.6,1.6),(8.4,0.4),(3,-2.6),(-3,-3.4),(-10.6,-3.2),(-16,-3.2)])
teeth=unary_union([Polygon([(u-1.1,2.9),(u+1.1,2.9),(u+0.5,0.5),(u-0.5,0.5)]) for u in (-9.0,-6.0)]
                 +[Polygon([(u-1.1,-4),(u+1.1,-4),(u+0.5,-1.6),(u-0.5,-1.6)]) for u in (-7.5,-4.6)])
features=unary_union([smooth(jaws,0.3).difference(teeth), circ(5.6,5.5,1.5),
                      circ(-10.6,5.4,0.8), cap([(13+4.6*math.cos(math.radians(a)),-23.4+4.6*math.sin(math.radians(a))) for a in range(-10,131,10)],0.6)])
mirror=lambda g:affinity.scale(g,-1,1,origin=(0,0))
dino,features=mirror(dino),mirror(features)
r3=lambda v:round(v,3)
def ring(r):
    pts=[]
    for x,y in list(r.coords)[:-1]:
        q=[r3(x),r3(y)]
        if not pts or math.dist(q,pts[-1])>0.02: pts.append(q)
    if math.dist(pts[0],pts[-1])<=0.02: pts.pop()
    return pts
def sketch(name,geom,z):
    cmds=[{"command":"sketch.create","params":{"plane":"XY","offset":z,"name":name}}]; n=0
    for poly in getattr(geom,'geoms',[geom]):
        for r in [poly.exterior,*poly.interiors]:
            q=ring(r); n+=len(q); cmds.append({"command":"sketch.line","params":{"points":q,"closed":True}})
    cmds+=[{"command":"sketch.constraint.fix","params":{"entities":[f"l{i}" for i in range(1,n+1)],"fixed":True}},
           {"command":"sketch.finish","params":{}}]
    return cmds
def ext(sk,dist,op,body,name,**k):
    p={"sketch":sk,"distance":dist,"operation":op,"name":name,**k}
    p.update({"body_name":body} if op=='new' else {"targets":[body]})
    return [{"command":"solid.extrude","params":p}]
names=dict(wall_t='wall_t',front_t='front_t',back_t='back_t',land_out='land_out',land_t='land_t',glue_gap='glue_gap',face_d='face_d',bed_ch='bed_ch')
C=[{"command":"parameters.add","params":{"name":n,"expression":f"{P[k]} mm"}} for k,n in names.items()]
# front plate: sits on the flat band above the lips and short of the block; the legs go down between the lips
fy1=top+P['lap_top']
plate=box(-P['pl_l'],P['pl_bot'],P['pl_r'],fy1).buffer(-P['pl_rad']).buffer(P['pl_rad'],quad_segs=12)
legs_shape=box(-lw,pb,lw,P['pl_bot']+2)
C+=sketch("PlateSketch",plate,"front_t - bed_ch")+ext("PlateSketch","front_t - bed_ch","new","Front","Plate",direction="negative")
C+=ext("PlateSketch","bed_ch","join","Front","PlateBedChamfer",taper="-45 deg")
C+=sketch("LegsSketch",legs_shape,0)+ext("LegsSketch","front_t","join","Front","Legs")
C+=sketch("PlugSketch",plug,"land_out - land_t")+ext("PlugSketch","land_t - land_out","join","Front","Plug")
C+=sketch("SlotSketch",slot,"land_out - land_t - 1 mm")+ext("SlotSketch","land_t + 1 mm + front_t","cut","Front","Slot")
C+=sketch("BevelSketch",circ(0,0,seat_r),"land_out")+ext("BevelSketch","front_t - land_out","cut","Front","SeatBevel",taper="45 deg")
C+=sketch("DinoSketch",dino,"-wall_t - back_t + bed_ch")+ext("DinoSketch","back_t - bed_ch","new","Back","Dino")
C+=ext("DinoSketch","bed_ch","join","Back","DinoBedChamfer",direction="negative",taper="-45 deg")
C+=sketch("PadSketch",pad,"-wall_t")+ext("PadSketch","wall_t + land_out - land_t - glue_gap","join","Back","Pad")
C+=sketch("TongueSketch",tongue,"-wall_t")+ext("TongueSketch","wall_t + land_out","join","Back","Tongue")
C+=sketch("RingSketch",ring_hole,"-wall_t - back_t - 1 mm")+ext("RingSketch","wall_t + back_t","cut","Back","HeadHole")
C+=sketch("DinoFaceSketch",features,"-wall_t - back_t")+ext("DinoFaceSketch","face_d","cut","Back","DinoFace")
C+=[{"command":"appearance.assign","params":{"bodies":["Front"],"color":"#e0893a"}},{"command":"appearance.assign","params":{"bodies":["Back"],"color":"#6cbf4b"}}]
faces=[{"command":"body.print_face","params":{"body":"Front","point":[-8,4,P['front_t']]}},
       {"command":"body.print_face","params":{"body":"Back","point":[-3,7,r3(-P['wall_t']-P['back_t'])]}}]
chk=[{"command":"inspect.measure","params":{}},{"command":"inspect.interference","params":{}},{"command":"inspect.thickness","params":{"min":1.0}}]
json.dump({"commands":C+faces+chk},open('run_local.json','w'),indent=None,separators=(',',':'))
ex=[{"command":"file.export_stl","params":{"path":f"../print/{b.lower()}.stl","bodies":[b],"lay_on_print_faces":True}} for b in ("Front","Back")]
ex+=[{"command":"file.export","params":{"path":"../cad/trash-can-handle-mount.step","format":"step"}}]
json.dump({"commands":faces+ex},open('export.json','w'),indent=1)
# assembly_check.json: a stand-in wall (opening from the measurements and photos) and the wire with its head,
# to check the fit and to draw the parts in place. The bend's 2 mm inner radius is a guess.
opening=unary_union([circ(0,top-P['arch_r'],P['arch_r']), box(-P['arch_r'],sh-1,P['arch_r'],top-P['arch_r']),
                     box(-P['open_w']/2,bot,P['open_w']/2,sh+0.2)])
up=0.2                                       # lifted in its seat, as when carrying
wr=P['wire_d']/2; bend=wr+2.0+up; z1=land_in+P['wire_run']
A=[{"command":"solid.box","params":{"length":70,"width":56,"height":P['wall_t'],"corner":[-42,-45,-P['wall_t']],"operation":"new","body_name":"Wall","name":"Wall"}}]
A+=sketch("OpeningSketch",opening,-P['wall_t']-1)+ext("OpeningSketch",P['wall_t']+2,"cut","Wall","Opening")
for name,x0,x1,y1,t in (("Block",P['block_x'],28,11,3.0),("LipLeft",-42,-P['lip_l'],P['lip_y'],2.5),("LipRight",P['lip_r'],P['block_x']+1,P['lip_y'],2.5)):
    A+=[{"command":"solid.box","params":{"length":r3(x1-x0),"width":r3(y1-bot),"height":t,"corner":[x0,r3(bot),0],"operation":"join","targets":["Wall"],"name":name}}]
A+=[{"command":"solid.cylinder","params":{"diameter":P['wire_d'],"height":P['wire_run']+1,"base":[0,up,r3(land_in-1)],"operation":"new","body_name":"Wire","name":"Wire"}},
    {"command":"solid.cylinder","params":{"diameter":P['head_d'],"height":2.5,"base":[0,up,r3(land_in-2.5)],"operation":"join","targets":["Wire"],"name":"Head"}},
    {"command":"sketch.create","params":{"plane":"XY","offset":r3(z1),"name":"BendSketch"}},
    {"command":"sketch.circle.center","params":{"center":[0,up],"radius":wr}},{"command":"sketch.finish","params":{}},
    {"command":"solid.revolve","params":{"sketch":"BendSketch","axis":{"origin":[0,bend,r3(z1)],"dir":[-1,0,0]},"angle":"90 deg","operation":"join","targets":["Wire"],"name":"Bend"}},
    {"command":"solid.cylinder","params":{"diameter":P['wire_d'],"height":26,"base":[0,bend,r3(z1+bend-up)],"axis":[0,1,0],"operation":"join","targets":["Wire"],"name":"Handle"}},
    {"command":"appearance.assign","params":{"bodies":["Wall"],"color":"#2f55c8"}},{"command":"appearance.assign","params":{"bodies":["Wire"],"color":"#b8bcc4"}}]
json.dump({"commands":A+[{"command":"inspect.measure","params":{}},{"command":"inspect.interference","params":{}}]},open('assembly_check.json','w'),separators=(',',':'))
W=A[:next(i for i,c in enumerate(A) if c['params'].get('name')=='Wire')]+[c for c in A if c['params'].get('bodies')==['Wall']]
move=lambda b,z:{"command":"solid.move","params":{"bodies":[b],"translate":[0,0,z]}}
stand=lambda *bs:[{"command":"solid.move","params":{"bodies":list(bs),"axis":[1,0,0],"origin":[0,0,0],"angle":"90 deg"}}]   # upright for the pictures
for name,cmds in dict(front_view=stand("Front","Back"), in_place_view=A+stand("Front","Back","Wall","Wire"),
                      exploded_view=W+[move("Front",16),move("Back",-16)]+stand("Front","Back","Wall")).items():
    json.dump({"commands":cmds},open(name+'.json','w'),separators=(',',':'))
# numbers for the README and the PR
gap=lambda a,b:round(a.distance(b),2)
print(json.dumps(dict(plate=[P['pl_l']+P['pl_r'],r3(fy1-P['pl_bot'])],front_h=r3(fy1-pb),over_wire=round(top-c-seat_r,2),leg=round(lw-tongue_w-P['leg_clear'],2),
  dome_beside_seat=round(min(Point(p).distance(circ(0,0,seat_r)) for p in plug.exterior.coords if p[1]>0),2),
  tongue=[round(v,2) for v in tongue.bounds],tongue_h=round(tongue_top-pb,2),head_to_tongue=round(-P['head_d']/2+P['wire_clear']-tongue_top,2),
  wire_drop_max=round(-P['wire_d']/2-tongue_top,2),opening_bottom=round(bot,2),seat_play=round(P['wire_run']-P['land_t'],2),
  dino_size=[round(b-a,2) for a,b in ((dino.bounds[0],dino.bounds[2]),(dino.bounds[1],dino.bounds[3]))],
  dino_lap=round(min(Point(p).distance(opening) for p in dino.exterior.coords),2),dino_around_head=round(min(Point(p).distance(ring_hole) for p in dino.exterior.coords),2),covers_opening=dino.contains(opening))))
