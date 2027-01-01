"""SolidCraft commands for the print-in-place folded cube (issue #31). Edit P, then run build.sh.
A flat cross of six square panels joined by thin hinge films at the bed. It prints flat, so every panel's
bed side has the plate's texture; folding the panels up closes the V grooves and puts that side outside.
Axes: z up, the bed at z=0. The base is the second of the row of four (left, base, right, lid); the front and back flaps sit on either side of it.
Writes run_local.json (the design plus checks) and export.json (print face and exports)."""
import json
P=dict(
    face=40.0,      # bed-side square of each panel (the cube comes out about face + gap on a side)
    t=2.0,          # panel thickness; every panel edge is cut at 45 degrees over its full thickness
    hinge_t=0.42,   # hinge film at the bed: slices as two 0.2 mm layers (0.4 mm would sit on CI's one-line limit)
    gap=0.8,        # width of the film left between two hinged panels, so it bends instead of snapping
    seam_clear=0.1, # at each glued (unhinged) edge: how far short of a perfect mitre the edge stops
    film_inset=1.0, # each hinge film stops this far short of the panel corners
)
a=P['face']; g=P['gap']; pitch=a+g
ext=round(g/2-P['seam_clear'],3)   # a glued edge reaches out this far, so it meets the corner the fold puts its neighbour at
# panels: (name, column, row); row of four along x, flaps above and below panel 1
panels=[("Left",0,0),("Base",1,0),("Right",2,0),("Lid",3,0),("Back",1,1),("Front",1,-1)]   # named for where each ends up
cells={(c,r) for _,c,r in panels}
r3=lambda v:round(v,3)
C=[{"command":"parameters.add","params":{"name":n,"expression":f"{P[n]} mm"}} for n in ('t','hinge_t')]
for name,c,r in panels:
    x0,y0=c*pitch,r*pitch
    e=lambda dc,dr:0 if (c+dc,r+dr) in cells else ext
    pts=[[r3(x0-e(-1,0)),r3(y0-e(0,-1))],[r3(x0+a+e(1,0)),r3(y0-e(0,-1))],[r3(x0+a+e(1,0)),r3(y0+a+e(0,1))],[r3(x0-e(-1,0)),r3(y0+a+e(0,1))]]
    C+=[{"command":"sketch.create","params":{"plane":"XY","offset":0,"name":name+"Sketch"}},
        {"command":"sketch.line","params":{"points":pts,"closed":True}},
        {"command":"sketch.finish","params":{}},
        {"command":"solid.extrude","params":{"sketch":name+"Sketch","distance":"t","taper":"-45 deg","name":name,
            **({"operation":"new","body_name":"Cube"} if name=="Left" else {"operation":"join","targets":["Cube"]})}}]
# hinge films: across each gap between two hinged panels, overlapping 1 mm into each
hinges=[]
for _,c,r in panels:
    for dc,dr in ((1,0),(0,1)):
        if (c+dc,r+dr) in cells: hinges.append((c,r,dc,dr))
fi=P['film_inset']
for i,(c,r,dc,dr) in enumerate(hinges):
    x0,y0=c*pitch,r*pitch
    if dc: corner=[r3(x0+a-1),r3(y0+fi)]; L,W=g+2,a-2*fi
    else:  corner=[r3(x0+fi),r3(y0+a-1)]; L,W=a-2*fi,g+2
    C+=[{"command":"solid.box","params":{"length":r3(L),"width":r3(W),"height":"hinge_t","corner":corner+[0],"operation":"join","targets":["Cube"],"name":f"Hinge{i+1}"}}]
C+=[{"command":"appearance.assign","params":{"bodies":["Cube"],"color":"#f2f2f2"}}]
face=[{"command":"body.print_face","params":{"body":"Cube","point":[r3(pitch+a/2),r3(a/2),0]}}]
chk=[{"command":"inspect.measure","params":{}},{"command":"inspect.thickness","params":{"min":1.0}}]
json.dump({"commands":C+face+chk},open('run_local.json','w'),separators=(',',':'))
ex=[{"command":"file.export_stl","params":{"path":"../print/folded-cube.stl","bodies":["Cube"],"lay_on_print_faces":True}},
    {"command":"file.export","params":{"path":"../cad/folded-cube.step","format":"step"}}]
json.dump({"commands":face+ex},open('export.json','w'),indent=1)
print(json.dumps(dict(hinges=len(hinges),net=[r3(4*a+3*g+2*ext),r3(3*a+2*g+2*ext)],cube_about=r3(a+g),glued_edge_reach=ext)))
# folded_check.json: the six panels as separate bodies, each turned 90 degrees up about the middle of its hinge gap
# at the bed (a sharp crease), to check that the cube closes with no panel running into another, and to draw it folded
F=[]
for cmd in C:
    p=cmd['params']
    if cmd['command']=='solid.extrude':
        F.append({"command":"solid.extrude","params":{**{k:v for k,v in p.items() if k not in ('operation','targets','body_name')},"operation":"new","body_name":p['name']}})
    elif cmd['command'] in ('parameters.add','sketch.create','sketch.line','sketch.finish'):
        F.append(cmd)
turn=lambda bodies,axis,origin:{"command":"solid.move","params":{"bodies":bodies,"axis":axis,"origin":origin,"angle":"90 deg"}}
F+=[turn(["Lid"],[0,-1,0],[r3(2*pitch+a+g/2),0,0]),
    turn(["Right","Lid"],[0,-1,0],[r3(pitch+a+g/2),0,0]),
    turn(["Left"],[0,1,0],[r3(a+g/2),0,0]),
    turn(["Back"],[1,0,0],[0,r3(a+g/2),0]),
    turn(["Front"],[-1,0,0],[0,r3(-g/2),0])]
colors=dict(Left="#e0893a",Base="#f2f2f2",Right="#3a8ee0",Lid="#6cbf4b",Back="#c05bd0",Front="#e0c23a")
F+=[{"command":"appearance.assign","params":{"bodies":[n],"color":col}} for n,col in colors.items()]
json.dump({"commands":F},open('folded_view.json','w'),separators=(',',':'))
json.dump({"commands":F+[{"command":"inspect.measure","params":{}},{"command":"inspect.interference","params":{}}]},open('folded_check.json','w'),separators=(',',':'))
