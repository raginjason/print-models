import json
d=json.load(open('profiles.json'))
def sk(name, rings):
    cmds=[{"command":"sketch.create","params":{"plane":"XZ","name":name}}]
    n=0
    for r in rings:
        cmds.append({"command":"sketch.line","params":{"points":[[round(x,2),round(-z,2)] for x,z in r],"closed":True}})
        n+=len(r)
    cmds.append({"command":"sketch.constraint.fix","params":{"entities":[f"l{i}" for i in range(1,n+1)],"fixed":True}})
    cmds.append({"command":"sketch.finish","params":{}})
    return cmds
c=[{"command":"parameters.add","params":{"name":"wall","expression":"3 mm"}},
   {"command":"parameters.add","params":{"name":"lane","expression":"127 mm"}},
   {"command":"parameters.add","params":{"name":"tongue","expression":"1 mm"}},
   {"command":"parameters.add","params":{"name":"clear","expression":"0.15 mm"}}]
c+=sk("WallSketch",d['wall'])
c+=[{"command":"solid.extrude","params":{"sketch":"WallSketch","distance":"wall","operation":"new","name":"LeftWall","body_name":"Dispenser"}}]
c+=sk("MembersSketch",d['members'])
c+=[{"command":"solid.extrude","params":{"sketch":"MembersSketch","start_offset":"wall","distance":"lane","operation":"join","targets":["Dispenser"],"name":"Members"}}]
c+=sk("TongueSketch",d['tongue'])
c+=[{"command":"solid.extrude","params":{"sketch":"WallSketch","start_offset":"wall + lane","distance":"wall","operation":"new","name":"RightWallBody","body_name":"RightWall"}},
    {"command":"solid.extrude","params":{"sketch":"MembersSketch","start_offset":"wall + lane","distance":"tongue + clear","operation":"cut","targets":["RightWall"],"name":"Pocket"}},
    {"command":"solid.extrude","params":{"sketch":"TongueSketch","start_offset":"wall + lane","distance":"tongue","operation":"join","targets":["Dispenser"],"name":"Tongue"}}]
i=d['info']
vd=i['wall_area']*3+i['members_area']*127+i['tongue_area']*1
vr=i['wall_area']*3-i['members_area']*1.15
json.dump({"commands":c},open('batch1.json','w'),separators=(',',':'))
print(len(json.dumps(c,separators=(',',':'))), round(vd,1), round(vr,1), round(vd+vr,1), i['wall_bounds'])
