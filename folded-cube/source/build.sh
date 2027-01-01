#!/bin/sh
# Rebuilds every output of the folded cube from the source in this folder.
# Run scripts/setup.sh from the repo root first: this uses the pinned tools in its .venv.
set -eu
cd "$(dirname "$0")"
venv=../../.venv/bin
[ -x "$venv/solidcraft" ] || { echo "no .venv: run scripts/setup.sh from the repo root first" >&2; exit 1; }
py="$venv/python"; sc="$venv/solidcraft"; design=../cad/folded-cube.sc
$py build_cmds.py                  # run_local.json, export.json, geom.json, folded_check.json, folded_view.json (edit P in it)
$py fold_sim.py ../images/fold_sim.png   # bends the films and stops if an edge would stay open or a hinge would jam
$sc run run_local.json --save $design --json-out checks.json --results --quiet
# The rest only reads the design, so it runs side by side; each job's exit code is checked below.
jobs=
bg() { "$@" & jobs="$jobs $!"; }
plate() {
  $sc run export.json --in $design --script-relative --quiet &&
  $py make_plate.py ../print/folded-cube.stl ../print/folded-cube.3mf ../images/plate.png
}
folded() {
  $sc run folded_check.json --json-out folded.json --results --quiet && $py -c "
import json
r=json.load(open('folded.json'))
n=[q['count'] for q in r if 'interferences' in q]; b=[q['bodies'] for q in r if 'body_count' in q][-1]
size=[round(max(v['bbox']['max'][i] for v in b)-min(v['bbox']['min'][i] for v in b),2) for i in range(3)]
print('folded in CAD:',size,'mm, interferences:',n)
assert n==[0], f'folded panels run into each other: {n}'"
}
snap() { out=$1; shift; $sc snapshot "$@" --out ../images/$out.png --no-grid --no-axes --width 1000 --height 700 >/dev/null; }
bg plate
bg folded
bg snap flat --in $design --camera '{"target":[80,20,0],"yaw":-0.6,"pitch":0.75,"distance":260}'
bg snap hinge --in $design --section y=20 --camera '{"target":[39.6,20,1],"yaw":3.1416,"pitch":0,"distance":12}'
bg snap folded folded_view.json --camera '{"target":[60,20,20],"yaw":-0.7,"pitch":0.5,"distance":170}'
bg snap folded_open folded_view.json --section z=30 --camera '{"target":[60,20,15],"yaw":-0.7,"pitch":0.9,"distance":170}'
bad=0; for j in $jobs; do wait "$j" || bad=1; done
rm -f $design.bak                  # the CLI keeps the previous save beside the new one
[ $bad = 0 ] || { echo "build failed: see above" >&2; exit 1; }
echo "built; folded panels don't touch; check results are in source/checks.json, source/folded.json and source/fold_sim.json"
