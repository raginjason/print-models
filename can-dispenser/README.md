# Can dispenser

One-lane, front-loading fridge can dispenser for 7 x 12 oz cans (66 mm diameter). Cans roll back on the top shelf, around a curved channel at the back (no free fall), and forward to a curved 25 mm front lip. Three feet run side to side so it sits across a wire shelf.

- Size: about 274 mm deep, 133 mm wide, 128 mm tall (fits an 11.5 in deep fridge shelf)
- Shelves slope 2 degrees; walls and shelves are 3 mm with windows to save plastic
- Side walls stop at the top-row cans' centre line (half a can above the top shelf at the front); the back curve still reaches 5 mm above a can leaving the top shelf, so it can't hop out
- Two PLA parts, printed without supports on a 300 x 300 bed (Creality K1 Max):
  - Main part: left wall, both shelves, lip, back curve and feet; prints lying on the left wall
  - Right wall: flat 3 mm plate; a 1 mm tongue on the main part glues into its groove

![Render](images/iso.png)

## Files

- `print/can-dispenser.3mf`: both parts laid out side by side for slicing
- `print/*.stl`: one STL per part
- `cad/can-dispenser.sc`: SolidCraft design with feature history and parameters
- `cad/can-dispenser.step`: exact solid geometry for other CAD programs
- `source/`: Python that generates the side profile (`gen_profiles.py`) and the SolidCraft commands (`build_cmds.py`); `run_local.json` rebuilds the design with checks

## Rebuild

```sh
pip install shapely solidcraft
cd source
python3 gen_profiles.py   # writes profiles.json (edit the P dict for slope, can size, lip)
python3 build_cmds.py     # writes batch1.json
solidcraft run run_local.json --save can-dispenser.sc
```

`run_local.json` and `batch_full.json` are the commands as built; regenerate them from `batch1.json` after changing the profile.
