#!/bin/sh
# Rebuilds every output of the photo board from the source in this folder.
# Run scripts/setup.sh from the repo root first: this uses the pinned tools in its .venv.
set -eu
cd "$(dirname "$0")"
venv=../../.venv/bin
[ -x "$venv/solidcraft" ] || { echo "no .venv: run scripts/setup.sh from the repo root first" >&2; exit 1; }
py="$venv/python"
sc="$venv/solidcraft"
$py gen_pattern.py                 # pattern.json: the black regions of each board (edit P in it for square size, marker ids, ticks)
$py build_cmds.py                  # batch_full.json (the design), run_local.json (design plus checks), export.json
$sc run run_local.json --save ../cad/photo-board.sc --json-out checks.json --results --quiet
$sc run export.json --in ../cad/photo-board.sc --script-relative --quiet
rm -f ../cad/photo-board.sc.bak    # the CLI keeps the previous save beside the new one
$py check_print.py                 # the exported patterns read as the right boards, at the right size
$py make_plate.py ../print ../images   # the 3MF plates for the P3C and their pictures
$py render.py                      # the pictures in images/
echo "built; check results are in source/checks.json"
