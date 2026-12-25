# Can dispenser

One-lane, front-loading fridge can dispenser for 7 x 12 oz cans (66 mm diameter). Cans roll back on the top shelf, down an angled channel at the back that slows them, and forward to a curved 25 mm front lip. Feet run side to side so it sits across a wire shelf, and a hook bar under it catches the shelf's cross-wire so it can't slide off.

- Size: about 282 mm deep, 139 mm wide, 132 mm tall at the front (fits an 11.5 in deep fridge shelf)
- Shelves slope 2 degrees; walls are 3 mm with windows to save plastic
- The top rail sits 3 mm above the top-row cans' centre line and follows the shelf's slope (132 mm high at the front, 126 mm where the shelf ends); the back curve still reaches 5 mm above a can leaving the top shelf, so it can't hop out
- Slows the can at the back: under the top shelf the back is a face 40 degrees off vertical with a 3 mm pocket at its foot, not a round curve. The can lands in the corner and loses about half its speed, so it doesn't jump the lip. Keep the corner radius under the can's 33 mm, and don't make the pocket deeper or the shelves flatter without checking that cans still feed: a square back or a 4 to 5 mm pocket can stall them. The rails are 5 mm thick there
- Hooks on the shelf: two 8 mm wide tabs reach 10 mm below the hook bar, 100.8 mm apart, between the shelf's long wires and behind its cross-wire. They fit a shelf with long wires 16.8 mm apart and a cross-wire under them about 145 mm behind the front edge; the rack then stops about 10 mm behind that edge. For another shelf change `wire_pitch`, `tab_pitches`, `tab_drop` and the second pair in `feet`
- A 6 mm guide rib runs along each wall at can-centre height, 1.2 mm proud; along the top shelf it forms the top rail, then it follows the back channel and along the bottom shelf, so cans stay square (124.6 mm between ribs for a 122.7 mm can) and their rims can't catch on the window edges
- Easy to grab: the top shelf has a 100 mm wide V notch at its front (sides at 45 degrees) that trims the front of each top rail, so a hand fits over the front can; a 7th can loaded on the top shelf still rests on the rails beside the notch. The middle of the lane is open, so a thumb reaches under the front can at the lip with no notch
- Seven flat PLA parts, all on one 300 x 300 plate (Creality K1 Max), no supports, tallest part 23 mm:
  - Left and right walls: each lies on its outer face. Rails reach 20 mm in from each wall, just past the can's top shoulder, so cans roll on their body; the middle of the lane is open, so a can is easy to grab at the front
  - Front foot (1) and back foot (4): two bars that run across the lane under the rails. Each wall has a stub at each foot that drops into a pocket at the foot's end (glue it)
  - Hook bar (3): a bar between the feet with the two hook tabs. It fits the walls like the feet do, and prints on its back face (glue it)
  - Back tie (5): a bar behind the back curve near the top; its tenons go through a hole in each wall (glue it)
  - Front tie (2): a bar between the two rows of cans, under the front of the top shelf; its tenons go through a hole in each wall and stiffen the walls where there is no shelf to join them (glue it)
- Foolproof assembly: every joint is keyed, so each cross piece fits only its own spot, and a wrong piece won't go in. The front foot's stubs have a centre tongue and the back foot's have two end prongs; the hook bar's are short and plain; the back tie's tenons are an upside-down T and the front tie's are an upright T, so the two ties can't swap. Each cross piece is the same at both ends, so it goes in either way round. Each piece has its number (1 to 5, front to back) debossed on its top (the hook bar's is on its front), and the same number is debossed on each wall's inner face next to its socket
- Built to the FDM modeling rules in AGENTS.md: every edge on the bed has a 0.6 mm 45 degree chamfer to hide the first layer's flare, and the glued joints (stubs in pockets, tenons in holes) have 0.2 mm clearance per side (`clear` and `bed_ch` in `source/gen_profiles.py`)
- About 291 g of PLA if printed solid (1.24 g/cm³), less at normal infill

![Render](images/iso.png)

![Front](images/front.png)

![The five cross pieces, numbered 1 to 5 front to back](images/braces.png)

![Exploded: each number on a cross piece matches the number beside its socket on the walls](images/exploded.png)

![Top shelf from above, with the grab notch](images/top_shelf.png)

![From below, with the hook tabs](images/hook_tabs.png)

![Plate](images/plate.png)

## Assembly

1. Dry fit first: lay one wall on its outer face and push each numbered piece into the socket with the same number beside it (1 and 4 are the feet, 3 the hook bar with its tabs down, 2 and 5 the ties). A piece that won't go in is in the wrong socket.
2. Glue the five pieces into that wall, then put the other wall on, matching the numbers again.
3. Check it sits square on a flat surface while the glue sets.

## Putting it on the shelf

1. Hold the rack about 20 mm above the shelf with its front near the shelf's front edge, and lower it so both tabs drop between the long wires, behind the cross-wire.
2. Pull it gently forward: it should stop with its front about 10 mm behind the shelf's edge. If it keeps sliding, the tabs are in front of the cross-wire.

## Files

- `print/can-dispenser.3mf`: all seven parts laid flat on one 300 x 300 plate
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

1. `gen_profiles.py` draws the side-view outlines (edit the `P` dict for slope, can size, lip, back channel, hook tabs, rails, ties, guide ribs and the grab notch).
2. `build_cmds.py` writes `batch_full.json` (the design), `run_local.json` (design plus checks) and `export.json` (print faces and exports).
3. The SolidCraft CLI (the version pinned in `requirements.txt`) builds and checks the design, saves `cad/can-dispenser.sc` and exports one STL per part, laid on its print face, and the STEP.
4. `make_plate.py` lays the seven parts out on one 300 x 300 plate, writes the 3MF and draws `images/plate.png`, and `solidcraft snapshot` draws the renders.
