# Photo board

A flat board to set parts on before taking a photo, so the size of a part can be read off the picture. Its pattern is a ChArUco board: a checkerboard with a small square code in each white square. A script finds the codes in a photo, works out exactly where the board is and how the camera was angled, and straightens the picture into a true top-down view in millimetres. That works with part of the board hidden under the thing being measured, and with the phone held at an angle, so no stand or gantry is needed.

![The boards in use](images/setup.png)

- Three PLA boards, each white with its pattern in black, plus two small feet, about 440 g in all if printed solid (1.24 g/cm³)
  - **Floor tile** (200 x 200 x 3 mm): the main board, codes 0 to 39
  - **Floor tile 2** (200 x 200 x 3 mm): the same with its own codes (40 to 79), to lay beside the first for a long part. Each tile has codes of its own, so the script always knows which tile it sees, whatever order they're in
  - **Wall** (200 x 160 x 3 mm): stands up behind the floor tiles in the two feet, for a side shot to measure height. Codes 200 to 230
  - **Feet** (50 x 35 x 16 mm each): hold the wall upright, a snug slot (0.2 mm per side)
- 20 mm squares, 15 mm codes (the DICT_4X4_250 set), a 10 mm white margin round each pattern with ticks every 5 mm (long every 10 mm) so you can also read it by eye
- Each board fits the Bambu P3C's 256 x 256 plate on its own, at the plate's left side, with a strip about 50 mm wide on the right for the prime tower. It prints face down, so the pattern comes out flat and in one plane

![The three board faces](images/face.png)

## Printing

Two colours on the P3C (or any printer that can change filament): white for the board and black for the pattern.

- Open `print/photo-board-floor.3mf`, `print/photo-board-floor2.3mf` and `print/photo-board-wall.3mf` one at a time. Each board is one object made of two parts: give the part named "(white)" white PLA and the part named "(black)" black PLA. The feet are white
- Print as they lie: pattern face down on the plate. The pattern is the first 0.6 mm (three 0.2 mm layers), so use a 0.2 mm first layer. A textured plate gives a matte face, which shows less glare in photos than a smooth one
- 3 walls and 15% infill is plenty. The feet print on their side so the slot's walls run along the layers
- Large flat boards warp as they cool. What helps, from Bambu's warping guide and its forum:
  - Wash the plate with dish soap first, and use a brim on the tiles and the wall
  - Bed at 60 to 65 °C on the textured PEI plate
  - No part cooling for the first 3 layers, and the auxiliary fan at about 40 to 50%
  - Gyroid infill, which pulls less than straight lines
  - Leave the board on the plate until the bed is back at room temperature
- Set the plate's filament order to white first, then black, for the first three layers, so black ooze can't smear into the white margin
- The black is inlaid into the white, not stacked on top, so the face is flat
- The slicer needs a prime tower for the colour change, and it only has to be 0.6 mm tall, since only the first three layers have two colours. Bambu Studio moves the parts of a plain 3MF to the middle of the plate, which leaves the tower no room. Set the tile's X position to 105 (Bambu shows the centre) so it sits at the left, then keep the tower in the strip on the right. Saving the plate as a project keeps that layout
- Bambu Studio says "The 3mf is not from Bambu Lab, load geometry data and color data only" when you open a 3MF. That is expected: it has no printer or filament settings, so choose your own

![Floor tile on the plate](images/plate-floor.png)

![Wall and feet on the plate](images/plate-wall.png)

## Taking a photo

1. Set the part on a floor tile, or right beside one, on the same flat table. The script measures the whole table plane, not just the board, so a part can be bigger than the tile. Accuracy falls off the further you are from the board: in a test with a perfect camera, within about 1.3 mm at 400 mm and 3.4 mm at 600 mm. A second tile at the far end of a long part keeps it close to the board.
2. Hold the phone at about arm's length, roughly above the part, with the whole part and a good piece of the board in the frame. On an iPhone, use the 2x or 3x lens: it flattens the view and keeps the edges straight. On an iPad, which only has a wide lens, step back and crop rather than getting close.
3. Keep the board in focus and out of glare. A slight tilt is fine; the script corrects for it.
4. For height, stand the wall in its feet behind the floor tile, push the part against the wall and take a second photo from the side, level with the part.

Anything that sticks up off the table looks bigger in a photo from above, because it's closer to the camera. Read sizes at the base of a part, where it meets the board, and read heights from the side shot.

## Measuring

```sh
.venv/bin/python photo-board/source/measure.py PHOTO.jpg --out straight.png
.venv/bin/python photo-board/source/measure.py PHOTO.jpg --points 812,1304,3290,1190
```

`--out` writes the board's plane as a straight top-down picture at 5 pixels per mm with a 10 mm grid (red every 50 mm), so sizes can be read off it. `--points` gives the distance in mm between two pixels of the photo. Both print which boards were found and how well their corners fit (the error in mm). `--board` picks a board when there are several in the photo; by default the one with the most corners found is used.

## Files

- `print/photo-board-floor.3mf`, `print/photo-board-floor2.3mf`, `print/photo-board-wall.3mf`: one P3C plate each, with the colours set
- `print/*-base.stl`, `print/*-pattern.stl`, `print/foot-*.stl`: one STL per part, lying on its print face
- `cad/photo-board.sc`: SolidCraft design with feature history
- `cad/photo-board.step`: exact solid geometry for other CAD programs
- `source/`: the scripts that generate everything above, the print check, and `measure.py`

## Rebuild

```sh
scripts/setup.sh            # from the repo root, once (see DEVELOPMENT.md)
photo-board/source/build.sh
```

Change the pattern (square and code size, codes, ticks) in the `P` dict in `source/gen_pattern.py`, and the boards and feet in `P` in `source/build_cmds.py`. `build.sh` rebuilds every file in `print/`, `cad/` and `images/`, and stops if OpenCV can't read every code and corner off the exported pattern meshes at the right size, or if the parts on a plate overlap. A third floor tile would take codes 80 to 119.
