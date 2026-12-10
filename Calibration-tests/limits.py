# Servo limits: for each servo, find how far it can go each way and save it.
# Start in the REPL with:  import limits
#
# Keys:  1..9   select servo              + / -  angle +-1 deg (hold for repeat)
#        l      save current angle as the LOW limit of the selected servo
#        h      save current angle as the HIGH limit of the selected servo
#        c      move all servos to the middle of their limits (0 deg if not
#               both limits are saved), one after another
#        q      quit and show the table
#
# Nothing is clamped here (only the servo's own +-135 deg), so move slowly
# near the ends and stop before anything binds or the servo buzzes.

import sys
import json
import time
from machine import I2C, Pin
from pca9685 import PCA9685
import config as cfg

CENTER_US = (cfg.MIN_US + cfg.MAX_US) / 2
US_PER_DEG = (cfg.MAX_US - cfg.MIN_US) / cfg.RANGE_DEG
MAX_ANGLE = cfg.RANGE_DEG / 2
KEYS = sorted(cfg.SERVOS)
NAMES = getattr(cfg, "SERVO_NAMES", {})

i2c = I2C(cfg.I2C_ID, sda=Pin(cfg.SDA_PIN), scl=Pin(cfg.SCL_PIN), freq=cfg.I2C_FREQ)
pca = PCA9685(i2c, cfg.PCA_ADDR)


def load_limits():
    try:
        with open(cfg.LIMITS_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_limits():
    with open(cfg.LIMITS_FILE, "w") as f:
        json.dump(limits, f)


def name(k):
    return NAMES.get(k, "servo " + k)


def limits_text(k):
    lo, hi = limits.get(k, [None, None])
    return "low %s, high %s" % ("-" if lo is None else "%+d" % lo,
                                "-" if hi is None else "%+d" % hi)


def middle(k):
    lo, hi = limits.get(k, [None, None])
    if lo is None or hi is None:
        return 0
    return int((lo + hi) / 2)


def drive(k):
    pca.set_pulse_us(cfg.SERVOS[k], CENTER_US + angles[k] * US_PER_DEG)


limits = load_limits()                # "1" -> [low, high] in deg
angles = {k: 0 for k in KEYS}
selected = None

print("Servo limits - saved in %s" % cfg.LIMITS_FILE)
print("Keys: 1..9 servo, +/- 1 deg, l save low, h save high, c all to middle, q quit")
for k in KEYS:
    print("  %s  %-16s ch%-2d  %s" % (k, name(k), cfg.SERVOS[k], limits_text(k)))

while True:
    c = sys.stdin.read(1)

    if c == "q":
        print("\nquit - limits:")
        for k in KEYS:
            lo, hi = limits.get(k, [None, None])
            warn = ""
            if lo is None or hi is None:
                warn = "  <- not complete"
            elif lo >= hi:
                warn = "  <- low is not below high"
            print("  %s  %-16s %s%s" % (k, name(k), limits_text(k), warn))
        break

    if c in cfg.SERVOS:
        selected = c
        print("%s selected (now %+d deg, %s)" % (name(c), angles[c], limits_text(c)))

    elif c in ("+", "-"):
        if selected is None:
            print("select a servo first")
            continue
        step = cfg.STEP_DEG if c == "+" else -cfg.STEP_DEG
        angles[selected] = int(max(-MAX_ANGLE, min(MAX_ANGLE, angles[selected] + step)))
        drive(selected)
        print("%s: %+d deg" % (name(selected), angles[selected]))

    elif c in ("l", "h"):
        if selected is None:
            print("select a servo first")
            continue
        lo, hi = limits.get(selected, [None, None])
        if c == "l":
            lo = angles[selected]
        else:
            hi = angles[selected]
        limits[selected] = [lo, hi]
        save_limits()
        print("%s: saved %s" % (name(selected), limits_text(selected)))

    elif c == "c":
        for k in KEYS:
            angles[k] = middle(k)
            drive(k)
            time.sleep_ms(300)        # one at a time (USB power)
        print("all servos at the middle of their limits: "
              + "  ".join("%s:%+d" % (k, angles[k]) for k in KEYS))
