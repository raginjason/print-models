# Trash can handle mount

A two-piece repair for the blue inner bucket of a SimpleHuman trash can, where the strip of plastic under the wire handle's hole broke out. It fills the broken opening and gives the wire a new seat. Inside the bucket, a T. rex in profile holds the end of the wire in its teeth.

![In place, from inside the bucket](images/in_place.png)

- Two PLA parts, no supports, about 3 g in all if printed solid (1.24 g/cm³)
  - **Back** (green, the dinosaur, 44.4 x 40.6 mm): goes on the inside, 2.4 mm thick. Its mouth passes over the wire's head, and a tongue behind it closes the front's slot under the wire
  - **Front** (orange, 16.4 x 13.5 mm): a small saddle on the outside, 2.6 mm thick, that slides down over the wire. Its plug fills the opening and presses on the top of the bucket's own arch when you lift. It stops short of the raised block to the right of the opening, and only its two legs go down between the curved lips below
- Both parts print with their visible face on the plate, so the smooth side shows
- Made for a 4 mm wire with a 6.1 mm head and 5 mm of straight wire behind the head, a 3.64 mm wall, and an opening 14.09 mm wide and 9.5 mm tall (`P` in `source/build_cmds.py`)
- The wire turns freely: 0.3 mm clearance per side in its seat. Nothing sticks out of the front where the handle swings
- Room needed outside (from the wire's centre): 5.4 mm to the right, 11 mm to the left and 8.5 mm up. Inside: 4.3 mm above the opening, and room for the dinosaur, which reaches 27 mm below the opening and 24 mm to the right of it (seen from inside)

![The dinosaur, from inside](images/dino.png)

![From outside](images/outside.png)

![Taken apart](images/exploded.png)

![Cut through the middle](images/section.png)

![As printed](images/plate.png)

## Before you print

The shape of the opening's arch, and which side the wire's head is on (inside), were read off the photos in issue #22, not measured. The block and lips outside were read off the photos of the first test print (`block_x`, `lip_y`, `lip_l` and `lip_r`). Dry fit before you glue. If the plug is tight at the top, lower `arch_r` or raise `seat_drop`.

## Printing

- Print both parts as they lie in the 3MF: visible face down, plug and tongue up. A smooth or textured plate shows on the finished parts
- 100% infill or at least 5 walls: the parts are small and carry the bucket

- Bambu Studio says "The 3mf is not from Bambu Lab, load geometry data and color data only" when you open the 3MF. That is expected: it has no printer or filament settings, so choose your own
- For other colours, give each object its own filament in the slicer

## Fitting

1. Clear loose bits of the broken strip out of the opening. If the front's legs are tight between the lips, shave the lips, not the legs. Don't cut into the arch at the top.
2. Hold this end of the wire outside the bucket (the good side can stay in) and slide the front down over it, just behind the head, until the wire sits at the top of the slot.
3. Push the head and the plug through the opening from outside until the front sits flat on the wall.
4. From inside, slip the dinosaur's mouth over the wire's head, feet down, and push it home. Pull the wire up a little if the head catches the tongue. Check that the handle swings.
5. Take the dinosaur off, put CA glue or epoxy on its tongue (top and sides) and on the pad round it, and fit it again. A dab of glue or thin double-sided tape behind the body and tail keeps them against the wall. Keep glue off the wire. Hold the two together until it sets.

## Files

- `print/trash-can-handle-mount.3mf`: both parts on one 300 x 300 plate, as two objects in different colours (the plate orange, the dinosaur green)
- `print/front.stl`, `print/back.stl`: one STL per part, lying on its print face
- `cad/trash-can-handle-mount.sc`: SolidCraft design with feature history
- `cad/trash-can-handle-mount.step`: exact solid geometry for other CAD programs
- `source/`: the scripts that generate everything above

## Rebuild

```sh
scripts/setup.sh            # from the repo root, once (see DEVELOPMENT.md)
trash-can-handle-mount/source/build.sh
```

Change sizes in the `P` dict in `source/build_cmds.py`, not in the saved design: the outlines are drawn from `P`. `build.sh` rebuilds every file in `print/`, `cad/` and `images/`, and stops if the parts touch each other, a stand-in wall or a stand-in wire.
