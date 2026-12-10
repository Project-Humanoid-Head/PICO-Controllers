# Gaze -> servo angles, using the calibration table (calibration.json).
#
# gaze_angles(yaw, pitch) returns the angles of the GAZE_SERVOS servos.
# yaw, pitch go from -1 to +1 (yaw + = robot's right, pitch + = up).
#
# The recorded points form the almond shape from GAZE_ROWS in config.
# A gaze outside the almond is pulled to its edge. Inside, the angles are
# blended from the two nearest rows; the yaw is measured relative to the
# almond's width at that height, so the edges of the shape are followed
# smoothly and only recorded points are used.

import json
import config as cfg

MAX_ANGLE = cfg.RANGE_DEG / 2


def _load(path):
    with open(path) as f:
        return json.load(f)


_cal = _load(cfg.CAL_FILE)
_POINTS = _cal["points"]
_KEYS = _cal["servos"]
_ROWS = [(p, sorted(cfg.GAZE_ROWS[p])) for p in sorted(cfg.GAZE_ROWS)]   # bottom -> top

try:
    _LIMITS = _load(cfg.LIMITS_FILE)
except (OSError, ValueError):
    _LIMITS = {}


def _key(y, p):
    return "%g,%g" % (y, p)


_missing = [_key(y, p) for p, ys in _ROWS for y in ys if _key(y, p) not in _POINTS]
if _missing:
    raise ValueError("calibration is missing points: " + " ".join(_missing)
                     + " - run calibrate.py")


def _row_pair(pitch):
    """The two rows around `pitch`, and how far between them (0..1)."""
    pitch = max(_ROWS[0][0], min(_ROWS[-1][0], pitch))
    for j in range(len(_ROWS) - 2):
        if pitch <= _ROWS[j + 1][0]:
            break
    else:
        j = len(_ROWS) - 2
    p0, p1 = _ROWS[j][0], _ROWS[j + 1][0]
    return j, (pitch - p0) / (p1 - p0)


def edges(pitch):
    """Left and right edge of the almond (yaw) at this pitch."""
    j, t = _row_pair(pitch)
    ys0, ys1 = _ROWS[j][1], _ROWS[j + 1][1]
    return ys0[0] + (ys1[0] - ys0[0]) * t, ys0[-1] + (ys1[-1] - ys0[-1]) * t


def pitch_range():
    return _ROWS[0][0], _ROWS[-1][0]


def _along_row(p, ys, y, n):
    """Servo n's angle at yaw y in the row at pitch p (straight lines between points)."""
    y = max(ys[0], min(ys[-1], y))
    if len(ys) == 1:
        return _POINTS[_key(ys[0], p)][n]
    for i in range(len(ys) - 2):
        if y <= ys[i + 1]:
            break
    else:
        i = len(ys) - 2
    t = (y - ys[i]) / (ys[i + 1] - ys[i])
    a = _POINTS[_key(ys[i], p)][n]
    b = _POINTS[_key(ys[i + 1], p)][n]
    return a + (b - a) * t


def _clamp(k, a):
    lo, hi = _LIMITS.get(k, [None, None])
    lo = -MAX_ANGLE if lo is None else lo
    hi = MAX_ANGLE if hi is None else hi
    return max(min(lo, hi), min(max(lo, hi), a))


def gaze_angles(yaw, pitch):
    j, t = _row_pair(pitch)
    (p0, ys0), (p1, ys1) = _ROWS[j], _ROWS[j + 1]
    left, right = edges(pitch)
    yaw = max(left, min(right, yaw))                    # stay inside the almond
    u = (yaw - left) / (right - left) if right > left else 0.5   # 0 = left edge, 1 = right edge
    y0 = ys0[0] + u * (ys0[-1] - ys0[0])                # same relative place in each row
    y1 = ys1[0] + u * (ys1[-1] - ys1[0])
    out = []
    for n, k in enumerate(_KEYS):
        a0 = _along_row(p0, ys0, y0, n)
        a1 = _along_row(p1, ys1, y1, n)
        out.append(_clamp(k, a0 + (a1 - a0) * t))
    return out


def servo_keys():
    return list(_KEYS)