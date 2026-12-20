# Can dispenser

One-lane, front-loading fridge can dispenser for 7 x 12 oz cans (66 mm diameter). Cans roll back on the top shelf, around a curved channel at the back (no free fall), and forward to a curved 25 mm front lip. Feet run side to side so it sits across a wire shelf.

- Size: about 283 mm deep, 139 mm wide, 128 mm tall (fits an 11.5 in deep fridge shelf)
- Shelves slope 2 degrees; walls are 3 mm with windows to save plastic
- Side walls stop at the top-row cans' centre line (half a can above the top shelf at the front); the back curve still reaches 5 mm above a can leaving the top shelf, so it can't hop out
- Seven flat PLA parts, all on one 300 x 300 plate (Creality K1 Max), no supports, tallest part 33 mm:
  - Left and right walls: each lies on its outer face. Rails stand 30 mm in from each wall and carry the can ends; the middle of the lane is open, so a can is easy to grab at the front
  - Four foot ties: bars that run across the lane under the rails. Each wall has a stub at each foot that drops into a slot at the tie's end (glue it)
  - Back tie: a bar behind the back curve near the top; its tenons go through a square hole in each wall (glue it)
- About 290 g of PLA solid volume

![Render](images/iso.png)

![Plate](images/plate.png)

## Assembly

1. Glue the four foot ties into the stubs of one wall (each tie fits only one foot: they have different heights), then the back tie's tenon into that wall's lug.
2. Put the other wall on: its stubs into the other ends of the ties and the back tie's tenon through its lug.
3. Check it sits square on a flat surface while the glue sets.

## Files

- `print/can-dispenser.3mf`: all seven parts laid flat on one 300 x 300 plate
- `print/*.stl`: one STL per part, lying on its print face
- `cad/can-dispenser.sc`: SolidCraft design with feature history and parameters (`rail` sets how far the rails reach in)
- `cad/can-dispenser.step`: exact solid geometry for other CAD programs
- `source/`: Python that generates the side profile (`gen_profiles.py`), the SolidCraft commands (`build_cmds.py`), the plate layout (`make_plate.py`) and the render (`render_iso.py`)

## Rebuild

Set up the pinned build tools once from the repo root (see [DEVELOPMENT.md](../DEVELOPMENT.md)), then build from `source/`:

```sh
scripts/setup.sh
cd can-dispenser/source
../../.venv/bin/python gen_profiles.py   # writes profiles.json (edit the P dict for slope, can size, lip, rails, ties)
../../.venv/bin/python build_cmds.py     # writes batch1.json (the build) and run_local.json (build plus checks)
../../.venv/bin/solidcraft run run_local.json --save can-dispenser.sc --out can-dispenser.step
```

To make the print files, export each body as an STL laid on its print face (`file.export` with `bodies` and `lay_on_print_faces: true`) into a folder, then:

```sh
../../.venv/bin/python make_plate.py STL_FOLDER can-dispenser.3mf plate.png
```

`batch_full.json` is the build as committed (the same commands as `batch1.json`).
