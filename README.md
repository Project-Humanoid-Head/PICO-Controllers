# PICO-controllers
**Raspberry Pi Pico 2 Firmware for the Servos of the Humanoid Head (MicroPython)**

This repository contains the code for the Raspberry Pi Pico 2 inside the humanoid head. The Pico is the head's **motion controller**: it drives all servos (eyes, eyelids and later the face) through **PCA9685 16-channel PWM drivers** over I2C. The Raspberry Pi 5 is the master: it handles vision and behaviour and will send movement commands to the Pico over USB. The Pico only takes care of moving the servos safely and smoothly.

## System Overview
| Part | Role |
| :--- | :--- |
| **Raspberry Pi 5** (master) | cameras, ToF sensors, vision, behaviour; sends commands to the Pico over USB ([RPI5-Backend](https://github.com/Project-Humanoid-Head/RPI5-Backend)) |
| **Raspberry Pi Pico 2** (slave) | servo control through the PCA9685 drivers (this repository) |
| **2x PCA9685** | 16-channel servo drivers on one I2C bus (`0x40`, `0x41`) |
| **Servos** | 1x DS3218 (20 kg, 270°) and 16x MG90D (270°) |

## Repository Structure
| Folder | Description | Status |
| :--- | :--- | :--- |
| [`Calibration-tests/`](Calibration-tests/) | Servo test, servo limits, gaze calibration of the eye, motion and blink tests — see its [README](Calibration-tests/README.md) | ✅ working |
| Main firmware | Command protocol with the Pi 5, servo table for all servos, smooth movement, watchdog | 🔜 planned |

## Current Status
* One eye is working: up-down and left-right movement plus the eyelid, driven by 3 MG90D servos.
* The eye's servo limits and its gaze calibration are measured and stored in `Calibration-tests/`.
* The eye can move smoothly to any gaze direction inside its almond-shaped range, and can blink.
* For now the Pico runs on its own and is controlled from a PC over USB.

## Getting Started
1. Install **MicroPython** on the Pico 2 (firmware for **RPI_PICO2** from [micropython.org](https://micropython.org/download/RPI_PICO2/)).
2. Install **mpremote** on the PC: `pip install mpremote`
3. Follow the [Calibration-tests README](Calibration-tests/README.md) for wiring, uploading the code and running the tools.

## Tools
* **MicroPython** on the Pico 2
* **mpremote** for uploading files and for the Pico's console
* **VS Code** for editing
