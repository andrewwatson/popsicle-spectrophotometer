# popsicle-spectrophotometer

A DIY rig for figuring out what color/flavor a popsicle is without unwrapping it — popsicles usually come in white, translucent-but-not-transparent wrappers, so you can't just look. This project shines known colors of light through the wrapper and measures how much of each color makes it to the other side (transillumination), the same principle as holding a flashlight to your finger and seeing it glow red. Whichever color transmits best is close to the popsicle's real color.

## Hardware

- An Adafruit NeoPixel grid (8x8 by default) connected to a Feather running CircuitPython — acts as the light source
- An ALS-PT19 analog light sensor — the detector, reads how much light gets through (optional; see "two setup paths" below)
- A MAX98357A I2S amp + small speaker — spoken flavor output (optional)
- The 3D-printed cradle in this repo — holds the popsicle, grid, and sensor in position and helps block ambient light

## Repo contents

```
firmware/
  popsicle_light_sequencer.py    CircuitPython: grid-only setup, no sensor
  popsicle_spectrophotometer.py  CircuitPython: full grid + sensor + speech rig
cad/
  build_cradle.py                generates the STLs (manifold3d + trimesh), parametric
  popsicle_sensor_cradle.scad    same design as OpenSCAD source
  cradle_body.stl                ready-to-print body
  cradle_lid.stl                 ready-to-print lid
  preview_body.png               render preview of the body
  preview_lid.png                render preview of the lid
```

| File | What it is |
|---|---|
| `firmware/popsicle_light_sequencer.py` | CircuitPython script for a grid-only setup (no sensor). Flashes red/green/blue on the grid with a countdown so you can photograph each one with your phone and compare brightness manually. |
| `firmware/popsicle_spectrophotometer.py` | Full CircuitPython script: NeoPixel grid + ALS-PT19 sensor, automatic dark-subtraction/calibration, nearest-neighbor flavor matching against your own calibration data, and spoken output of the result over I2S. |
| `cad/build_cradle.py` | Python script (using `manifold3d` + `trimesh`) that generates the cradle's two STL parts programmatically. Parametric — edit the constants at the top and rerun. |
| `cad/popsicle_sensor_cradle.scad` | The same parametric design as an OpenSCAD source file, for editing directly in OpenSCAD instead of Python. |
| `cad/cradle_body.stl` / `cad/cradle_lid.stl` | Ready-to-print STL files at the current default dimensions. |
| `cad/preview_body.png` / `cad/preview_lid.png` | Quick render previews of the two printed parts. |

## Two setup paths

Pick based on what hardware you have.

### A. Camera-only (just the NeoPixel grid)

Use `firmware/popsicle_light_sequencer.py`. Copy it to your CIRCUITPY drive and rename it to `code.py`. It cycles OFF → RED → GREEN → BLUE, holding each color for a few seconds with a countdown printed to the serial console so you can snap a phone photo of the glow on the opposite side of the wrapper.

Before shooting: lock your phone's exposure and focus (tap-and-hold, or use Pro/Manual mode) so all three photos are directly comparable — if the camera auto-adjusts exposure per shot, brightness comparisons become meaningless. Afterward, compare the brightness of the glow across the three photos (any color-picker tool works); the brightest one is closest to the popsicle's real color.

### B. Full automated rig (grid + ALS-PT19 sensor + speaker)

Use `firmware/popsicle_spectrophotometer.py`. Wiring (adjust pins in the CONFIG section if these are already in use):

| Signal | Feather pin |
|---|---|
| NeoPixel grid data | D5 |
| ALS-PT19 sensor out | A1 |
| MAX98357A BCLK | D9 |
| MAX98357A LRC | D10 |
| MAX98357A DIN | D11 |

First-time setup, in order:
1. Comment out `main()`, call `calibrate_reference()` with nothing between the grid and sensor, and copy the printed `REFERENCE_RGB` values into the CONFIG section.
2. For each flavor you want it to recognize: freeze a pop of that flavor, place it in the rig, call `calibrate_flavor("Cherry")` (etc.), and copy the printed line into `KNOWN_FLAVORS`.
3. Generate a spoken WAV clip per flavor. On a Mac: `say -o cherry.aiff "Cherry"` then `afconvert -f WAVE -d LEI16@22050 -c 1 cherry.aiff cherry.wav`. Also make an `unknown.wav`. Drop them all in a `/sounds` folder on CIRCUITPY.
4. Switch back to `main()`. It loops continuously, printing raw/normalized RGB and the best flavor match, and speaks the result whenever the match changes.

## The 3D-printed cradle

A block with a U-shaped channel bored through it lengthwise (open at the top so the popsicle drops in), a rectangular window through one face for the NeoPixel grid, and a round window through the opposite face for the ALS-PT19. Both boards mount flat on the outside over their window (double-sided foam tape or hot glue) rather than into exact-fit pockets, since exact PCB hole spacing varies. A separate flat lid rests on top to close the channel and help block ambient light.

**Measure and adjust before printing** (edit the constants at the top of `cad/build_cradle.py` or `cad/popsicle_sensor_cradle.scad`):
- `pop_diameter` — OD of your popsicle tube/wrapper, calipers recommended (default 24mm)
- `grid_window_w` / `grid_window_h` — should be a bit smaller than your NeoPixel grid's active LED area (default 40x40mm)
- `sensor_window_d` — just needs to clear the ALS-PT19's lens (default 6mm)

**Print settings:** PLA or PETG, 0.2mm layers, no supports needed (the trough opens straight up). Print in black/dark grey filament to help block stray light — FDM walls at ~2.4mm aren't fully opaque on their own, so line the inside with black felt or foam tape, or paint it matte black, for a real light seal. Hold the lid down with a rubber band or two.

### Regenerating the STL yourself

```
pip install manifold3d trimesh numpy --break-system-packages
python3 cad/build_cradle.py
```

This rebuilds `cad/cradle_body.stl` and `cad/cradle_lid.stl` from the current constants (output always goes to the `cad/` folder, regardless of where you run the script from), checks that both parts are watertight/manifold (single connected solid, no leftover membranes where the windows should be open), and writes fresh `cad/preview_body.png` / `cad/preview_lid.png` renders.

## Status

- [ ] Calibrate `KNOWN_FLAVORS` against real popsicles
- [ ] Tune `MATCH_THRESHOLD` once a few flavors are calibrated
- [ ] Print and assemble the cradle, verify fit against actual hardware dimensions
