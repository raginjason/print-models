#!/bin/sh
# Rebuilds every output of the folded cube from the source in this folder.
# Run scripts/setup.sh from the repo root first: this uses the pinned tools in its .venv.
set -eu
cd "$(dirname "$0")"
venv=../../.venv/bin
[ -x "$venv/solidcraft" ] || { echo "no .venv: run scripts/setup.sh from the repo root first" >&2; exit 1; }
py="$venv/python"; sc="$venv/solidcraft"; design=../cad/folded-cube.sc
$py build_cmds.py                  # run_local.json, export.json, folded_check.json, folded_view.json (edit P in it)
$sc run run_local.json --save $design --json-out checks.json --results --quiet
$sc run export.json --in $design --script-relative --quiet
rm -f $design.bak                  # the CLI keeps the previous save beside the new one
$sc run folded_check.json --json-out folded.json --results --quiet
$py -c "
import json
n=[r['count'] for r in json.load(open('folded.json')) if 'interferences' in r]
assert n==[0], f'folded panels run into each other: {n}'"
$py make_plate.py ../print/folded-cube.stl ../print/folded-cube.3mf ../images/plate.png
snap() { out=$1; shift; $sc snapshot "$@" --out ../images/$out.png --no-grid --no-axes --width 1000 --height 700 >/dev/null; }
snap flat --in $design --camera '{"target":[81,20,0],"yaw":-0.6,"pitch":0.75,"distance":260}'
snap hinge --in $design --section y=20 --camera '{"target":[40.4,20,1],"yaw":3.1416,"pitch":0,"distance":12}'
snap folded folded_view.json --camera '{"target":[61,20,20],"yaw":-0.7,"pitch":0.5,"distance":170}'
snap folded_open folded_view.json --section z=30 --camera '{"target":[61,20,15],"yaw":-0.7,"pitch":0.9,"distance":170}'
echo "built; folded panels don't touch; check results are in source/checks.json and source/folded.json"
