#!/bin/sh
# Rebuilds every output of the trash can handle mount from the source in this folder.
# Run scripts/setup.sh from the repo root first: this uses the pinned tools in its .venv.
set -eu
cd "$(dirname "$0")"
venv=../../.venv/bin
[ -x "$venv/solidcraft" ] || { echo "no .venv: run scripts/setup.sh from the repo root first" >&2; exit 1; }
py="$venv/python"; sc="$venv/solidcraft"; design=../cad/trash-can-handle-mount.sc
$py build_cmds.py                  # run_local.json, export.json, assembly_check.json, *_view.json (edit P in it)
$sc run run_local.json --save $design --json-out checks.json --results --quiet
$sc run export.json --in $design --script-relative --quiet
rm -f $design.bak                  # the CLI keeps the previous save beside the new one
$sc run assembly_check.json --in $design --json-out assembly.json --results --quiet
$py -c "
import json
for f in ('checks.json','assembly.json'):
    n=[r['count'] for r in json.load(open(f)) if 'interferences' in r]
    assert n==[0], f'{f}: parts interfere: {n}'"
$py make_plate.py ../print ../print/trash-can-handle-mount.3mf ../images/plate.png
snap() { out=$1; shift; $sc snapshot "$@" --in $design --out ../images/$out.png --no-grid --no-axes --width 1000 --height 700 >/dev/null; }
snap dino front_view.json --camera '{"target":[-8,0,-12],"yaw":3.1416,"pitch":0,"distance":85}'
snap in_place in_place_view.json --camera '{"target":[-8,0,-10],"yaw":2.65,"pitch":0.25,"distance":115}'
snap outside in_place_view.json --camera '{"target":[-4,0,-6],"yaw":0.55,"pitch":0.3,"distance":115}'
snap exploded exploded_view.json --camera '{"target":[-6,0,-10],"yaw":2.3,"pitch":0.3,"distance":140}'
snap section in_place_view.json --section x=0,flip --camera '{"target":[0,0,0],"yaw":1.5708,"pitch":0,"distance":45}'
echo "built; no interference; check results are in source/checks.json and source/assembly.json"
