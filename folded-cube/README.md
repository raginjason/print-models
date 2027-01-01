# Folded cube

A cube that prints flat as one piece and folds up, so all six outside faces have the build plate's texture. It's a test of print-in-place hinges: six square panels in a cross, joined by thin hinge films at the bed.

- Size: folds to a cube 40.8 mm on a side. Flat it is 161 x 121 x 2 mm, so it fits both the P3C and the K1 Max
- Five hinges: a 0.42 mm film at the bed (two 0.2 mm layers), 1.0 mm wide between the panels, running their full length
- The film bends in an arc, it doesn't pivot on a line, so the panels end up 0.85 mm short of the cube's outside corner at every hinge. The panel edges are cut for that (see Fold simulation)
- Panels are 2 mm thick. Hinged edges are square for the first 0.75 mm, which leaves the film room to curl, then cut at 45 degrees, so they close on each other above the film
- The seven edges with no hinge are glued. They are cut at 45 degrees over the full thickness and reach 0.8 mm past the panel, which leaves a 0.07 mm glue gap
- One PLA part, no supports, about 22 g printed solid (1.24 g/cm³), less at normal infill. The 3MF declares Black PLA; change `COLOR` in `source/make_plate.py`, or pick another filament in the slicer
- No bed chamfer on the outside edges (AGENTS.md rule 9): the outside faces are the point of the print

![Flat, as printed](images/flat.png)

![Folded](images/folded.png)

![Folded, cut open at 30 mm: the mitred walls and the base](images/folded_open.png)

![A hinge in section: the film at the bed between two edges, square at the bottom and 45 degrees above](images/hinge.png)

![Plate](images/plate.png)

## Fold simulation

`source/fold_sim.py` folds the net with each film keeping its length along its middle and wrapping a 90 degree arc, then measures all 12 cube edges. The first print (commit 1140789) was cut as if the panels pivoted on a line at the bed, so nothing met:

| | First print | This version |
| --- | --- | --- |
| Width of film that bends | 1.64 mm (0.8 at the bed, wider at the top of the film) | 1.0 mm |
| Glued mitres stay open | 0.75 mm | 0.07 mm |
| Hinge mitres stay open | 1.18 mm | 0.14 mm |
| Widest pin that fits in through a corner | 1.27 mm | 0.15 mm |
| Cube | 41.7 mm | 40.8 mm |
| Stretch on the outside of the film | 20% | 33% |

A real film won't bend in a perfect arc. If it creases sharply down the middle instead, the glued edges press together by 0.12 mm; if heat makes the outside stretch more, they stay 0.16 mm open.

![Hinge and glued edges in section, first print and this version](images/fold_sim.png)

## Printing

1. Print on a textured plate at 0.2 mm layers, so each hinge is exactly two layers. A thicker first layer or 0.28 mm layers makes the film one layer, which tears.
2. Let it cool, then peel it off the plate in one piece, slowly, so the films don't tear.

## Folding

1. Lay it textured side down. The middle panel of the row of four is the base.
2. Warm one hinge at a time with a hair dryer until it bends easily, then fold that panel up to 90 degrees and hold it while it cools. Don't fold cold: the film stretches more than the first print's did, which already whitened. Keep the heat on the hinge, since a hot panel warps.
3. Warm the last hinge and fold the lid (the panel at the end of the row) over the top.
4. Put a thin line of CA glue on the seven edges with no hinge, close the cube and hold it for a minute.

## Files

- `print/folded-cube.3mf`: the net in the middle of a 300 x 300 plate, Black PLA declared
- `print/folded-cube.stl`: the net, lying on its bed face
- `cad/folded-cube.sc`: SolidCraft design with feature history and the thickness `t` as a parameter; change anything else in `build_cmds.py`, because the edges are worked out from the film
- `cad/folded-cube.step`: exact solid geometry for other CAD programs
- `source/`: the scripts that generate everything above (see Rebuild). `P` in `build_cmds.py` sets the cube size, thickness, hinge film and gaps

## Rebuild

```sh
scripts/setup.sh            # from the repo root, once: the pinned tools in .venv (see DEVELOPMENT.md)
folded-cube/source/build.sh
```

The build runs the fold simulation and stops if an edge would stay more than 0.15 mm open or a hinge would jam. It also folds the real CAD panels and films the same way (`source/folded_check.json`) and stops if any two run into each other.
