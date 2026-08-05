# popsicle_spectrophotometer.py
#
# DIY transmission "spectrophotometer" for reading popsicle color through
# an opaque wrapper, using a NeoPixel grid as a 3-channel light source, an
# ALS-PT19 analog light sensor as the detector, a flavor-matching lookup
# against your own calibration data, and spoken output of the result.
#
# HARDWARE / WIRING (adjust the CONFIG section below to match yours):
#   - NeoPixel grid data pin  -> Feather digital pin (default board.D5)
#   - NeoPixel grid power     -> 5V / GND (external 5V supply recommended
#                                for a large grid; USB alone may brown out)
#   - ALS-PT19 OUT            -> Feather analog pin (default board.A1)
#   - ALS-PT19 VCC/GND        -> 3.3V / GND
#
#   Speech uses a MAX98357A I2S amp breakout + a small 4-8 ohm speaker
#   (recommended over bare-PWM audio because it works the same way across
#   almost every Feather -- M4, RP2040, nRF52840, ESP32-S2/S3 -- and gives
#   clean enough audio that spoken flavor names are actually intelligible):
#   - MAX98357A BCLK  -> Feather pin (default board.D9)
#   - MAX98357A LRC   -> Feather pin (default board.D10)
#   - MAX98357A DIN   -> Feather pin (default board.D11)
#   - MAX98357A GAIN  -> leave floating (default ~9dB) or set per datasheet
#   - MAX98357A VIN/GND -> 3.3V (or 5V) / GND
#   - Speaker +/-     -> MAX98357A speaker output terminals
#
# PHYSICAL SETUP:
#   Press the NeoPixel grid flush against one side of the popsicle tube,
#   and the ALS-PT19 flush against the opposite side. Shield the whole rig
#   from ambient light -- ambient light is your biggest source of noise.
#
# GENERATING SPEECH CLIPS (no TTS synthesis on-device -- CircuitPython
# plays back pre-recorded WAV files instead, which is fine since your
# flavor list is a fixed, known set of names):
#   On a Mac, from Terminal, for each flavor name you plan to calibrate:
#     say -o cherry.aiff "Cherry"
#     afconvert -f WAVE -d LEI16@22050 -c 1 cherry.aiff cherry.wav
#   That gives a 16-bit mono PCM WAV at 22050 Hz, which plays cleanly over
#   I2S. Also make an "unknown.wav" ("Unknown flavor") the same way. Copy
#   all the .wav files into a /sounds folder on your CIRCUITPY drive (or
#   change SOUND_DIR below to wherever you put them).
#
# USAGE:
#   Rename this to code.py on your CIRCUITPY drive, or run from the REPL.
#
#   First-time setup (do these once, in order):
#     1. Comment out main() at the bottom, call calibrate_reference() with
#        nothing between the grid and sensor. Copy its printed output into
#        REFERENCE_RGB below.
#     2. For each flavor you want it to recognize, freeze a pop of that
#        flavor, call calibrate_flavor("Cherry") (etc.) with it in the rig,
#        and copy the printed line into KNOWN_FLAVORS below.
#     3. Generate the matching WAV clips (see above) and drop them in
#        SOUND_DIR, named to match each flavor key (lowercased, spaces
#        replaced with underscores -- see flavor_sound_path()).
#     4. Switch back to main() and run it for real.

import time
import math
import board
import analogio
import neopixel
import audiobusio
import audiocore

# ---------------------- CONFIG (edit to match your wiring) ----------------
NEOPIXEL_PIN = board.D5      # data pin driving the NeoPixel grid
GRID_WIDTH = 8
GRID_HEIGHT = 8
NUM_PIXELS = GRID_WIDTH * GRID_HEIGHT
BRIGHTNESS = 0.5              # 0.0-1.0; keep modest, LEDs are pressed close

SENSOR_PIN = board.A1         # analog pin reading the ALS-PT19

SAMPLES_PER_READING = 20      # averaged per reading, reduces noise
SETTLE_TIME = 0.05            # seconds to let LEDs/sensor settle before sampling

I2S_BIT_CLOCK = board.D9      # MAX98357A BCLK
I2S_WORD_SELECT = board.D10   # MAX98357A LRC
I2S_DATA = board.D11          # MAX98357A DIN
SOUND_DIR = "/sounds"         # folder on CIRCUITPY holding your WAV clips

MATCH_THRESHOLD = 0.15        # max normalized-RGB distance to call it a match;
                               # tune this after you've calibrated a few flavors

# Per-channel "no obstruction" reference readings (raw sensor counts, dark
# subtracted). Fill these in via calibrate_reference() -- see USAGE above.
REFERENCE_RGB = {"r": 40000, "g": 45000, "b": 30000}  # placeholders -- replace

# Known flavors, filled in via calibrate_flavor() -- see USAGE above.
# Each value is the normalized (r, g, b) reading recorded for that flavor.
KNOWN_FLAVORS = {
    # "Cherry": (0.55, 0.20, 0.25),
    # "Grape": (0.20, 0.15, 0.65),
    # "Blue Raspberry": (0.15, 0.30, 0.55),
    # "Lemon-Lime": (0.25, 0.55, 0.20),
}

# ---------------------------------------------------------------------------

pixels = neopixel.NeoPixel(
    NEOPIXEL_PIN, NUM_PIXELS, brightness=BRIGHTNESS, auto_write=False
)
sensor = analogio.AnalogIn(SENSOR_PIN)
audio = audiobusio.I2SOut(I2S_BIT_CLOCK, I2S_WORD_SELECT, I2S_DATA)


def read_sensor(samples=SAMPLES_PER_READING):
    """Average several ADC samples to cut down on noise."""
    total = 0
    for _ in range(samples):
        total += sensor.value
        time.sleep(0.002)
    return total / samples


def set_grid_color(r, g, b):
    pixels.fill((r, g, b))
    pixels.show()


def take_reading(r, g, b):
    """Flash the grid at (r,g,b), wait to settle, return averaged brightness."""
    set_grid_color(r, g, b)
    time.sleep(SETTLE_TIME)
    value = read_sensor()
    set_grid_color(0, 0, 0)
    return value


def measure_dark():
    """Ambient light baseline with the grid off."""
    set_grid_color(0, 0, 0)
    time.sleep(SETTLE_TIME)
    return read_sensor()


def calibrate_reference():
    """
    Run with nothing between the grid and sensor to get 'full transmission'
    baseline values per channel. Copy the printed numbers into
    REFERENCE_RGB above.
    """
    print("Calibrating reference (no obstruction)...")
    dark = measure_dark()
    r = take_reading(255, 0, 0) - dark
    g = take_reading(0, 255, 0) - dark
    b = take_reading(0, 0, 255) - dark
    print("REFERENCE_RGB = {{'r': {}, 'g': {}, 'b': {}}}".format(
        int(r), int(g), int(b)
    ))


def measure_popsicle():
    """
    Take one full R/G/B reading through the popsicle, dark-subtracted and
    normalized against REFERENCE_RGB. Returns (raw_rgb, normalized_rgb).
    """
    dark = measure_dark()

    raw_r = max(take_reading(255, 0, 0) - dark, 0)
    raw_g = max(take_reading(0, 255, 0) - dark, 0)
    raw_b = max(take_reading(0, 0, 255) - dark, 0)

    corr_r = raw_r / REFERENCE_RGB["r"] if REFERENCE_RGB["r"] else 0
    corr_g = raw_g / REFERENCE_RGB["g"] if REFERENCE_RGB["g"] else 0
    corr_b = raw_b / REFERENCE_RGB["b"] if REFERENCE_RGB["b"] else 0

    total = corr_r + corr_g + corr_b
    if total > 0:
        norm = (corr_r / total, corr_g / total, corr_b / total)
    else:
        norm = (0, 0, 0)

    return (raw_r, raw_g, raw_b), norm


def calibrate_flavor(name):
    """
    Run with a known-flavor pop in the rig to record its signature. Copy
    the printed line into KNOWN_FLAVORS above.
    """
    print("Calibrating flavor '{}'...".format(name))
    _, norm = measure_popsicle()
    print('"{}": ({:.3f}, {:.3f}, {:.3f}),'.format(name, *norm))


def classify_flavor(norm):
    """
    Nearest-neighbor match against KNOWN_FLAVORS by Euclidean distance in
    normalized RGB space. Returns (name, distance) or (None, None) if no
    flavors are calibrated yet, or ("Unknown", distance) if the closest
    match is still farther than MATCH_THRESHOLD.
    """
    if not KNOWN_FLAVORS:
        return None, None

    best_name = None
    best_dist = None
    for name, ref in KNOWN_FLAVORS.items():
        dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(norm, ref)))
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best_name = name

    if best_dist > MATCH_THRESHOLD:
        return "Unknown", best_dist
    return best_name, best_dist


def flavor_sound_path(name):
    filename = name.lower().replace(" ", "_").replace("-", "_") + ".wav"
    return "{}/{}".format(SOUND_DIR, filename)


def speak(name):
    """Play the WAV clip matching this flavor name (or unknown.wav)."""
    path = flavor_sound_path(name) if name != "Unknown" else "{}/unknown.wav".format(SOUND_DIR)
    try:
        with open(path, "rb") as f:
            wave = audiocore.WaveFile(f)
            audio.play(wave)
            while audio.playing:
                time.sleep(0.01)
    except OSError:
        print("(missing sound file: {})".format(path))


def main():
    print("Popsicle spectrophotometer ready.")
    print("Press Ctrl+C to stop.\n")

    last_spoken = None

    while True:
        raw, norm = measure_popsicle()
        print("raw  R={:.0f} G={:.0f} B={:.0f}".format(*raw))
        print("norm R={:.2f} G={:.2f} B={:.2f}".format(*norm))

        name, dist = classify_flavor(norm)
        if name is None:
            print("No flavors calibrated yet -- see KNOWN_FLAVORS.\n")
        else:
            print("Best match: {} (distance {:.3f})\n".format(name, dist))
            if name != last_spoken:
                speak(name)
                last_spoken = name

        time.sleep(1.0)


if __name__ == "__main__":
    # First run calibrate_reference(), then calibrate_flavor() for each
    # flavor, filling in REFERENCE_RGB / KNOWN_FLAVORS above as you go.
    # Once both are populated, switch to main().
    main()
