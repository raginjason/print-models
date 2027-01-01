# Folded cube

A cube that prints flat as one piece and folds up, so all six outside faces have the build plate's texture. It's a test of print-in-place hinges: six square panels in a cross, joined by thin hinge films at the bed.

- Size: folds to a cube about 40.8 mm on a side (40 mm panels plus the 0.8 mm hinge gap). Flat it is 163 x 122 x 2 mm, so it fits both the P3C and the K1 Max
- Panels are 2 mm thick, and every panel edge is cut at 45 degrees over its full thickness. Folding closes those V grooves, so the edges mitre into the corners with the textured side outside and the smooth side inside
- Five hinges: a 0.42 mm film at the bed (two 0.2 mm layers), left 0.8 mm wide between the panels so it bends rather than snaps. Each film stops 1 mm short of the panel corners
- The seven edges with no hinge are glued. Each reaches 0.3 mm past its panel, so it meets its neighbour's corner and leaves a 0.1 mm glue gap (`seam_clear`)
- One PLA part, no supports, about 22 g printed solid (1.24 g/cm³), less at normal infill. The 3MF declares White PLA; pick another filament in the slicer to change it
- No bed chamfer on the outside edges (AGENTS.md rule 9): the outside faces are the point of the print, and the 45 degree edge cuts already keep the first layer's flare off the seams

![Flat, as printed](images/flat.png)

![Folded](images/folded.png)

![Folded, cut open at 30 mm: the mitred walls and the base](images/folded_open.png)

![A hinge in section: the film at the bed between two 45 degree edges](images/hinge.png)

![Plate](images/plate.png)

## Printing

1. Print on a textured plate at 0.2 mm layers, so each hinge is exactly two layers. A thicker first layer or 0.28 mm layers makes the film one layer, which tears.
2. Let it cool, then peel it off the plate in one piece, slowly, so the films don't tear.

## Folding

1. Lay it textured side down. The middle panel of the row of four is the base.
2. Fold the four panels around the base up to 90 degrees, one at a time and slowly. PLA films can crack if you snap them; a few seconds of warm air from a hair dryer on a hinge makes it bend easier.
3. Fold the lid (the panel at the end of the row) over the top.
4. Put a thin line of CA glue on the seven edges with no hinge, close the cube and hold it for a minute.

## Files

- `print/folded-cube.3mf`: the net in the middle of a 300 x 300 plate, White PLA declared
- `print/folded-cube.stl`: the net, lying on its bed face
- `cad/folded-cube.sc`: SolidCraft design with feature history and parameters (`t`, `hinge_t`)
- `cad/folded-cube.step`: exact solid geometry for other CAD programs
- `source/`: the scripts that generate everything above (see Rebuild). `P` in `build_cmds.py` sets the panel size, thickness, hinge film and gaps

## Rebuild

```sh
scripts/setup.sh            # from the repo root, once: the pinned tools in .venv (see DEVELOPMENT.md)
folded-cube/source/build.sh
```

The build also folds a copy of the six panels up 90 degrees about the middle of each hinge gap (`source/folded_check.json`) and stops if any two run into each other.
