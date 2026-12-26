# Trash can handle mount

A two-piece repair for the blue inner bucket of a SimpleHuman trash can, where the strip of plastic under the wire handle's hole broke out. It fills the broken opening, gives the wire a new seat, and has a monster on the outside with the wire coming out of its mouth.

![In place, from outside](images/in_place.png)

- Size: 26 mm wide, 20 mm tall. It stands 2.6 mm off the outside of the wall and 2.4 mm off the inside
- Two PLA parts, no supports, about 2.8 g in all if printed solid (1.24 g/cm³)
  - **Front** (green): goes on the outside. Its plug fills the opening and presses on the top of the bucket's own arch when you lift
  - **Back** (pink): a ring that passes over the wire's head from inside. Its tongue closes the front's keyhole under the wire
- Made for a 4 mm wire with a 6.1 mm head and 5 mm of straight wire behind the head, a 3.64 mm wall, and an opening 14.09 mm wide and 9.5 mm tall (`P` in `source/build_cmds.py`)
- The wire turns freely: 0.3 mm clearance per side in its seat. The monster is cut into the face, so nothing sticks out where the handle swings
- The flanges reach 4.3 mm above the opening and 6.2 mm below it, so the wall must be flat there on both sides

![Front](images/front.png)

![From inside: the wire's head sits in the ring](images/inside.png)

![Taken apart](images/exploded.png)

![Cut through the middle](images/section.png)

![As printed](images/plate.png)

## Before you print

The shape of the opening's arch, and which side the wire's head is on (inside), were read off the photos in issue #22, not measured. Dry fit before you glue. If the plug is tight at the top, lower `arch_r` or raise `seat_drop`.

## Printing

- Print both parts as they lie in the 3MF: the front with the monster face down, the back with its ring down
- 100% infill or at least 5 walls: the parts are small and carry the bucket

## Fitting

1. Trim what is left of the broken strip flush with the wall, on both sides, and clear loose bits out of the opening. Don't cut into the arch at the top.
2. With this end of the wire out of the opening (the good side can stay in), pass its head through the big hole of the front part from the face side, then slide the wire up into the narrow seat.
3. Push the head and the plug through the opening from outside until the front sits flat on the wall.
4. From inside, slip the back over the wire's head, tongue downwards, and push it home. Pull the wire up a little if the head catches the tongue. Check that the handle swings.
5. Take the back off, put CA glue or epoxy on its tongue and on the pad round it, and fit it again. Keep glue off the wire. Hold the two together until it sets.

## Files

- `print/trash-can-handle-mount.3mf`: both parts on one 300 x 300 plate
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
