# Motion test: shows the eye movement using the calibration.
# Start in the REPL with:  import motion_test      (stop any time with Ctrl+C)
# Run it again with:       motion_test.run()      or  motion_test.run(3)  for 3 times
#
# Sequence: centre -> up -> down -> centre -> left -> right -> centre
#           -> roll around the eye along the almond shape -> centre

import math
import time
from machine import I2C, Pin
from pca9685 import PCA9685
import config as cfg
import gaze

SPEED = 0.8          # straight moves: gaze units per second (full left -> full right = 2.5 s)
ROLL_S = 4.0         # one roll around the eye, seconds
ROLL_ROUNDS = 2
ROLL_SIZE = 0.9      # 1 = along the edge of the almond, smaller = further inside
PAUSE_MS = 500       # pause at each end point
DT_MS = 20           # one update every 20 ms (50 per second)

CENTER_US = (cfg.MIN_US + cfg.MAX_US) / 2
US_PER_DEG = (cfg.MAX_US - cfg.MIN_US) / cfg.RANGE_DEG
KEYS = gaze.servo_keys()

i2c = I2C(cfg.I2C_ID, sda=Pin(cfg.SDA_PIN), scl=Pin(cfg.SCL_PIN), freq=cfg.I2C_FREQ)
pca = PCA9685(i2c, cfg.PCA_ADDR)

cur = [0.0, 0.0]     # current gaze (yaw, pitch)


def set_servo(k, a):
    pca.set_pulse_us(cfg.SERVOS[k], CENTER_US + a * US_PER_DEG)


def look(yaw, pitch):
    for k, a in zip(KEYS, gaze.gaze_angles(yaw, pitch)):
        set_servo(k, a)
    cur[0], cur[1] = yaw, pitch


def move(yaw, pitch, name):
    """Straight move from the current gaze, slow at the start and end."""
    print("%-8s yaw %+.1f  pitch %+.1f" % (name, yaw, pitch))
    y0, p0 = cur
    dist = math.sqrt((yaw - y0) ** 2 + (pitch - p0) ** 2)
    steps = max(1, int(dist / SPEED * 1000 / DT_MS))
    for i in range(1, steps + 1):
        t = i / steps
        s = t * t * (3 - 2 * t)          # smooth start and stop
        look(y0 + (yaw - y0) * s, p0 + (pitch - p0) * s)
        time.sleep_ms(DT_MS)
    time.sleep_ms(PAUSE_MS)


def roll_point(a):
    """Point on the almond-shaped loop at angle a (0 = top, then right, bottom, left)."""
    lo, hi = gaze.pitch_range()
    c = math.cos(a)
    pitch = ROLL_SIZE * c * (hi if c > 0 else -lo)
    left, right = gaze.edges(pitch)
    u = (ROLL_SIZE * math.sin(a) + 1) / 2          # 0 = left edge, 1 = right edge
    return left + u * (right - left), pitch


def roll():
    """Loop around the eye following the almond shape, starting at the top."""
    y, p = roll_point(0)
    move(y, p, "top")
    print("roll     %d x around" % ROLL_ROUNDS)
    steps = int(ROLL_S * 1000 / DT_MS) * ROLL_ROUNDS
    for i in range(1, steps + 1):
        look(*roll_point(2 * math.pi * ROLL_ROUNDS * i / steps))
        time.sleep_ms(DT_MS)
    time.sleep_ms(PAUSE_MS)


# --- run -----------------------------------------------------------------
for k, a in getattr(cfg, "EYELIDS_OPEN", {}).items():
    set_servo(k, a)
    time.sleep_ms(300)

look(0, 0)                    # first command: the eye jumps to the centre
time.sleep_ms(1000)


def run(times=1):
    """The whole sequence. Repeat with motion_test.run() or motion_test.run(3)."""
    for n in range(times):
        print("Motion test %d/%d - Ctrl+C to stop" % (n + 1, times))
        move(0, 1, "up")
        move(0, -1, "down")
        move(0, 0, "centre")
        move(-1, 0, "left")
        move(1, 0, "right")
        move(0, 0, "centre")
        roll()
        move(0, 0, "centre")
    print("done - run again with:  motion_test.run()")


run()