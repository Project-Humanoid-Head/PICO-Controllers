# Blink test: shows different blinks with the eyelid(s).
# Start in the REPL with:  import blink_test      (stop any time with Ctrl+C)
# Run it again with:       blink_test.run()
# Single blinks:           blink_test.blink()   or e.g. blink_test.blink(amount=0.5)
#
# Uses EYELIDS_OPEN and EYELIDS_CLOSED from config. The eye itself is not moved.

import time
from machine import I2C, Pin
from pca9685 import PCA9685
import config as cfg

# A normal human blink: closing is fast, opening a bit slower.
CLOSE_MS = 100       # open -> closed
HOLD_MS = 50         # stay closed
OPEN_MS = 180        # closed -> open
DT_MS = 10           # one update every 10 ms

CENTER_US = (cfg.MIN_US + cfg.MAX_US) / 2
US_PER_DEG = (cfg.MAX_US - cfg.MIN_US) / cfg.RANGE_DEG
LIDS = list(cfg.EYELIDS_OPEN)

i2c = I2C(cfg.I2C_ID, sda=Pin(cfg.SDA_PIN), scl=Pin(cfg.SCL_PIN), freq=cfg.I2C_FREQ)
pca = PCA9685(i2c, cfg.PCA_ADDR)


def set_servo(k, a):
    pca.set_pulse_us(cfg.SERVOS[k], CENTER_US + a * US_PER_DEG)


def lids_at(closed):
    """closed: 0 = open, 1 = closed, 0.5 = half closed."""
    for k in LIDS:
        o, c = cfg.EYELIDS_OPEN[k], cfg.EYELIDS_CLOSED[k]
        set_servo(k, o + (c - o) * closed)


def lids_move(start, end, ms):
    steps = max(1, ms // DT_MS)
    for i in range(1, steps + 1):
        t = i / steps
        s = t * t * (3 - 2 * t)          # smooth start and stop
        lids_at(start + (end - start) * s)
        time.sleep_ms(DT_MS)


def blink(close_ms=CLOSE_MS, hold_ms=HOLD_MS, open_ms=OPEN_MS, amount=1.0):
    """One blink from open. amount: 1 = fully closed, 0.5 = half."""
    lids_move(0, amount, close_ms)
    time.sleep_ms(hold_ms)
    lids_move(amount, 0, open_ms)


def run():
    print("Blink test - Ctrl+C to stop")
    print("3 normal blinks")
    for _ in range(3):
        blink()
        time.sleep_ms(1500)
    print("double blink")
    blink()
    time.sleep_ms(150)
    blink()
    time.sleep_ms(1500)
    print("slow blink")
    blink(close_ms=400, hold_ms=300, open_ms=600)
    time.sleep_ms(1500)
    print("half blink")
    blink(amount=0.5)
    time.sleep_ms(1500)
    print("sleepy: close slowly, wait, open")
    lids_move(0, 0.6, 1500)
    time.sleep_ms(1000)
    lids_move(0.6, 1, 800)
    time.sleep_ms(800)
    lids_move(1, 0, 400)
    print("done - run again with:  blink_test.run()")


# --- start ---------------------------------------------------------------
if not LIDS:
    print("No eyelids in EYELIDS_OPEN in config.py")
else:
    lids_at(0)                        # first command: the lid jumps to open
    time.sleep_ms(1000)
    run()
