#!/bin/sh
# Rebuilds every output of the can dispenser from the source in this folder.
# Run scripts/setup.sh from the repo root first: this uses the pinned tools in its .venv.
set -eu
cd "$(dirname "$0")"
venv=../../.venv/bin
[ -x "$venv/solidcraft" ] || { echo "no .venv: run scripts/setup.sh from the repo root first" >&2; exit 1; }
py="$venv/python"
sc="$venv/solidcraft"
$py gen_profiles.py                # profiles.json: the side-view outlines (edit P in it for slope, can size, lip, rails, ties, ribs)
$py build_cmds.py                  # batch_full.json (the design), run_local.json (design plus checks), export.json
$sc run run_local.json --save ../cad/can-dispenser.sc --json-out checks.json --results --quiet
$sc run export.json --in ../cad/can-dispenser.sc --script-relative --quiet
rm -f ../cad/can-dispenser.sc.bak    # the CLI keeps the previous save beside the new one
$py make_plate.py ../print ../print/can-dispenser.3mf ../images/plate.png   # all eight parts on one plate
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/iso.png --view iso --no-grid --width 900 --height 600
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/front_side.png --view front --no-grid --width 1000 --height 600
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/front.png --view left --no-grid --width 900 --height 600
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/top_shelf.png --view top --section z=99 --no-grid --width 1000 --height 700
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/hook_tabs.png --camera '{"target":[125,66,40],"yaw":-2.3,"pitch":-0.35,"distance":400}' --no-grid --width 1000 --height 650   # from below and behind
echo "built; check results are in source/checks.json"
