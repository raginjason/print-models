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
$py make_plate.py ../print ../print/can-dispenser.3mf ../images/plate.png   # all six parts on one plate
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/iso.png --view iso --width 1200 --height 800
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/front_side.png --view front --no-grid --width 1000 --height 600
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/front.png --view left --no-grid --width 900 --height 600
$sc snapshot --in ../cad/can-dispenser.sc --out ../images/top_shelf.png --view top --section z=99 --no-grid --width 1000 --height 700
$sc snapshot exploded_view.json --in ../cad/can-dispenser.sc --out ../images/exploded.png --no-axes --camera '{"target":[140,66,50],"yaw":-2.2,"pitch":0.55,"distance":520}' --width 1200 --height 800
$sc snapshot braces_view.json --in ../cad/can-dispenser.sc --out ../images/braces.png --no-axes --no-grid --camera '{"target":[100,70,5],"yaw":-2.0,"pitch":0.7,"distance":270}' --body FrontFoot:color=#e0893a --body BackFoot:color=#e0893a --body FrontTie:color=#3a8ee0 --body BackTie:color=#3a8ee0 --width 1200 --height 700
echo "built; check results are in source/checks.json"
