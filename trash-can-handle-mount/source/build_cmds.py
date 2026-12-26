"""SolidCraft commands for the trash can handle mount (issue #22). Edit P, then run build.sh.
Axes: the wire's axis is the origin, x across the wall, y up, z out of the can. The wall's outer
face is z=0 and its inner face z=-wall_t.
Bodies: Front (outside: flange with the monster face, plug that fills the broken opening, keyhole
for the wire) and Back (inside: ring that passes over the wire's head, pad and tongue).
Writes run_local.json (the design plus checks), export.json (print faces and exports), and
assembly_check.json (the parts with a stand-in wall and wire) and *_view.json (for the pictures)."""
import json, math
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
P=dict(
    # measured by the maintainer
    wire_d=4.0, head_d=6.1, wire_run=5.0,      # wire, its head ("barely over 6"), straight run from the head to the bend
    wall_t=3.64, open_w=14.09, open_h=9.5,     # the wall and the broken opening
    # read off the photos (the plug is drawn well inside them)
    arch_r=3.6,                                # radius of the arch at the top of the opening
    shoulder=4.2,                              # depth below the arch's top where the opening is wider than plug_w
    # fits
    clear=0.2,                                 # per side: plug in the wall, tongue in the keyhole
    wire_clear=0.3,                            # per side: wire turns in its seat
    head_clear=0.35,                           # per side: head through the keyhole and the back ring
    glue_gap=0.1,                              # end of the plug to the pad, so the flanges close on the wall first
    # shape
    seat_drop=4.2,                             # wire axis below the top of the opening
    land_out=1.2, land_t=4.0,                  # the seat: from z=land_out, land_t long (must be under wire_run)
    plug_w=9.4, key_drop=3.4,                  # plug width; keyhole's big hole below the wire axis
    front_t=2.6, back_t=2.4,                   # flanges
    fl_w=26.0, lap_top=4.3, lap_bot=6.2, fl_r=7.0,   # flange width, overlap above and below the opening, corners
    bed_ch=0.6, face_d=1.0,                    # bed chamfer; depth of the monster's features
)
top=P['seat_drop']; bot=top-P['open_h']                       # opening, from the wire axis
seat_r=P['wire_d']/2+P['wire_clear']; key_r=P['head_d']/2+P['head_clear']
land_in=P['land_out']-P['land_t']
assert P['land_t']<P['wire_run'], 'the seat is longer than the straight wire'
assert P['plug_w']<P['open_w']-2*P['clear']
circ=lambda x,y,r:Point(x,y).buffer(r,quad_segs=16)
c=P['clear']
# plug: a dome under the arch, then wider below the shoulder, corners cut 1.2 mm at the bottom
pw=P['plug_w']/2; pb=bot+0.3; sh=top-P['shoulder']
dome_r=P['arch_r']-c; dome=circ(0,top-P['arch_r'],dome_r)
plug=unary_union([dome, box(-dome_r,sh-1,dome_r,top-P['arch_r']),
                  Polygon([(-pw,sh),(-pw,pb+1.2),(-pw+1.2,pb),(pw-1.2,pb),(pw,pb+1.2),(pw,sh)])])
# keyhole: the head goes through the big hole, then the wire slides up into the seat
keyhole=unary_union([circ(0,0,seat_r), box(-seat_r,-P['key_drop'],seat_r,0), circ(0,-P['key_drop'],key_r)])
# tongue: fills the keyhole under the wire. Its top clears the head while the wire is pushed up in its seat
tongue_top=-(P['head_d']/2-P['wire_clear']+0.25)
tongue=circ(0,-P['key_drop'],key_r-c).intersection(box(-9,pb,9,tongue_top))
ring_hole=circ(0,0,key_r).intersection(box(-9,tongue_top,9,9))
pad=plug.intersection(box(-9,-20,9,0)).difference(circ(0,0,key_r))
pad=unary_union([pad,tongue])
# monster: a wide grin (keyhole = open mouth) with blunt teeth, and two crossed eyes. All cut into the
# face, so nothing sticks out where the handle swings
upper=lambda x:-0.3+0.026*x*x
lower=lambda x:-8.4+0.12*x*x        # low enough to take in the whole bevel round the keyhole
xs=[-9.2+18.4*i/32 for i in range(33)]
grin=Polygon([(x,upper(x)) for x in xs]+[(x,min(lower(x),upper(x)-0.5)) for x in reversed(xs)]).buffer(-0.4).buffer(0.4)
def tooth(x,s,h,w):                          # s=1 hangs from the upper lip, -1 stands on the lower one
    lip=upper(x) if s>0 else lower(x)
    return Polygon([(x-w/2-0.3,lip+s*0.6),(x+w/2+0.3,lip+s*0.6),(x+0.5,lip-s*h),(x-0.5,lip-s*h)])
cone=keyhole.buffer(P['front_t']-P['land_out'],quad_segs=16)
teeth=unary_union([tooth(k*x,s,h,w) for k in (-1,1) for x,s,h,w in ((5.0,1,2.2,2.4),(7.6,1,1.4,1.6),(5.6,-1,1.3,1.8))])
grin=grin.difference(teeth)
eyes=[circ(s*5.4,4.7,2.3).difference(circ(s*4.9,4.5,1.0)) for s in (-1,1)]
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
names=dict(wall_t='wall_t',front_t='front_t',back_t='back_t',land_out='land_out',land_t='land_t',glue_gap='glue_gap',face_d='face_d',bed_ch='bed_ch',fl_w='fl_w')
C=[{"command":"parameters.add","params":{"name":n,"expression":f"{P[k]} mm"}} for k,n in names.items()]
fy0=bot-P['lap_bot']; fy1=top+P['lap_top']; fh=fy1-fy0; fx=P['fl_w']/2; ym=(fy0+fy1)/2
def flange(body,z,t,bed):
    f=[{"command":"solid.box","params":{"length":"fl_w","width":r3(fh),"height":t,"corner":["-fl_w/2",r3(fy0),z],"operation":"new","body_name":body,"name":body+"Flange"}}]
    zz=bed[0]; zm=bed[1]
    f+=[{"command":"solid.fillet","params":{"body":body,"radius":P['fl_r'],"name":body+"Corners","edges":[[sx*fx,y,zm] for sx in (-1,1) for y in (fy0,fy1)]}},
        {"command":"solid.chamfer","params":{"body":body,"distance":"bed_ch","name":body+"BedChamfer","edges":[[0,fy0,zz]]}}]
    return f
C+=flange("Front",0,"front_t",(P['front_t'],P['front_t']/2))
C+=sketch("PlugSketch",plug,"land_out - land_t")+ext("PlugSketch","land_t - land_out","join","Front","Plug")
C+=sketch("KeyholeSketch",keyhole,"land_out - land_t - 1 mm")+ext("KeyholeSketch","land_t + 1 mm + front_t","cut","Front","Keyhole")
C+=sketch("MouthSketch",keyhole,"land_out")+ext("MouthSketch","front_t - land_out","cut","Front","Mouth",taper="45 deg")
C+=sketch("FaceSketch",unary_union([grin,*eyes]),"front_t - face_d")+ext("FaceSketch","face_d","cut","Front","MonsterFace")
C+=flange("Back","-wall_t - back_t","back_t",(-P['wall_t']-P['back_t'],-P['wall_t']-P['back_t']/2))
C+=sketch("PadSketch",pad,"-wall_t")+ext("PadSketch","wall_t + land_out - land_t - glue_gap","join","Back","Pad")
C+=sketch("TongueSketch",tongue,"-wall_t")+ext("TongueSketch","wall_t + land_out","join","Back","Tongue")
C+=sketch("RingSketch",ring_hole,"-wall_t - back_t - 1 mm")+ext("RingSketch","wall_t + back_t","cut","Back","HeadHole")
C+=[{"command":"appearance.assign","params":{"bodies":["Front"],"color":"#6cbf4b"}},{"command":"appearance.assign","params":{"bodies":["Back"],"color":"#e0567a"}}]
faces=[{"command":"body.print_face","params":{"body":"Front","point":[0,r3(fy1-1.0),P['front_t']]}},
       {"command":"body.print_face","params":{"body":"Back","point":[0,r3(fy1-1.5),r3(-P['wall_t']-P['back_t'])]}}]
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
A=[{"command":"solid.box","params":{"length":60,"width":44,"height":P['wall_t'],"corner":[-30,-30,-P['wall_t']],"operation":"new","body_name":"Wall","name":"Wall"}}]
A+=sketch("OpeningSketch",opening,-P['wall_t']-1)+ext("OpeningSketch",P['wall_t']+2,"cut","Wall","Opening")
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
print(json.dumps(dict(flange=[P['fl_w'],r3(fh)],over_wire=round(top-c-seat_r,2),plug_beside_keyhole=round(pw-key_r,2),
  dome_beside_seat=round(min(Point(p).distance(circ(0,0,seat_r)) for p in plug.exterior.coords if p[1]>0),2),
  tongue=[round(v,2) for v in tongue.bounds],tongue_h=round(tongue_top-pb,2),head_to_tongue=round(-P['head_d']/2+P['wire_clear']-tongue_top,2),
  wire_drop_max=round(-P['wire_d']/2-tongue_top,2),opening_bottom=round(bot,2),seat_play=round(P['wire_run']-P['land_t'],2),
  face_to_mouth_eye=round(min(gap(e,cone) for e in eyes),2),eye_to_grin=round(min(gap(e,grin) for e in eyes),2))))
