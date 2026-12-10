# Servo test: select a servo with 1 / 2 / 3, change its angle with + / -.
# Start in the MicroPico vREPL with:  import servo_test
# Stop with q (or Ctrl+C).

import sys
from machine import I2C, Pin
from pca9685 import PCA9685
import config as cfg

CENTER_US = (cfg.MIN_US + cfg.MAX_US) / 2
US_PER_DEG = (cfg.MAX_US - cfg.MIN_US) / cfg.RANGE_DEG
MAX_ANGLE = cfg.RANGE_DEG / 2

i2c = I2C(cfg.I2C_ID, sda=Pin(cfg.SDA_PIN), scl=Pin(cfg.SCL_PIN), freq=cfg.I2C_FREQ)
pca = PCA9685(i2c, cfg.PCA_ADDR)

angles = {key: 0 for key in cfg.SERVOS}   # angle from centre, in degrees
selected = None

print("Keys: 1/2/3 = select servo, + / - = angle +-%d deg, q = quit" % cfg.STEP_DEG)

while True:
    c = sys.stdin.read(1)

    if c == "q":
        print("quit")
        break

    if c in cfg.SERVOS:
        selected = c
        print("servo %s selected (channel %d), angle %+d deg"
              % (c, cfg.SERVOS[c], angles[c]))

    elif c in ("+", "-"):
        if selected is None:
            print("select a servo first (1/2/3)")
            continue
        step = cfg.STEP_DEG if c == "+" else -cfg.STEP_DEG
        a = max(-MAX_ANGLE, min(MAX_ANGLE, angles[selected] + step))
        angles[selected] = a
        us = CENTER_US + a * US_PER_DEG
        pca.set_pulse_us(cfg.SERVOS[selected], us)
        print("servo %s: %+d deg (%d us)" % (selected, a, us))
