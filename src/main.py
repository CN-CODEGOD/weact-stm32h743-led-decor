# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 WeAct LED Decor contributors

# WeAct Studio STM32H743: WARNING / RED / GREEN light set
#
# 3 independent red LEDs + 1 series red LED string (all red).
# The states are distinguished by light patterns:
#   WARNING = all lights fast flash
#   RED     = all lights steady on
#   GREEN   = all lights slow breathing
#
# Outputs (Timer 2 hardware PWM):
#   LED1   = A1 (PA1), Timer 2 CH2
#   LED2   = A2 (PA2), Timer 2 CH3
#   LED3   = A3 (PA3), Timer 2 CH4
#   SERIES = A5 (PA5), Timer 2 CH1
#
# IMPORTANT: A5 is only a 3.3 V control signal for the series LED.
# The series LED must be driven through an NPN transistor / N-MOSFET
# (and its own power supply, with GND common to the board). Never connect
# the series LED string directly to A5 or any GPIO.
#
# K1 (PC13, active high) cycles WARNING -> RED -> GREEN.
# The LCD still shows the camera preview; photo saving is disabled.

import sensor, time, math
from machine import Pin, SPI
from st7735 import TFT
import pyb

MODE_NAMES = ('WARNING', 'RED', 'GREEN')
mode = 0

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

# --- camera preview (photo saving disabled) ---
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)   # 160x120
# OV7725 on this board is mounted upside down
sensor.set_hmirror(True)
sensor.set_vflip(True)
sensor.skip_frames(time=2000)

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

button = Pin('C13', Pin.IN, Pin.PULL_DOWN)  # K1 user key, high when pressed


def set_lights(d1, d2, d3, ds):
    led1.pulse_width_percent(d1)
    led2.pulse_width_percent(d2)
    led3.pulse_width_percent(d3)
    series.pulse_width_percent(ds)


def update_lights(ms, m):
    if m == 0:
        # WARNING: all four fast flash (200 ms on / 200 ms off)
        d = 100 if (ms // 200) % 2 == 0 else 0
        set_lights(d, d, d, d)
    elif m == 1:
        # RED: all four steady on
        set_lights(100, 100, 100, 100)
    else:
        # GREEN: all four slow breathing (2 second period)
        a = ms * 2.0 * math.pi / 2000.0
        d = int(50 + 50 * math.sin(a))
        set_lights(d, d, d, d)


mode_start = pyb.millis()
print('app started: WARNING / RED / GREEN, K1 = next state')

while True:
    update_lights(pyb.millis() - mode_start, mode)

    img = sensor.snapshot()
    # show the middle 160x80 of the QQVGA image
    crop = img.copy([0, 20, 160, 80])
    crop.draw_rectangle(0, 0, 112, 12, fill=True, color=(0, 0, 0))
    crop.draw_string(2, 1, 'M%d %s' % (mode + 1, MODE_NAMES[mode]),
                     color=(255, 255, 255))
    tft.image(0, 0, 159, 79, crop)

    if button.value() == 1:
        time.sleep(30)         # debounce
        if button.value() == 1:
            mode = (mode + 1) % len(MODE_NAMES)
            mode_start = pyb.millis()
            print('mode', mode + 1, MODE_NAMES[mode])
            while button.value() == 1:
                time.sleep(20)
