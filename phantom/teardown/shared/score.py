"""Sound for the Phantom film: a low, steady bed, a mechanical accent when parts let go and lock again, soft air
under the camera moves, and thrusters in the flight. Every time is read from the film's timeline.

    bash source/tools/teardown.sh score teardown/shared/score.py
"""
import os
from sfx.score_kit import airy, bed, chords, hz, rattle, rumble, thud
from sfx.synth import click

TIMELINE = "../phantom-film/timeline.json"
OUT = os.path.join(os.environ.get("TEARDOWN_OUT", "teardown-out"), "phantom-score.wav")
TARGET_LUFS = -14.0
SEED = 24
CHORDS = chords("Dm9:D3 F3 A3 C4 E4/D2", "Bbmaj7:Bb2 D3 F3 A3/Bb1", "Fmaj9:F2 C3 E3 G3 A3/F1", "C6:C3 E3 G3 A3/C2")
MOTIF = [(0.5, hz("A4")), (1.5, hz("F4")), (3.0, hz("E4"))]


def score(mix, tl):
    dur = tl["duration"]
    at = lambda frame: tl["fly"] + (frame - 12) / (24 * tl["rate"])      # clip frame to film second, as in film.js
    left, right, low, drums = bed(dur, 96, CHORDS, MOTIF, kicks=(0, 1.5, 2.5), snares=(3,), hats=8, swing=0.0, keys_vel=0.72, keys_lp=3300)
    mix.put_stereo(0, left, right, 0.13)
    mix.put(0, low, 0.15)
    mix.put(0, drums, 0.075)
    # parts let go, one assembly after another
    for i in range(8):
        mix.put(tl["apart"] + 0.12 + 0.13 * i, thud(120 - 6 * i, 0.05, 0.3), 0.10)
        mix.put(tl["apart"] + 0.12 + 0.13 * i, click(1900 + 130 * i, 0.03), 0.06)
    mix.put(tl["apart"] + 0.1, airy(1.8, 300, 1400, 0.7), 0.05)
    for k in ("head", "core", "arm", "wing", "leg", "frame"):
        mix.put(tl[k], airy(1.1, 600, 1500, 0.6), 0.028)
        mix.put(tl[k] + 0.5, click(2300, 0.025), 0.05)
    # and lock again
    mix.put(tl["join"], rattle(1.0, 26, 2600, 3), 0.05)
    mix.put(tl["join"] + 1.02, thud(62, 0.12, 0.5), 0.34)
    mix.put(tl["join"] + 1.02, click(1500, 0.04), 0.10)
    # the flight: lift, hum, boost, roll, touch-down
    lift, boost, brake, land = at(28), at(132), at(280), at(372)
    mix.put(lift, airy(1.6, 180, 1500, 1.0), 0.16)
    mix.put(lift, rumble(land - lift, lambda t: 52 + (26 if boost - lift < t < brake - lift else 0), 0.7), 0.06)
    mix.put(boost - 0.25, airy(1.7, 260, 2600, 1.0), 0.19)
    mix.put(at(196), airy(2.0, 900, 300, 1.0), 0.13)
    mix.put(brake, airy(1.4, 1600, 260, 1.0), 0.12)
    mix.put(land, thud(54, 0.16, 0.6), 0.36)
    mix.put(tl["end"] + 0.4, thud(70, 0.2, 0.7), 0.16)
