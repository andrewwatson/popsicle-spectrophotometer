# popsicle_light_sequencer.py
#
# Light-only version of the popsicle transillumination rig: no dedicated
# sensor needed. The NeoPixel grid cycles through OFF / RED / GREEN / BLUE,
# holding each one steady with a countdown so you can photograph the glow
# on the opposite side of the popsicle wrapper with your phone. Compare the
# brightness of the glow across the three photos afterward -- whichever
# color comes through brightest is closest to the pop's real color.
#
# HARDWARE:
#   NeoPixel grid data pin -> Feather digital pin (default board.D5)
#   Grid power             -> 5V/GND (use external 5V supply for a large
#                              grid; USB alone may not keep up at full white)
#
# PHYSICAL SETUP:
#   Press the grid flush against one side of the popsicle tube. In a dark
#   room, hold your phone camera against/near the opposite side. Lock
#   exposure and focus (tap-and-hold on most camera apps, or use Pro/Manual
#   mode) BEFORE the sequence starts, and keep the same lock across all
#   three color photos -- if the camera auto-adjusts exposure per shot,
#   brightness comparisons between photos become meaningless.
#
# USAGE:
#   Rename to code.py on CIRCUITPY (or run from the REPL). It prints a
#   countdown to the serial console before each color so you know when to
#   shoot. After BLUE it loops back to give you another pass if a photo
#   didn't come out.
#
# ANALYSIS (after shooting):
#   Open the three photos in any photo app / macOS Preview / an online
#   pixel-color tool. Sample the brightest part of the glow in each photo
#   and note its overall brightness (luminance, not hue -- since the light
#   source itself is monochromatic, hue in the photo is mostly the LED
#   color, not the pop's color; what varies meaningfully between the three
#   shots is how MUCH light got through). The color whose photo shows the
#   brightest glow is the pop's dominant transmitted color, i.e. its
#   approximate real color.

import time
import board
import neopixel

# ---------------------- CONFIG (edit to match your wiring) ----------------
NEOPIXEL_PIN = board.D5
GRID_WIDTH = 8
GRID_HEIGHT = 8
NUM_PIXELS = GRID_WIDTH * GRID_HEIGHT
BRIGHTNESS = 0.6          # 0.0-1.0; grid is pressed close, doesn't need to be max

HOLD_SECONDS = 5          # how long each color stays lit -- time to snap a photo
COUNTDOWN_SECONDS = 3     # warning countdown before each color lights up
GAP_SECONDS = 1.5         # dark pause between colors
# ---------------------------------------------------------------------------

pixels = neopixel.NeoPixel(
    NEOPIXEL_PIN, NUM_PIXELS, brightness=BRIGHTNESS, auto_write=False
)

COLORS = [
    ("RED", (255, 0, 0)),
    ("GREEN", (0, 255, 0)),
    ("BLUE", (0, 0, 255)),
]


def set_grid(r, g, b):
    pixels.fill((r, g, b))
    pixels.show()


def countdown(label):
    print("Get ready: {} in...".format(label))
    for n in range(COUNTDOWN_SECONDS, 0, -1):
        print(" {}...".format(n))
        time.sleep(1)


def run_sequence():
    print("\n=== New sequence ===")
    set_grid(0, 0, 0)
    time.sleep(GAP_SECONDS)

    for label, rgb in COLORS:
        countdown(label)
        set_grid(*rgb)
        print("{} ON -- shoot now! Holding for {}s.".format(label, HOLD_SECONDS))
        time.sleep(HOLD_SECONDS)
        set_grid(0, 0, 0)
        print("{} off.\n".format(label))
        time.sleep(GAP_SECONDS)

    print("Sequence complete. Compare glow brightness across your 3 photos.")
    print("Brightest photo's color = closest to the popsicle's real color.\n")


def main():
    print("Popsicle light sequencer ready.")
    print("Press Ctrl+C to stop.\n")
    while True:
        run_sequence()
        print("Restarting in 8s for another pass (Ctrl+C to stop)...\n")
        time.sleep(8)


if __name__ == "__main__":
    main()
