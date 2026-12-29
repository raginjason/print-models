# Caliper case

Hinged case for a Mitutoyo CD-6"ASX (500-196-30) caliper and its 100 mm calibration rod. The insert lifts out, with room under it for the papers.

- Size: 246.5 x 88.5 x 30.6 mm closed, 107.6 mm front to back with the hinge and latches (9.7 x 4.2 in; the Mitutoyo case is 10.5 x 4.5 in)
- Papers: 5.5 mm of height under the insert (5 mm for the papers, plus 0.5). The space is 241 mm long and 75 mm wide between the pads that carry the insert
- Caliper: lies closed and face up, with 1 mm of air between its thickest point (17.5 mm, 11/16 in) and the lid. The pocket outline is scaled from the photos in issue #24, with 1.5 mm of clearance around it and 3 mm past the end of the beam
- Finger scoops: one on each side of the beam, right behind the head and near the balance point, 38 mm long with 18 mm of room beside the beam. The insert's floor is open there and 5 mm in under the beam, so fingertips hook under the caliper to lift it. The head and the rest of the beam are still held on both sides
- Rod: its 8 mm steel ends sit in two open cups, so the 12.2 mm grip hangs free and is easy to grab
- Insert: rests on six pads and isn't fixed. Lift it by the two finger holes
- Hinge and latches turn on pieces of 1.75 mm filament, with no metal hardware. The hinge opens past 180 degrees
- Six PLA parts on two 256 x 256 plates (Bambu P3C), no supports, tallest part 24 mm: base, lid, plaque, insert and two latches
- Lid text: "Mitutoyo", with GLORIOUS NIPPON MEASURING STEEL on an arch above and SUPERIOR QUALITY on a curve below, in Sancreek, a western display face (not the logo). The model, CD-6"ASX, is in plain DejaVu Sans Bold so it is easy to read. At the right end, two columns read right to left in brush letters (Yuji Syuku): 武州川崎住三豊作 and 附検査書. The text is flat: a second colour built into the lid 1 mm deep, printed in one piece with it and level with its surface. The colours are set to white text on a black case; the insert and latches are orange in the pictures only so they show up
- Plaque: one 237.3 x 79.3 x 1.2 mm piece that lines the whole inside of the lid, so the lid shows one surface with the texture of the print plate. At the jaw end it has 公差千分之一吋 and 令和八年十二月吉日 in white, read right to left, and a red seal last, at the lower left after the date, all inlaid 0.6 mm deep. It fits inside the lip with 0.2 mm around it, and leaves 0.8 mm of air above the caliper
- Seal: 慈英尊 (ji-ei-son, for Jason) in a 20 mm square with a rounded border, tilted 10 degrees like a stamp pressed on by hand. In M PLUS Rounded 1c ExtraBold: 慈 over 英 on the right, read first, and 尊 tall on the left
- All lettering: the build opens gaps and thickens strokes to about 0.47 mm, a little over one line from a 0.4 mm nozzle, and moves the crowded strokes of 豊, 書 and 差 slightly apart
- Walls: 2.4 mm on the base, 2 mm floor, 3.2 mm lid (2 mm, 1 mm of it behind the outside lettering, plus the 1.2 mm plaque glued in), 1.6 mm on the insert (the thinnest), 1.8 mm latch arms
- About 277 g of PLA if printed solid (1.24 g/cm³), less at normal infill

The caliper, rod and papers in the pictures are simple stand-ins.

![Open](images/open.png)

![From above, lid laid back](images/top.png)

![Finger scoops on both sides of the beam](images/scoops.png)

![Exploded: the papers go under the insert](images/exploded.png)

![Closed](images/closed.png)

![Lid text](images/lid_text.png)

![The columns at the right end of the lid](images/lid_columns.png)

![The plaque and the seal inside the lid](images/plaque.png)

![Section through a latch](images/latch.png)

![The two P3C plates; the lid and the plaque lie face down on plate 1](images/plates.png)

## Printing on the Bambu P3C

- Plate 1, `print/plate-1-lid-plaque.3mf`: the plaque and the lid, in three colours: black, white and red. Only the seal on the plaque is red. Both print with their lettering face down, so the text comes out flat. Only the bottom 1 mm (5 layers at 0.2 mm) has more than one colour. Print the text with a 0.4 mm nozzle or smaller and 0.2 mm layers. The back 41 mm of the plate is free for the slicer's prime tower
- Plate 2, `print/plate-2-base-insert-latches.3mf`: the base, the insert and both latches, in one colour
- The parts are 246.5 mm long on a 256 mm plate, so there is under 5 mm at each side: skip the brim and skirt
- The lettering is built into the lid, not a separate piece. In the 3MF the lid is one object, and its lettering is a second part inside it (`lettering`, white) only so the slicer can give it its own filament. Don't split the object or move the parts
- The plaque is built the same way, with its text as `plaque-lettering` and its seal as `plaque-seal`
- Filaments: black PLA, white PLA, and red PLA for `plaque-seal` (the 3MF shows it as `#C12E1F`, the colour of Bambu PLA Basic Red)
- If the lid or the plaque comes in as one colour, open it in the object list and set the filament of its lettering and seal
- `lid.stl` and `plaque.stl` are each one solid, for printing in one colour. The text doesn't show then, because it is flat. An STL can't hold colours
- The 3MFs have no printer or filament settings, so choose your own

## Assembly

1. Cut 1.75 mm filament: two pieces 47 mm long for the hinge and two 22 mm long for the latches. Straighten them.
2. Put the lid on the base and line up the hinge barrels. Push a 47 mm pin into each hinge from its outer side, the side nearer the end of the case. The far end is closed, so the pin stops there. The pin grips in the base and turns freely in the lid.
3. Hold a latch between its two lugs on the lid, finger tab down and outward, and push a 22 mm pin in from the outer side. Repeat for the other latch.
4. If a hole is tight, clear it with a 2 mm drill bit. If a pin is loose, put a drop of glue on its outer end only.
5. Lay the papers in the base and set the insert on top, jaws to the left and the rod to the front.

6. Glue the plaque into the lid, text facing out, its top towards the latches and the text at the jaw end. Try it dry first: it should drop in without force. Spread a thin film of glue right to the edges, so it lies flat and doesn't stand higher, and let it dry under a flat weight before you close the lid.

To close, press each latch in until it snaps under the catch. To open, pull the tab out.

## Files

- `print/plate-1-lid-plaque.3mf`, `print/plate-2-base-insert-latches.3mf`: the two P3C plates, colours set
- `print/*.stl`: one STL per part, lying on its print face (print `latch.stl` twice)
- `cad/caliper-case.sc`: SolidCraft design with feature history and height parameters
- `cad/caliper-case.step`: exact solid geometry for other CAD programs
- `source/`: the scripts that generate everything above. `lettering.py` sets the curved lines and makes the letters printable
- `source/fonts/`: the Sancreek, Yuji Syuku and M PLUS Rounded 1c fonts, each under the SIL Open Font License 1.1 (`*-OFL.txt`)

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
| `scoop_x`, `scoop_l`, `scoop_reach`, `scoop_under` | finger scoops: position along the beam, length, room beside the beam, and how far the floor opens under it |
| `rod_end_d`, `rod_clear`, `rod_len` | rod cups |
| `pin_tight`, `pin_loose` | hinge and latch hole sizes over the filament's 1.75 mm |
| `name_text`, `model_text`, `font`, `model_font`, `name_size`, `model_size` | lettering on the lid |
| `text_dx`, `name_y`, `line_gap` | middle of the English text from the lid's centre, middle of the names from the front edge, room between the names |
| `arch_text`, `bowl_text`, `arc_size`, `arc_r`, `arc_edge` | the curved lines: text, font size, radius, and distance from the lid's edges |
| `inlay_d` | depth of the second colour |
| `lid_cols`, `lid_col_size`, `lid_col_drop`, `lid_col_edge` | columns on the lid: text, font size, how much lower the left one starts, distance from the lid's end |
| `plq_cols`, `plq_col_size`, `plq_col_pitch`, `plq_text_x`, `plq_text_y` | plaque text, font size, distance from one character to the next, and the text's place from the plaque's left and top edges |
| `seal_text`, `seal_font`, `seal_w`, `seal_line`, `seal_r`, `seal_pad`, `seal_gap` | name seal: characters, font, size, border width and corner radius, room around and between the characters |
| `seal_tilt`, `seal_x`, `seal_up` | the seal's tilt, its right side from the plaque's left edge, and its middle above the lower edge |
| `lid_t`, `lid_h` | lid thickness and height: change both by the same amount, so the rim, hinge and latches stay where they are |
| `plq_t`, `plq_inlay`, `plq_recess`, `plq_clear` | plaque thickness, colour depth, how far it sinks into the lid, and the room around it |
| `stroke_min`, `space_min` | narrowest stroke and gap |
| `latch_t`, `nose_ch`, `hook_gap` | how stiff the latches are and how hard they snap (0.32 mm of spring now) |
