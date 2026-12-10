# Calibration-tests
**Servo Limits, Gaze Calibration and Motion Tests for the Eye**

Part of [PICO-controllers](../README.md). These are the first tools for the eye: they move the servos by hand, find the safe limits of each servo, calibrate the gaze and demonstrate movement and blinking.

## Hardware Requirements
* **Raspberry Pi Pico 2** (RP2350) with MicroPython
* **1x PCA9685** 16-channel servo driver (I2C address `0x40`, A0 not bridged)
* **3x MG90D** micro servos (270°) — eye up-down, eye left-right, eyelid

## Wiring & Pinout
The PCA9685 is connected to the Pico's I2C0 bus.

| Pico 2 pin | PCA9685 pin | Note |
| :--- | :--- | :--- |
| Pin 6 / `GP4` | `SDA` | I2C0 data |
| Pin 7 / `GP5` | `SCL` | I2C0 clock |
| Pin 36 / `3V3 OUT` | `VCC` | logic power |
| Pin 38 / `GND` | `GND` | common ground |
| Pin 40 / `VBUS` | `V+` | servo power (temporary, 5 V from the PC's USB) |

| Servo | PCA9685 channel | Key in the tools |
| :--- | :--- | :--- |
| Eye up-down | `0` | `1` |
| Eye left-right | `4` | `2` |
| Eyelid | `8` | `3` |

> **⚠️ Power Note:** Powering the servos from the PC's USB (`VBUS`) gives only about 0.5–0.9 A. This is enough for testing without load, but if the Pico disconnects or resets while the servos move, they are drawing too much current. In the final design the servo power comes from an XL4015 step-down converter set to 6.0 V on the PCA9685's screw terminal.

## Files
| File | Description |
| :--- | :--- |
| `config.py` | All settings: I2C pins, servo channels, servo pulse range, eyelid angles, gaze directions and the almond-shaped calibration grid |
| `pca9685.py` | Minimal PCA9685 driver (50 Hz PWM, pulse width in µs) |
| `servo_test.py` | Simple test: select a servo and move it by ±1° |
| `limits.py` | Finds and saves the safe low/high limit of each servo → `limits.json` |
| `calibrate.py` | Gaze calibration: records the servo angles for each gaze target → `calibration.json` |
| `gaze.py` | Converts a gaze direction (yaw, pitch) into servo angles using the calibration |
| `motion_test.py` | Demo: up-down, left-right and a roll around the eye along the almond shape |
| `blink_test.py` | Demo: normal, double, slow and half blinks |
| `limits.json` | Measured servo limits (degrees from the servo centre) |
| `calibration.json` | Measured gaze calibration |

## Step 1: Installing MicroPython on the Pico
1. Download the latest `.uf2` firmware for **RPI_PICO2** from [micropython.org](https://micropython.org/download/RPI_PICO2/).
2. Hold the **BOOTSEL** button while plugging the Pico into the PC. It appears as a USB drive named `RP2350`.
3. Drag the `.uf2` file onto the drive. The Pico restarts with MicroPython.

## Step 2: Installing mpremote
The tools react to single key presses, so they need a terminal that sends every key immediately. We use `mpremote`:
```bash
pip install mpremote
```
> **Note:** Only one program can use the Pico's serial port at a time. Close Thonny and disconnect or disable the MicroPico extension in VS Code before using `mpremote`.

## Step 3: Uploading the Code
Clone the repository and upload the folder's files to the Pico (replace `COM7` with your port; on Linux it is usually `/dev/ttyACM0`):
```bash
git clone https://github.com/Project-Humanoid-Head/PICO-controllers.git
cd PICO-controllers/Calibration-tests
mpremote connect COM7 cp config.py pca9685.py servo_test.py limits.py calibrate.py gaze.py motion_test.py blink_test.py limits.json calibration.json :
```
Then open the Pico's console:
```bash
mpremote connect COM7 repl
```
Press **Enter** to get the `>>>` prompt. Every tool below is started from this prompt.

## Step 4: Finding the Servo Limits
```python
import limits
```

| Key | Action |
| :--- | :--- |
| `1` `2` `3` | select servo |
| `+` / `-` | move the selected servo by ±1° |
| `l` / `h` | save the current angle as the low / high limit |
| `c` | move all servos to the middle of their limits |
| `q` | quit and show the table |

Start with `c`, then move each servo towards both ends and save the limit just before the mechanism binds or the servo buzzes. Limits are saved to `limits.json` immediately.

## Step 5: Calibrating the Gaze
The up-down and left-right movements of the eye affect each other, so the eye is calibrated at a set of gaze targets. The targets form an **almond shape** (defined by `GAZE_ROWS` in `config.py`): full left and right only in the middle rows, half left and right at full up and full down — 21 targets in total.
```python
import calibrate
```

| Key | Action |
| :--- | :--- |
| `1` / `2` | select servo (up-down / left-right) |
| `+` / `-` | correct the selected servo by ±1° (stays within the limits) |
| `r` | record this target and go to the next one |
| `n` / `p` | next / previous target without recording |
| `g` | go back to this target's position |
| `q` | quit and list the missing targets |

For every target the eye first moves to a guess: the centre, the four full directions (from the servo limits) and then combinations of the already recorded directions. You only correct the position and press `r`. The calibration is saved to `calibration.json` after every recording, so it can be interrupted and continued later. Yaw `+` means the **robot's right**, pitch `+` means up.

Between the recorded targets, `gaze.py` blends the nearest recorded points, so a smooth gaze path gives a smooth eye movement. A gaze outside the almond is moved to its edge.

## Step 6: Running the Tests
**Motion test** — centre → up → down → left → right → roll around the almond shape:
```python
import motion_test
motion_test.run()        # run again
motion_test.run(3)       # run 3 times
```
**Blink test** — normal, double, slow and half blinks:
```python
import blink_test
blink_test.run()         # run again
blink_test.blink()       # a single blink
```
Speeds and sizes can be changed with the constants at the top of each file.

## Copying the Results to the PC
After a new limits measurement or calibration, copy the files back into `Calibration-tests/` and commit them:
```bash
mpremote connect COM7 cp :limits.json :calibration.json .
```

## Troubleshooting
| Problem | Solution |
| :--- | :--- |
| `Access denied` / `no device found` | Another program (Thonny, MicroPico) holds the port. Close it, replug the Pico and use `mpremote connect COM7 ...` |
| Enter and Ctrl+C do nothing in the REPL | The Pico is stuck in raw REPL mode. Press `Ctrl+B`, then Enter |
| `PCA9685 NOT found` / I2C error | Check SDA/SCL (often swapped), `VCC` (3V3) and `GND` |
| The Pico resets while servos move | Not enough current from USB — move slower or use the external servo supply |
| A tool does not start again after `import` | MicroPython imports a file only once. Press `Ctrl+D` (soft reset), then import again |
| To leave `mpremote` | Press `Ctrl+]` |
