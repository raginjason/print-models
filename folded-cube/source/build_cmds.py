"""SolidCraft commands for the print-in-place folded cube (issue #31). Edit P, then run build.sh.
A flat cross of six square panels joined by thin hinge films at the bed. It prints flat, so every panel's
bed side has the plate's texture; folding the panels up closes the grooves and puts that side outside.
Axes: z up, the bed at z=0. The base is the second of the row of four (left, base, right, lid); the front and back flaps sit on either side of it.
Writes run_local.json (the design plus checks), export.json (print face and exports), geom.json (for fold_sim.py),
folded_check.json and folded_view.json (the panels and films folded up)."""
import json, math
P=dict(
    cube=40.8,       # outside size of the folded cube; the panels are worked out from it
    t=2.0,           # panel thickness
    hinge_t=0.42,    # hinge film at the bed: slices as two 0.2 mm layers (0.4 mm would sit on CI's one-line limit)
    film_w=1.0,      # width of the film between two hinged panels: the part that bends. Narrower is a tighter corner but stretches the film more
    seam_clear=0.05, # at each glued (unhinged) edge: how far short of the cube's corner the panel stops (glue room)
    hinge_clear=0.1, # the same at each hinged edge, inside the fold, so the film and not the panels sets the angle
)
t=P['t']; h=P['hinge_t']; g=P['film_w']
# A film bends, it doesn't pivot at the cube's corner: its middle keeps its length g and wraps a 90 degree arc, so the
# panels' film edges end up R short of the outside corner. fold_sim.py checks the cube this gives, and other ways of bending.
R=2*g/math.pi+h/2
a=P['cube']-2*R; pitch=a+g            # a: panel size between its films
seam=R-P['seam_clear']                # a glued edge reaches out this far at the bed, and is cut back at 45 degrees from there
mitre=R-P['hinge_clear']              # a hinged edge is square up to this height, which leaves the film room to curl, and 45 degrees above it
assert h<mitre<t and seam<g, 'the mitre must start above the film and below the panel top, and the flaps must not touch when flat'
json.dump(dict(name='this version',L=g,h=h,t=t,sq=a,seam=seam,hinge=mitre,wall=True,inset=0),open('geom.json','w'))
# panels: (name, column, row); row of four along x, flaps above and below panel 1
panels=[("Left",0,0),("Base",1,0),("Right",2,0),("Lid",3,0),("Back",1,1),("Front",1,-1)]   # named for where each ends up
cells={(c,r) for _,c,r in panels}
r3=lambda v:round(v,4)
C=[{"command":"parameters.add","params":{"name":"t","expression":f"{t} mm"}}]
for name,c,r in panels:
    x0,y0=c*pitch,r*pitch
    e=lambda dc,dr:mitre if (c+dc,r+dr) in cells else seam
    pts=[[r3(x0-e(-1,0)),r3(y0-e(0,-1))],[r3(x0+a+e(1,0)),r3(y0-e(0,-1))],[r3(x0+a+e(1,0)),r3(y0+a+e(0,1))],[r3(x0-e(-1,0)),r3(y0+a+e(0,1))]]
    C+=[{"command":"sketch.create","params":{"plane":"XY","offset":0,"name":name+"Sketch"}},
        {"command":"sketch.line","params":{"points":pts,"closed":True}},
        {"command":"sketch.finish","params":{}},
        {"command":"solid.extrude","params":{"sketch":name+"Sketch","distance":"t","taper":"-45 deg","name":name,"operation":"new","body_name":name}}]
# grooves: a slot as wide as the film between each two hinged panels squares off the bottom of their 45 degree edges.
# It runs g past the panel corners, which also clears the glued edges beside it and stops at the next flap
hinges=[]
for name,c,r in panels:
    for dc,dr in ((1,0),(0,1)):
        if (c+dc,r+dr) in cells: hinges.append((c*pitch,r*pitch,dc,[n for n,i,j in panels if (i,j) in ((c,r),(c+dc,r+dr))]))
def strip(x0,y0,dc,over,past):   # corner, length and width of a strip along a hinge: `over` into each panel, `past` its ends
    return ([r3(x0+a-over),r3(y0-past),0],r3(g+2*over),r3(a+2*past)) if dc else ([r3(x0-past),r3(y0+a-over),0],r3(a+2*past),r3(g+2*over))
for i,(x0,y0,dc,pair) in enumerate(hinges):
    q,L,W=strip(x0,y0,dc,0,g)
    C+=[{"command":"solid.box","params":{"length":L,"width":W,"height":"t","corner":q,"operation":"cut","targets":pair,"name":f"Groove{i+1}"}}]
panelcmds=list(C)
# hinge films: the full length of the panels, overlapping 1 mm into each
for i,(x0,y0,dc,pair) in enumerate(hinges):
    q,L,W=strip(x0,y0,dc,1,0)
    C+=[{"command":"solid.box","params":{"length":L,"width":W,"height":h,"corner":q,"operation":"new","body_name":f"Film{i+1}","name":f"Hinge{i+1}"}}]
C+=[{"command":"solid.combine","params":{"target":"Base","tools":[n for n,_,_ in panels if n!="Base"]+[f"Film{i+1}" for i in range(len(hinges))],"operation":"join","name":"Net"}},
    {"command":"body.rename","params":{"body":"Base","name":"Cube"}}]
C+=[{"command":"appearance.assign","params":{"bodies":["Cube"],"color":"#f2f2f2"}}]
face=[{"command":"body.print_face","params":{"body":"Cube","point":[r3(pitch+a/2),r3(a/2),0]}}]
chk=[{"command":"inspect.measure","params":{}},{"command":"inspect.thickness","params":{"min":1.0}}]
json.dump({"commands":C+face+chk},open('run_local.json','w'),separators=(',',':'))
ex=[{"command":"file.export_stl","params":{"path":"../print/folded-cube.stl","bodies":["Cube"],"lay_on_print_faces":True}},
    {"command":"file.export","params":{"path":"../cad/folded-cube.step","format":"step"}}]
json.dump({"commands":face+ex},open('export.json','w'),indent=1)
print(json.dumps(dict(hinges=len(hinges),net=[r3(4*a+3*g+2*seam),r3(3*a+2*g+2*seam)],panel=r3(a),glued_edge_reach=r3(seam),mitre_from=r3(mitre))))
# folded_check.json: the six panels as separate bodies with every film bent in its arc: each panel slides in by the film's
# width and turns 90 degrees about the arc's centre, R above the bed at the film's near end. The bent films are drawn too.
F=panelcmds
def bend(bodies,axis,slide,centre):   # slide first, then turn
    return [{"command":"solid.move","params":{"bodies":bodies,"translate":[r3(v) for v in slide]}},
            {"command":"solid.move","params":{"bodies":bodies,"axis":axis,"origin":[r3(v) for v in centre],"angle":"90 deg"}}]
def arc(name,box,size,base,axis):     # a quarter of a ring, R outside and R-h inside, from a block and two cylinders
    lo=[r3(v-(1 if d else 0)) for v,d in zip(base,axis)]
    cyl=lambda rad,op,n:{"command":"solid.cylinder","params":{"diameter":r3(2*rad),"height":r3(a+2),"base":lo,"axis":axis,"operation":op,"targets":[name],"name":name+n}}
    return [{"command":"solid.box","params":{"length":r3(size[0]),"width":r3(size[1]),"height":r3(size[2]),"corner":[r3(v) for v in box],"operation":"new","body_name":name,"name":name}},
            cyl(R,"intersect","Outside"),cyl(R-h,"cut","Inside")]
x1=pitch; x2=pitch+a   # the base runs from x1 to x2 and from 0 to a
F+=arc("FilmLid",[x2+pitch,0,0],[R,a,R],[x2+pitch,0,R],[0,1,0])+bend(["Lid"],[0,-1,0],[-g,0,0],[x2+pitch,0,R])
F+=bend(["Right","Lid","FilmLid"],[0,-1,0],[-g,0,0],[x2,0,R])+arc("FilmRight",[x2,0,0],[R,a,R],[x2,0,R],[0,1,0])
F+=bend(["Left"],[0,1,0],[g,0,0],[x1,0,R])+arc("FilmLeft",[x1-R,0,0],[R,a,R],[x1,0,R],[0,1,0])
F+=bend(["Back"],[1,0,0],[0,-g,0],[0,a,R])+arc("FilmBack",[x1,a,0],[a,R,R],[x1,a,R],[1,0,0])
F+=bend(["Front"],[-1,0,0],[0,g,0],[0,0,R])+arc("FilmFront",[x1,-R,0],[a,R,R],[x1,0,R],[1,0,0])
colors=dict(Left="#e0893a",Base="#f2f2f2",Right="#3a8ee0",Lid="#6cbf4b",Back="#c05bd0",Front="#e0c23a",**{f"Film{n}":"#555555" for n in ("Left","Right","Back","Front","Lid")})
F+=[{"command":"appearance.assign","params":{"bodies":[n],"color":col}} for n,col in colors.items()]
json.dump({"commands":F},open('folded_view.json','w'),separators=(',',':'))
json.dump({"commands":F+[{"command":"inspect.measure","params":{}},{"command":"inspect.interference","params":{}}]},open('folded_check.json','w'),separators=(',',':'))
