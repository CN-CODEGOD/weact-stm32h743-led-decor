# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 WeAct LED Decor contributors

# WeAct Studio STM32H743: traffic-light states controlled by camera occlusion
#
# Color detection is not used. The camera only detects whether its view is
# blocked. Each time the lens is covered (one occlusion event), the state
# advances:
#   RED -> YELLOW -> GREEN -> RED
#
#   RED    -> all lights steady on
#   YELLOW -> all lights fast flash (200 ms on / 200 ms off)
#   GREEN  -> all lights slow breathing (2 s period)
#
# Red pixels are excluded from the brightness measurement so the red LEDs
# themselves do not interfere. The lens must be uncovered at startup for the
# baseline brightness measurement.
#
# Outputs (Timer 2 hardware PWM):
#   LED1   = A1 (PA1), Timer 2 CH2
#   LED2   = A2 (PA2), Timer 2 CH3
#   LED3   = A3 (PA3), Timer 2 CH4
#   SERIES = A5 (PA5), Timer 2 CH1 (control signal only)
#
# The series LED must be driven through an NPN/MOSFET or relay module.
# Never connect the series LED string directly to A5 or any GPIO.
#
# K1 is not used; the state is fully automatic.

import sensor, math
from machine import Pin, SPI
from st7735 import TFT
import pyb

MODE_NAMES = ('RED', 'YELLOW', 'GREEN')
mode = 0

# For tuning: print brightness / occlusion information.
DEBUG_OCC = False

# Only pixels with LAB A <= 15 are counted, excluding the red LEDs.
NON_RED_THRESHOLD = (0, 100, -128, 15, -128, 127)

# --- LCD (SPI4: SCK=PE12, MOSI=PE14, DC=PE13, CS=PE11, RST=PE15) ---
spi = SPI(-1, baudrate=20000000, polarity=0, phase=0,
          sck=Pin('E12'), mosi=Pin('E14'), miso=Pin('A0'))
dc  = Pin('E13', Pin.OUT, Pin.PULL_NONE)
cs  = Pin('E11', Pin.OUT, Pin.PULL_NONE)
rst = Pin('E15', Pin.OUT, Pin.PULL_NONE)
bl  = Pin('E10', Pin.OUT, Pin.PULL_NONE)

tft = TFT(spi, dc, rst, cs)
tft.init_7735(TFT.GREENTAB80x160)
tft.rotation(3)
tft.fill(tft.BLACK)
bl.value(0)               # backlight ON (active low)

# --- camera ---
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)   # 160x120
# OV7725 on this board is mounted upside down
sensor.set_hmirror(True)
sensor.set_vflip(True)
sensor.skip_frames(time=2000)
# Freeze auto white balance so the camera does not chase the red LEDs.
sensor.set_auto_whitebal(False)
# Freeze exposure and gain so covering the lens really darkens the image.
exposure_us = sensor.get_exposure_us()
gain_db = sensor.get_gain_db()
sensor.set_auto_exposure(False, exposure_us=exposure_us)
sensor.set_auto_gain(False, gain_db=gain_db)

# --- light outputs (Timer 2 hardware PWM) ---
pwm_timer = pyb.Timer(2, freq=1000)
led1 = pwm_timer.channel(2, pyb.Timer.PWM, pin=Pin('A1'))
led2 = pwm_timer.channel(3, pyb.Timer.PWM, pin=Pin('A2'))
led3 = pwm_timer.channel(4, pyb.Timer.PWM, pin=Pin('A3'))
series = pwm_timer.channel(1, pyb.Timer.PWM, pin=Pin('A5'))
led1.pulse_width_percent(0)
led2.pulse_width_percent(0)
led3.pulse_width_percent(0)
series.pulse_width_percent(0)


def set_lights(d1, d2, d3, ds):
    led1.pulse_width_percent(d1)
    led2.pulse_width_percent(d2)
    led3.pulse_width_percent(d3)
    series.pulse_width_percent(ds)


def update_lights(ms, m):
    if m == 0:
        # RED: steady
        set_lights(100, 100, 100, 100)
    elif m == 1:
        # YELLOW: fast flash
        d = 100 if (ms // 200) % 2 == 0 else 0
        set_lights(d, d, d, d)
    else:
        # GREEN: slow breathing
        a = ms * 2.0 * math.pi / 2000.0
        d = int(50 + 50 * math.sin(a))
        set_lights(d, d, d, d)


# Red LEDs on, initial state RED, before measuring the baseline.
mode_start = pyb.millis()
update_lights(0, mode)

# Measure baseline brightness of the uncovered scene (red pixels excluded).
l_sum = 0.0
for i in range(10):
    img = sensor.snapshot()
    crop = img.copy([0, 20, 160, 80])
    st = crop.get_statistics(thresholds=[NON_RED_THRESHOLD])
    l_sum += st.l_mean()
base_l = l_sum / 10.0

# Hysteresis thresholds relative to the uncovered scene.
cover_at = base_l * 0.35
uncover_at = base_l * 0.65
if cover_at < 2.0:
    cover_at = 2.0
if uncover_at < 4.0:
    uncover_at = 4.0

covered = False
cover_count = 0
uncover_count = 0
frame = 0
print('app started: camera occlusion traffic light')
print('baseline=%d cover_at=%d uncover_at=%d' %
      (int(base_l), int(cover_at), int(uncover_at)))

while True:
    img = sensor.snapshot()
    crop = img.copy([0, 20, 160, 80])
    st = crop.get_statistics(thresholds=[NON_RED_THRESHOLD])
    l = st.l_mean()

    if not covered:
        if l < cover_at:
            cover_count += 1
        else:
            cover_count = 0
        if cover_count >= 2:
            covered = True
            cover_count = 0
            mode = (mode + 1) % 3
            mode_start = pyb.millis()
            if DEBUG_OCC:
                print('occ -> state', mode + 1, MODE_NAMES[mode],
                      'l', int(l))
    else:
        if l > uncover_at:
            uncover_count += 1
        else:
            uncover_count = 0
        if uncover_count >= 2:
            covered = False
            uncover_count = 0

    update_lights(pyb.millis() - mode_start, mode)

    crop.draw_rectangle(0, 0, 112, 12, fill=True, color=(0, 0, 0))
    crop.draw_string(2, 1, 'M%d %s' % (mode + 1, MODE_NAMES[mode]),
                     color=(255, 255, 255))
    tft.image(0, 0, 159, 79, crop)

    frame += 1
    if DEBUG_OCC and frame % 30 == 0:
        print('l=%d base=%d state=%d covered=%d' %
              (int(l), int(base_l), mode, 1 if covered else 0))
