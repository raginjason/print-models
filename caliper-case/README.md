# Caliper case

Hinged case for a Mitutoyo CD-6"ASX (500-196-30) caliper and its 100 mm calibration rod. The insert lifts out, with room under it for the papers.

- Size: 246.5 x 88.5 x 29.6 mm closed, 107.6 mm front to back with the hinge and latches (9.7 x 4.2 in; the Mitutoyo case is 10.5 x 4.5 in)
- Papers: 5.5 mm of height under the insert (5 mm for the papers, plus 0.5). The space is 241 mm long and 75 mm wide between the pads that carry the insert
- Caliper: lies closed and face up, with 1 mm of air between its thickest point (17.5 mm, 11/16 in) and the lid. Finger scoops on both sides of the beam. The pocket outline is scaled from the photos in issue #24, with 1.5 mm of clearance around it and 3 mm past the end of the beam
- Rod: its 8 mm steel ends sit in two open cups, so the 12.2 mm grip hangs free and is easy to grab
- Insert: rests on six pads and isn't fixed. Lift it by the two finger holes
- Hinge and latches turn on pieces of 1.75 mm filament, with no metal hardware. The hinge opens past 180 degrees
- Five flat PLA parts on one 300 x 300 plate (Creality K1 Max), no supports, tallest part 24 mm: base, lid, insert and two latches
- Name panel: a 75.6 x 30.5 mm panel recessed 1 mm into the lid, with "Mitutoyo" and the model, CD-6"ASX, in raised plain text (DejaVu Sans Bold, not the logo). The text ends flush with the lid. The lid is 1 mm thicker inside behind the panel, so it stays 2 mm thick there; keep the panel clear of the display body at the left, which needs that room
- Walls: 2.4 mm on the base, 2 mm floor and lid, 1.6 mm on the insert (the thinnest), 1.8 mm latch arms
- About 248 g of PLA if printed solid (1.24 g/cm³), less at normal infill

The caliper, rod and papers in the pictures are simple stand-ins.

![Open](images/open.png)

![From above, lid laid back](images/top.png)

![Exploded: the papers go under the insert](images/exploded.png)

![Closed](images/closed.png)

![Name panel](images/name_panel.png)

![Section through a latch](images/latch.png)

![Plate](images/plate.png)

## Assembly

1. Cut 1.75 mm filament: two pieces 47 mm long for the hinge and two 22 mm long for the latches. Straighten them.
2. Put the lid on the base and line up the hinge barrels. Push a 47 mm pin into each hinge from its outer side, the side nearer the end of the case. The far end is closed, so the pin stops there. The pin grips in the base and turns freely in the lid.
3. Hold a latch between its two lugs on the lid, finger tab down and outward, and push a 22 mm pin in from the outer side. Repeat for the other latch.
4. If a hole is tight, clear it with a 2 mm drill bit. If a pin is loose, put a drop of glue on its outer end only.
5. Lay the papers in the base and set the insert on top, jaws to the left and the rod to the front.

To close, press each latch in until it snaps under the catch. To open, pull the tab out.

## Files

- `print/caliper-case.3mf`: all five parts on one 300 x 300 plate
- `print/*.stl`: one STL per part, lying on its print face (print `latch.stl` twice)
- `cad/caliper-case.sc`: SolidCraft design with feature history and height parameters
- `cad/caliper-case.step`: exact solid geometry for other CAD programs
- `source/`: the scripts that generate everything above

## Rebuild

```sh
scripts/setup.sh              # from the repo root, once: the pinned tools in .venv (see DEVELOPMENT.md)
caliper-case/source/build.sh
```

Sizes are in `P` at the top of `source/build_cmds.py`. The ones most likely to need a change after a test print:

| Parameter | What it sets |
| --- | --- |
| `paper_h` | space under the insert |
| `cal_t`, `lid_gap` | caliper thickness and the air above it |
| `cal_len`, `beam_w`, `jaw_low`, `jaw_up`, `cal_clear` | caliper pocket |
| `rod_end_d`, `rod_clear`, `rod_len` | rod cups |
| `pin_tight`, `pin_loose` | hinge and latch hole sizes over the filament's 1.75 mm |
| `name_text`, `model_text`, `font`, `name_size`, `model_size` | lettering on the lid; the build prints the widest gap the panel floor has to bridge (9.0 mm now, keep it under 10) |
| `panel_w`, `panel_h`, `panel_dx`, `panel_dy`, `panel_d` | panel size, position from the lid's centre, and depth |
| `latch_t`, `nose_ch`, `hook_gap` | how stiff the latches are and how hard they snap (0.32 mm of spring now) |
