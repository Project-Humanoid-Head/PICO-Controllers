# Eye calibration: the eye moves to its best guess for each gaze target,
# you correct it with the keys and press r to record.
# Start in the REPL with:  import calibrate
#
# Keys:  1/2    select servo (GAZE_SERVOS in config: 1 = up-down, 2 = left-right)
#        + / -  angle +-1 deg (hold for repeat), stays within the saved limits
#        r      record this target and go to the next one
#        n / p  next / previous target (without recording)
#        g      go back to this target's position (recorded or guessed)
#        q      quit
#
# How the guess works:
#   centre      = recorded centre, or the middle of each servo's limits
#   right/left  = recorded "full right" / "full left" minus the centre;
#                 before it is recorded: servo 2 at its limit on that side
#   up/down     = recorded "full up" / "full down" minus the centre;
#                 before it is recorded: servo 1 at its limit on that side
#   a target    = centre + its share of right/left + its share of up/down
#                 e.g. "half right, full up" = centre + 0.5*right + 1*up
# Which limit is "up" / "right" is set by UP_IS_PLUS / RIGHT_IS_PLUS in config.

import sys
import json
import time
from machine import I2C, Pin
from pca9685 import PCA9685
import config as cfg

CENTER_US = (cfg.MIN_US + cfg.MAX_US) / 2
US_PER_DEG = (cfg.MAX_US - cfg.MIN_US) / cfg.RANGE_DEG
MAX_ANGLE = cfg.RANGE_DEG / 2
KEYS = cfg.GAZE_SERVOS               # only the eye servos, not the eyelids
MS_PER_DEG = 15                      # speed of the automatic moves

i2c = I2C(cfg.I2C_ID, sda=Pin(cfg.SDA_PIN), scl=Pin(cfg.SCL_PIN), freq=cfg.I2C_FREQ)
pca = PCA9685(i2c, cfg.PCA_ADDR)


# --- files ---------------------------------------------------------------
def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_points():
    data = {
        "rows": [[p, cfg.GAZE_ROWS[p]] for p in sorted(cfg.GAZE_ROWS, reverse=True)],
        "servos": KEYS,
        "points": points,        # "yaw,pitch" -> [angle of each GAZE_SERVOS servo] in deg
    }
    with open(cfg.CAL_FILE, "w") as f:
        json.dump(data, f)


points = load_json(cfg.CAL_FILE).get("points", {})
limits = load_json(cfg.LIMITS_FILE)   # from limits.py


# --- limits --------------------------------------------------------------
def lim(k):
    lo, hi = limits.get(k, [None, None])
    lo = -MAX_ANGLE if lo is None else lo
    hi = MAX_ANGLE if hi is None else hi
    return min(lo, hi), max(lo, hi)


def clamp(k, a):
    lo, hi = lim(k)
    return int(max(lo, min(hi, a)))


def middle(k):
    lo, hi = lim(k)
    return int((lo + hi) / 2)


# --- targets -------------------------------------------------------------
def point_key(yaw, pitch):
    return "%g,%g" % (yaw, pitch)


def label(yaw, pitch):
    def part(v, neg, pos):
        if v == 0:
            return None
        amount = "full" if abs(v) == 1 else "half" if abs(v) == 0.5 else "%g" % abs(v)
        return "%s %s" % (amount, pos if v > 0 else neg)
    parts = [s for s in (part(yaw, "left", "right"), part(pitch, "down", "up")) if s]
    return ", ".join(parts) if parts else "centre"


# centre, then the 4 full directions, then the rest row by row (GAZE_ROWS)
FIRST = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
targets = [(y, p) for p in sorted(cfg.GAZE_ROWS, reverse=True) for y in sorted(cfg.GAZE_ROWS[p])]
targets = [t for t in FIRST if t in targets] + [t for t in targets if t not in FIRST]


# --- the guess -----------------------------------------------------------
def rec(y, p):
    return points.get(point_key(y, p))


def centre_angles():
    return rec(0, 0) or [middle(k) for k in KEYS]


def limit_direction(axis, plus_is_this_way, this_way):
    """Change from the centre to the servo's limit on one side.
    axis 0 = vertical servo, 1 = horizontal servo (GAZE_SERVOS order)."""
    k = KEYS[axis]
    if k not in limits:
        return None                    # no limits saved -> no guess
    lo, hi = lim(k)
    end = hi if plus_is_this_way == this_way else lo
    v = [0] * len(KEYS)
    v[axis] = end - centre_angles()[axis]
    return v


def directions(pos_target, neg_target, axis, plus_is_pos):
    """Change of servo angles from the centre to the + side and to the - side.
    Uses the recorded full points; a side not recorded yet uses the limit."""
    c = centre_angles()
    rp, rn = rec(*pos_target), rec(*neg_target)
    vp = [a - b for a, b in zip(rp, c)] if rp else limit_direction(axis, plus_is_pos, True)
    vn = [a - b for a, b in zip(rn, c)] if rn else limit_direction(axis, plus_is_pos, False)
    return vp, vn


def target_angles(y, p):
    """Recorded angles, or the guess. Returns (angles, how)."""
    r = rec(y, p)
    if r:
        return list(r), "recorded"
    a = list(centre_angles())
    how = "guess"
    up, down = directions((0, 1), (0, -1), 0, cfg.UP_IS_PLUS)
    right, left = directions((1, 0), (-1, 0), 1, cfg.RIGHT_IS_PLUS)
    for amount, vpos, vneg in ((y, right, left), (p, up, down)):
        if amount == 0:
            continue
        v = vpos if amount > 0 else vneg
        if v is None:
            how = "no limits saved - move it yourself"
            continue
        a = [x + abs(amount) * d for x, d in zip(a, v)]
    return [clamp(k, x) for k, x in zip(KEYS, a)], how


# --- servos --------------------------------------------------------------
angles = {k: middle(k) for k in KEYS}


def set_servo(k, a):
    pca.set_pulse_us(cfg.SERVOS[k], CENTER_US + a * US_PER_DEG)


def move_to(new):
    """Move all eye servos together in small steps to `new` (list, KEYS order)."""
    start = [angles[k] for k in KEYS]
    n = max(abs(b - a) for a, b in zip(start, new))
    for i in range(1, n + 1):
        for k, a, b in zip(KEYS, start, new):
            set_servo(k, a + (b - a) * i / n)
        time.sleep_ms(MS_PER_DEG)
    for k, b in zip(KEYS, new):
        angles[k] = b
        set_servo(k, b)


def angles_text(values):
    return "  ".join("%s:%+d" % (k, v) for k, v in zip(KEYS, values))


def go_to_target():
    global guess
    y, p = targets[idx]
    guess, how = target_angles(y, p)
    print("\n[%d/%d] %s  (yaw %g, pitch %g)  -> %s  [%s]"
          % (idx + 1, len(targets), label(y, p), y, p, how, angles_text(guess)))
    move_to(guess)


# --- start ---------------------------------------------------------------
print("Eye calibration - %d targets, %d already recorded in %s"
      % (len(targets), sum(1 for t in targets if point_key(*t) in points), cfg.CAL_FILE))
print("Limits: " + ("  ".join("%s:%s" % (k, limits[k]) for k in KEYS if k in limits)
                    or "none saved - run limits.py first"))
print("Keys: %s servo, +/- 1 deg" % "/".join(KEYS) + ", r record, n/p next/prev, g back to target, q quit")

for k, a in getattr(cfg, "EYELIDS_OPEN", {}).items():
    set_servo(k, a)                   # open the lids, one at a time
    time.sleep_ms(300)

idx = 0
selected = None
guess = None
go_to_target()

while True:
    c = sys.stdin.read(1)

    if c == "q":
        missing = [label(*t) for t in targets if point_key(*t) not in points]
        print("\nquit - %d/%d targets recorded" % (len(targets) - len(missing), len(targets)))
        if missing:
            print("missing: " + "; ".join(missing))
        break

    if c in KEYS:
        selected = c
        print("servo %s selected (now %+d deg)" % (c, angles[c]))

    elif c in ("+", "-"):
        if selected is None:
            print("select a servo first (%s)" % "/".join(KEYS))
            continue
        step = cfg.STEP_DEG if c == "+" else -cfg.STEP_DEG
        new = clamp(selected, angles[selected] + step)
        if new == angles[selected]:
            print("servo %s: at its limit (%+d deg)" % (selected, new))
            continue
        angles[selected] = new
        set_servo(selected, new)
        print("servo %s: %+d deg   [%s]" % (selected, new,
                                             angles_text([angles[k] for k in KEYS])))

    elif c == "r":
        y, p = targets[idx]
        final = [angles[k] for k in KEYS]
        points[point_key(y, p)] = final
        save_points()
        print("recorded %s: %s   (correction %s)"
              % (label(y, p), angles_text(final),
                 angles_text([a - b for a, b in zip(final, guess)])))
        if idx < len(targets) - 1:
            idx += 1
            go_to_target()
        else:
            print("that was the last target")

    elif c == "n":
        if idx < len(targets) - 1:
            idx += 1
            go_to_target()

    elif c == "p":
        if idx > 0:
            idx -= 1
            go_to_target()

    elif c == "g":
        go_to_target()