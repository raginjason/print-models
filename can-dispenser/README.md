# Can dispenser

One-lane, front-loading fridge can dispenser for 7 x 12 oz cans (66 mm diameter). Cans roll back on the top shelf, around a curved channel at the back (no free fall), and forward to a curved 25 mm front lip. Feet run side to side so it sits across a wire shelf.

- Size: about 282 mm deep, 139 mm wide, 132 mm tall at the front (fits an 11.5 in deep fridge shelf)
- Shelves slope 2 degrees; walls are 3 mm with windows to save plastic
- The top rail sits 3 mm above the top-row cans' centre line and follows the shelf's slope (132 mm high at the front, 126 mm where the shelf ends); the back curve still reaches 5 mm above a can leaving the top shelf, so it can't hop out
- A 6 mm guide rib runs along each wall at can-centre height, 1.2 mm proud; along the top shelf it forms the top rail, then it runs round the back curve and along the bottom shelf, so cans stay square (124.6 mm between ribs for a 122.7 mm can) and their rims can't catch on the window edges
- Easy to grab: the top shelf has a 100 mm wide V notch at its front (sides at 45 degrees) that trims the front of each top rail, so a hand fits over the front can; a 7th can loaded on the top shelf still rests on the rails beside the notch. The middle of the lane is open, so a thumb reaches under the front can at the lip with no notch
- Eight flat PLA parts, all on one 300 x 300 plate (Creality K1 Max), no supports, tallest part 26 mm:
  - Left and right walls: each lies on its outer face. Rails reach 20 mm in from each wall, just past the can's top shoulder, so cans roll on their body; the middle of the lane is open, so a can is easy to grab at the front
  - Four foot ties: bars that run across the lane under the rails. Each wall has a stub at each foot that drops into a slot at the tie's end (glue it)
  - Back tie: a bar behind the back curve near the top; its tenons go through a square hole in each wall (glue it)
  - Front tie: a bar between the two rows of cans, under the front of the top shelf; its tenons go through a hole in each wall and stiffen the walls where there is no shelf to join them (glue it)
- Built to the FDM modeling rules in AGENTS.md: every edge on the bed has a 0.6 mm 45 degree chamfer to hide the first layer's flare, and the glued joints (stubs in slots, tenons in holes) have 0.2 mm clearance per side (`clear` and `bed_ch` in `source/gen_profiles.py`)
- About 268 g of PLA if printed solid (1.24 g/cm³), less at normal infill

![Render](images/iso.png)

![Front](images/front.png)

![Top shelf from above, with the grab notch](images/top_shelf.png)

![Plate](images/plate.png)

## Assembly

1. Glue the four foot ties into the stubs of one wall (each tie fits only one foot: they have different heights), then the back tie's and front tie's tenons into that wall's holes.
2. Put the other wall on: its stubs into the other ends of the ties and the back tie's and front tie's tenons through its holes.
3. Check it sits square on a flat surface while the glue sets.

## Files

- `print/can-dispenser.3mf`: all eight parts laid flat on one 300 x 300 plate
- `print/*.stl`: one STL per part, lying on its print face
- `cad/can-dispenser.sc`: SolidCraft design with feature history and parameters (`rail` sets how far the rails reach in)
- `cad/can-dispenser.step`: exact solid geometry for other CAD programs
- `source/`: the scripts that generate everything above (see Rebuild)

## Rebuild

```sh
scripts/setup.sh            # from the repo root, once: the pinned tools in .venv (see DEVELOPMENT.md)
can-dispenser/source/build.sh
```

`build.sh` regenerates every file in `print/`, `cad/` and `images/` from the scripts in `source/`. The same source gives the same files, except the model cache inside the `.sc`, which `solidcraft textconv` leaves out of a diff:

1. `gen_profiles.py` draws the side-view outlines (edit the `P` dict for slope, can size, lip, rails, ties, guide ribs and the grab notch).
2. `build_cmds.py` writes `batch_full.json` (the design), `run_local.json` (design plus checks) and `export.json` (print faces and exports).
3. The SolidCraft CLI (the version pinned in `requirements.txt`) builds and checks the design, saves `cad/can-dispenser.sc` and exports one STL per part, laid on its print face, and the STEP.
4. `make_plate.py` lays the eight parts out on one 300 x 300 plate, writes the 3MF and draws `images/plate.png`, and `solidcraft snapshot` draws the renders.
