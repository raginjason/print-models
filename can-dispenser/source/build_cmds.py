import json
# Writes batch_full.json (the design), run_local.json (the design plus checks) and export.json
# (print faces and the files in print/ and cad/, run on the saved design) from profiles.json.
# Volumes printed are before the shelf vents.
d=json.load(open('profiles.json'))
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
c=[{"command":"parameters.add","params":{"name":"wall","expression":"3 mm"}},
   {"command":"parameters.add","params":{"name":"lane","expression":"127 mm"}},
   {"command":"parameters.add","params":{"name":"tongue","expression":"1 mm"}},
   {"command":"parameters.add","params":{"name":"clear","expression":"0.15 mm"}},
   {"command":"parameters.add","params":{"name":"rib","expression":"%g mm" % d['P']['rib_t']}}]
c+=sk("WallSketch",d['wall'])
c+=[{"command":"solid.extrude","params":{"sketch":"WallSketch","distance":"wall","operation":"new","name":"LeftWall","body_name":"Dispenser"}}]
c+=sk("MembersSketch",d['members'])
c+=[{"command":"solid.extrude","params":{"sketch":"MembersSketch","start_offset":"wall","distance":"lane","operation":"join","targets":["Dispenser"],"name":"Members"}}]
c+=sk("TongueSketch",d['tongue'])
c+=[{"command":"solid.extrude","params":{"sketch":"WallSketch","start_offset":"wall + lane","distance":"wall","operation":"new","name":"RightWallBody","body_name":"RightWall"}},
    {"command":"solid.extrude","params":{"sketch":"MembersSketch","start_offset":"wall + lane","distance":"tongue + clear","operation":"cut","targets":["RightWall"],"name":"Pocket"}},
    {"command":"solid.extrude","params":{"sketch":"TongueSketch","start_offset":"wall + lane","distance":"tongue","operation":"join","targets":["Dispenser"],"name":"Tongue"}}]
# guide ribs (issue #1): one bar on each wall along the can-centre path, wall + rib deep, so it crosses the windows
c+=sk("RibSketch",d['ribs'])
c+=[{"command":"solid.extrude","params":{"sketch":"RibSketch","distance":"wall + rib","operation":"join","targets":["Dispenser"],"name":"LeftGuideRib"}},
    {"command":"solid.extrude","params":{"sketch":"RibSketch","start_offset":"wall + lane - rib","distance":"rib + wall","operation":"join","targets":["RightWall"],"name":"RightGuideRib"}}]
# diamond vents in the shelves
def vents(name, offset, quads, feat):
    p={"plane":"XY","name":name}
    if offset: p["offset"]=offset
    v=[{"command":"sketch.create","params":p}]
    v+=[{"command":"sketch.line","params":{"points":[[x-28,66.5],[x,38.5],[x+28,66.5],[x,94.5]],"closed":True}} for x in quads]
    v+=[{"command":"sketch.constraint.fix","params":{"entities":[f"l{i}" for i in range(1,4*len(quads)+1)],"fixed":True}},
        {"command":"sketch.finish","params":{}},
        {"command":"solid.extrude","params":{"sketch":name,"distance":20,"operation":"cut","targets":["Dispenser"],"name":feat}}]
    return v
c+=vents("BottomVentSketch",None,[78,157],"BottomShelfVents")
# easier to grab (issue #2): a V notch in the middle of the top shelf's front, so a hand fits over the
# front can, and a notch in the middle of the front lip, so a thumb reaches under it. Every edge of both
# runs at 45 degrees or is flat, so the main part still prints on its left wall without supports, and
# both stay inside the lane, clear of the guide ribs; the lip keeps its full 25 mm at the sides.
G=d['P']; yc=3+127/2
def cut(name, plane, offset, pts, dist, feat):
    return [{"command":"sketch.create","params":{"plane":plane,"offset":offset,"name":name}},
            {"command":"sketch.line","params":{"points":[[round(a,2),round(b,2)] for a,b in pts],"closed":True}},
            {"command":"sketch.constraint.fix","params":{"entities":[f"l{i}" for i in range(1,len(pts)+1)],"fixed":True}},
            {"command":"sketch.finish","params":{}},
            {"command":"solid.extrude","params":{"sketch":name,"distance":dist,"operation":"cut","targets":["Dispenser"],"name":feat}}]
# top shelf, seen from above (x back, y across): open grab_w wide at the shelf's front, closing at 45 degrees
gx=G['x_top_front']-3; h=G['grab_w']/2
c+=cut("GrabSketch","XY","80 mm",[(20,yc-h),(gx,yc-h),(gx+h,yc),(gx,yc+h),(20,yc+h)],25,"GrabNotch")
c+=vents("TopVentSketch","80 mm",[158],"TopShelfVents")    # the front top vent (x=90) sat where the grab notch now is
# front lip, seen from the front (y across, z up): flat floor thumb_w wide at thumb_floor, sides at 45 degrees
f=G['thumb_floor']; b=G['thumb_w']/2; top=60
c+=cut("ThumbSketch","YZ","-5 mm",[(yc-b,f),(yc+b,f),(yc+b+top-f,top),(yc-b-top+f,top)],30,"ThumbNotch")
checks=[{"command":"inspect.measure","params":{}},{"command":"inspect.interference","params":{}},
        {"command":"inspect.thickness","params":{"min":2.5}},
        {"command":"body.print_face","params":{"body":"Dispenser","point":[100,0,11]}},
        {"command":"body.print_face","params":{"body":"RightWall","point":[100,133,11]}},
        {"command":"body.print_faces","params":{}}]
i=d['info']
rt=d['P']['rib_t']
# rib volume added = rib area * rib + the rib's area that lies over windows * wall
vd=i['wall_area']*3+i['members_area']*127+i['tongue_area']*1+i['rib_area']*rt+i['rib_over_windows']*3
vr=i['wall_area']*3-i['members_area']*1.15+i['rib_area']*rt+i['rib_over_windows']*3
json.dump({"commands":c},open('batch_full.json','w'),separators=(',',':'))
json.dump({"commands":c+checks},open('run_local.json','w'),separators=(',',':'))
# print faces: the main part lies on its left wall's outer face, the right wall on its outer face
faces=[{"command":"body.print_face","params":{"body":"Dispenser","point":[100,0,11]}},
       {"command":"body.print_face","params":{"body":"RightWall","point":[100,133,11]}}]
exports=[{"command":"file.export_stl","params":{"path":"../print/can-dispenser-main.stl","bodies":["Dispenser"],"lay_on_print_faces":True}},
         {"command":"file.export_stl","params":{"path":"../print/can-dispenser-right-wall.stl","bodies":["RightWall"],"lay_on_print_faces":True}},
         {"command":"file.export_3mf","params":{"path":"../print/can-dispenser.3mf","lay_on_print_faces":True}},
         {"command":"file.export","params":{"path":"../cad/can-dispenser.step","format":"step"}}]
json.dump({"commands":faces+exports},open('export.json','w'),indent=1)
print(len(json.dumps(c,separators=(',',':'))), round(vd,1), round(vr,1), round(vd+vr,1), i['wall_bounds'])
