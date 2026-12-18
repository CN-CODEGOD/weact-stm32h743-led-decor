# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 WeAct LED Decor contributors

# WeAct Studio STM32H743: automatic traffic-light states by camera color
#
# Red pixels are filtered out because the red LEDs themselves interfere with
# the camera colour reading. Only yellow / green occluders are used:
#   RED    -> fallback when no yellow/green is detected (all steady on)
#   YELLOW -> yellow occluder (all fast flash, 200 ms on / 200 ms off)
#   GREEN  -> green occluder (all slow breathing, 2 s period)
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

# For tuning: print colour statistics once every 30 frames.
DEBUG_COLOR = False

# Color classification (LAB a/b of the camera frame)
MIN_CHROMA = 8
YELLOW_HUE_MAX = 115.0
# Include only pixels that are not red: A <= 15 excludes the red LEDs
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
# freeze auto white balance so the colour hue stays stable
sensor.set_auto_whitebal(False)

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


def classify(a, b):
    chroma = math.sqrt(a * a + b * b)
    if chroma < MIN_CHROMA:
        return -1
    hue = math.atan2(b, a) * 180.0 / math.pi
    if 70.0 <= hue < YELLOW_HUE_MAX:
        return 1
    if YELLOW_HUE_MAX <= hue <= 180.0:
        return 2
    return -1


mode_start = pyb.millis()
pending = -1
pending_count = 0
no_color_count = 0
frame = 0
print('app started: automatic camera traffic light')

while True:
    img = sensor.snapshot()
    # centre 160x80 used for both the color decision and the LCD preview
    crop = img.copy([0, 20, 160, 80])
    st = crop.get_statistics(thresholds=[NON_RED_THRESHOLD])
    a = st.a_mean()
    b = st.b_mean()
    chroma = math.sqrt(a * a + b * b)
    hue = math.atan2(b, a) * 180.0 / math.pi if chroma > 0 else 0.0
    detected = classify(a, b)

    if detected < 0:
        pending = -1
        pending_count = 0
        no_color_count += 1
        if no_color_count >= 3 and mode != 0:
            mode = 0
            mode_start = pyb.millis()
            if DEBUG_COLOR:
                print('state 1 RED (no yellow/green)')
    else:
        no_color_count = 0
        if detected == pending:
            pending_count += 1
        else:
            pending = detected
            pending_count = 1
        if pending_count >= 3 and pending != mode:
            mode = pending
            mode_start = pyb.millis()
            if DEBUG_COLOR:
                print('state', mode + 1, MODE_NAMES[mode],
                      'a', int(a), 'b', int(b), 'hue', int(hue))

    update_lights(pyb.millis() - mode_start, mode)

    crop.draw_rectangle(0, 0, 112, 12, fill=True, color=(0, 0, 0))
    crop.draw_string(2, 1, 'M%d %s' % (mode + 1, MODE_NAMES[mode]),
                     color=(255, 255, 255))
    tft.image(0, 0, 159, 79, crop)

    frame += 1
    if DEBUG_COLOR and frame % 30 == 0:
        print('a=%d b=%d hue=%d chroma=%d mode=%d' %
              (int(a), int(b), int(hue), int(chroma), mode))
