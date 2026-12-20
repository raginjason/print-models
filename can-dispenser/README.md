# Can dispenser

One-lane, front-loading fridge can dispenser for 7 x 12 oz cans (66 mm diameter). Cans roll back on the top shelf, around a curved channel at the back (no free fall), and forward to a curved 25 mm front lip. Three feet run side to side so it sits across a wire shelf.

- Size: about 274 mm deep, 133 mm wide, 132 mm tall at the front (fits an 11.5 in deep fridge shelf)
- Shelves slope 2 degrees; walls and shelves are 3 mm with windows to save plastic
- The top rail sits 3 mm above the top-row cans' centre line and follows the shelf's slope (132 mm high at the front, 126 mm where the shelf ends); the back curve still reaches 5 mm above a can leaving the top shelf, so it can't hop out
- A 6 mm guide rib runs along each wall at can-centre height, 1.2 mm proud; along the top shelf it forms the top rail, then it runs round the back curve and along the bottom shelf, so cans stay square (124.6 mm between ribs for a 122.7 mm can) and their rims can't catch on the window edges
- Easy to grab: the front lip has a notch in the middle (16 mm flat floor 21 mm up, sides at 45 degrees) so a thumb reaches under the front can, and the top shelf has a 100 mm wide V notch at its front, so a hand fits over the front can; the lip keeps its full 25 mm at the sides, and a 7th can loaded on the top shelf still rests on the shelf beside the notch
- Plastic: about 412 g of PLA if printed solid (1.24 g/cm³), less at normal infill
- Two PLA parts, printed without supports on a 300 x 300 bed (Creality K1 Max):
  - Main part: left wall, both shelves, lip, back curve and feet; prints lying on the left wall
  - Right wall: flat 3 mm plate; a 1 mm tongue on the main part glues into its groove

![Render](images/iso.png)

![Front, with the thumb notch](images/front.png)

![Top shelf from above, with the grab notch](images/top_shelf.png)

## Files

- `print/can-dispenser.3mf`: both parts laid out side by side for slicing
- `print/*.stl`: one STL per part
- `cad/can-dispenser.sc`: SolidCraft design with feature history and parameters
- `cad/can-dispenser.step`: exact solid geometry for other CAD programs
- `source/`: Python that generates the side profile (`gen_profiles.py`) and the SolidCraft commands (`build_cmds.py`); `run_local.json` rebuilds the design with checks

## Rebuild

```sh
scripts/setup.sh            # from the repo root, once: the pinned tools in .venv (see DEVELOPMENT.md)
can-dispenser/source/build.sh
```

`build.sh` regenerates every file in `print/`, `cad/` and `images/` from the scripts in `source/`. The same source gives the same files, except the model cache inside the `.sc`, which `solidcraft textconv` leaves out of a diff:

1. `gen_profiles.py` draws the side-view outlines (edit the `P` dict for slope, can size, lip, guide ribs and the grab and thumb notches).
2. `build_cmds.py` writes `batch_full.json` (the design), `run_local.json` (design plus checks) and `export.json` (print faces and exports).
3. The SolidCraft CLI (the version pinned in `requirements.txt`) builds and checks the design, saves `cad/can-dispenser.sc` and exports the STLs, the 3MF and the STEP, each part laid on its print face.
4. `layout_3mf.py` sets the two parts side by side on the plate, and `solidcraft snapshot` draws the renders.
