#!/bin/sh
# Rebuilds every output of the caliper case from build_cmds.py.
# Run scripts/setup.sh from the repo root first: this uses the pinned tools in its .venv.
set -eu
cd "$(dirname "$0")"
venv=../../.venv/bin
[ -x "$venv/solidcraft" ] || { echo "no .venv: run scripts/setup.sh from the repo root first" >&2; exit 1; }
sc="$venv/solidcraft"
$venv/python build_cmds.py         # design.json, check.json, export.json, contents.json and the view scripts
$sc run design.json --save ../cad/caliper-case.sc --quiet
rm -f ../cad/caliper-case.sc.bak   # the CLI keeps the previous save beside the new one
# the rest only reads the saved design, so it runs side by side
pids=
bg() { "$@" & pids="$pids $!"; }
bg $sc run check.json --in ../cad/caliper-case.sc --json-out checks.json --results --quiet
bg $sc run contents.json --in ../cad/caliper-case.sc --json-out fit.json --results --quiet
bg $sc run export.json --in ../cad/caliper-case.sc --script-relative --quiet
shot() { out=$1; shift; bg $sc snapshot "$@" --in ../cad/caliper-case.sc --out "../images/$out.png" --no-grid --no-axes; }
shot closed --camera '{"target":[123,44,12],"yaw":-0.45,"pitch":0.55,"distance":300}' --width 1200 --height 700
shot lid_text --camera '{"target":[123,44,29],"yaw":0,"pitch":1.4,"distance":205}' --width 1200 --height 600
shot open open_view.json --camera '{"target":[123,62,35],"yaw":-0.35,"pitch":0.8,"distance":330}' --width 1200 --height 850
shot top flat_view.json --camera '{"target":[123,94,20],"yaw":0,"pitch":1.5707,"distance":310}' --width 1200 --height 950
shot lid_columns --camera '{"target":[226,44,29],"yaw":0,"pitch":1.5707,"distance":100}' --width 1000 --height 1000
shot plaque open_view.json --camera '{"target":[36,103,62],"yaw":0,"pitch":0.436,"distance":115}' --width 1200 --height 1000
shot exploded exploded_view.json --camera '{"target":[123,62,58],"yaw":-0.4,"pitch":0.5,"distance":390}' --width 1200 --height 950
shot scoops open_view.json --camera '{"target":[108,52,14],"yaw":-0.35,"pitch":0.95,"distance":150}' --width 1200 --height 800
shot latch --section x=52 --camera '{"target":[52,2,15],"yaw":1.5708,"pitch":0,"distance":60}' --width 900 --height 700
for p in $pids; do wait "$p"; done
$venv/python make_plate.py
echo "built; check results are in source/checks.json (the case) and source/fit.json (with the contents)"
