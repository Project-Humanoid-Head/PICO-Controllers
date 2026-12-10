# Config for the servo tools (servo_test, limits, calibrate).

# I2C wiring Pico -> PCA9685
I2C_ID = 0
SDA_PIN = 4          # GP4, pin 6
SCL_PIN = 5          # GP5, pin 7
I2C_FREQ = 100_000
PCA_ADDR = 0x40

# Key -> PCA9685 channel the servo is plugged into
SERVOS = {
    "1": 0,
    "2": 4,
    "3": 8,
}

# Names shown in the tools (optional)
SERVO_NAMES = {
    "1": "eye up-down",
    "2": "eye left-right",
    "3": "eyelid",
}

# Servo (MG90D 270 deg): 500-2500 us covers the full 270 deg, centre 1500 us
MIN_US = 500
MAX_US = 2500
RANGE_DEG = 270

STEP_DEG = 1         # one + or - press

LIMITS_FILE = "limits.json"     # saved on the Pico by limits.py

# --- Eye calibration -----------------------------------------------------
# Servos that move the eyeball, in this order:
#   first  = vertical   (pitch, up-down)
#   second = horizontal (yaw, left-right)
# The eyelid is not part of the gaze calibration.
GAZE_SERVOS = ["1", "2"]

# Which way the eye moves when the servo angle goes UP (+).
# If the first guess for "full up" or "full right" goes the wrong way, flip it.
UP_IS_PLUS = False      # servo 1: + = eye looks DOWN (from the first calibration)
RIGHT_IS_PLUS = True    # servo 2: + = eye looks to the robot's right

# Eyelid angles for "open"; calibrate.py moves the lids there at start.
# Key must be in SERVOS. Set the open angle of servo 3, e.g. {"3": 80}
EYELIDS_OPEN = {"3": 80}         # eyelid: 20 = closed, 80 = open
EYELIDS_CLOSED = {"3": 20}       # used by blink_test.py

# Gaze targets, row by row:  pitch -> the yaw values recorded in that row.
# Values are fractions of the full range: 1 = full, 0.5 = half, 0 = centre.
# Yaw: + = robot's right. Pitch: + = up.
# The rows give the almond shape: wide in the middle, narrow at the top and
# bottom. To make it more pointed, remove -1 and 1 from the +-0.5 rows.
# The 0 row must keep -1 and 1, and the +-1 rows must keep 0.
GAZE_ROWS = {
    1:    [-0.5, 0, 0.5],
    0.5:  [-1, -0.5, 0, 0.5, 1],
    0:    [-1, -0.5, 0, 0.5, 1],
    -0.5: [-1, -0.5, 0, 0.5, 1],
    -1:   [-0.5, 0, 0.5],
}

CAL_FILE = "calibration.json"   # saved on the Pico
