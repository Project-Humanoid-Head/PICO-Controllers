# Minimal PCA9685 driver for MicroPython (servo use).
# NICO head - Pico 2 firmware, test version.

import time

_MODE1 = 0x00
_MODE2 = 0x01
_LED0_ON_L = 0x06
_ALL_LED_ON_L = 0xFA
_PRESCALE = 0xFE

_RESTART = 0x80
_AI = 0x20        # register auto-increment
_SLEEP = 0x10
_OUTDRV = 0x04    # totem-pole outputs (right for servo signal lines)


class PCA9685:
    def __init__(self, i2c, address=0x40, freq=50, osc_hz=25_000_000):
        # osc_hz: the chip's internal oscillator is nominally 25 MHz but real
        # chips are often a few % off. Per-servo limits absorb that error.
        self.i2c = i2c
        self.address = address
        self.osc_hz = osc_hz
        self._buf = bytearray(4)
        self._write(_MODE2, _OUTDRV)
        self._write(_MODE1, _AI)          # wake up, auto-increment on
        time.sleep_ms(1)
        self.all_off()                    # no pulses until we ask for them
        self.set_freq(freq)

    def _write(self, reg, value):
        self.i2c.writeto_mem(self.address, reg, bytes([value]))

    def _read(self, reg):
        return self.i2c.readfrom_mem(self.address, reg, 1)[0]

    def set_freq(self, freq):
        prescale = round(self.osc_hz / (4096 * freq)) - 1
        prescale = max(3, min(255, prescale))
        old = self._read(_MODE1) & 0x7F
        self._write(_MODE1, old | _SLEEP)     # prescale can only be set while asleep
        self._write(_PRESCALE, prescale)
        self._write(_MODE1, old)
        time.sleep_ms(1)
        self._write(_MODE1, old | _RESTART | _AI)
        self.freq = self.osc_hz / (4096 * (prescale + 1))
        self.period_us = 1_000_000 / self.freq

    def set_ticks(self, ch, on, off):
        b = self._buf
        b[0] = on & 0xFF
        b[1] = on >> 8
        b[2] = off & 0xFF
        b[3] = off >> 8
        self.i2c.writeto_mem(self.address, _LED0_ON_L + 4 * ch, b)

    def set_pulse_us(self, ch, us):
        ticks = int(us * 4096 / self.period_us + 0.5)
        self.set_ticks(ch, 0, max(0, min(4095, ticks)))

    def off(self, ch):
        # "full off" bit: no pulses at all -> servo goes limp
        self.set_ticks(ch, 0, 0x1000)

    def all_off(self):
        self.i2c.writeto_mem(self.address, _ALL_LED_ON_L, bytes([0, 0, 0, 0x10]))
