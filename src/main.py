# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 WeAct LED Decor contributors
#
# WeAct Studio STM32H743: LED decoration with K1 mode switch + camera preview
#
# 3 independent LEDs (hardware PWM, Timer 2):
#   LED1 = A1 (PA1) -> 220..1k resistor -> LED+ ; LED- -> GND
#   LED2 = A2 (PA2) -> 220..1k resistor -> LED+ ; LED- -> GND
#   LED3 = A3 (PA3) -> 220..1k resistor -> LED+ ; LED- -> GND
# All three LED negatives can share ONE GND pin.
#
# K1 (PC13, active high) switches the LED show mode.
# The camera photo-save function is disabled; the LCD still shows the
# camera preview (the current mode is shown at the top of the screen).

import sensor, time, math
from machine import Pin, SPI
from st7735 import TFT
import pyb

MODE_NAMES = ('CHASE', 'BREATHE', 'ALT', 'WAVE', 'STROBE', 'BEACON', 'OFF')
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

# --- camera preview (photo saving is disabled) ---
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)   # 160x120
# OV7725 on this board is mounted upside down
sensor.set_hmirror(True)
sensor.set_vflip(True)
sensor.skip_frames(time=2000)

# --- LED decoration outputs (Timer 2 PWM) ---
pwm_timer = pyb.Timer(2, freq=1000)
led1 = pwm_timer.channel(2, pyb.Timer.PWM, pin=Pin('A1'))
led2 = pwm_timer.channel(3, pyb.Timer.PWM, pin=Pin('A2'))
led3 = pwm_timer.channel(4, pyb.Timer.PWM, pin=Pin('A3'))
led1.pulse_width_percent(0)
led2.pulse_width_percent(0)
led3.pulse_width_percent(0)

button = Pin('C13', Pin.IN, Pin.PULL_DOWN)  # K1 user key, high when pressed


def set_leds(d1, d2, d3):
    led1.pulse_width_percent(d1)
    led2.pulse_width_percent(d2)
    led3.pulse_width_percent(d3)


def update_leds(ms, m):
    if m == 0:
        # one LED at a time: LED1 -> LED2 -> LED3
        step = (ms // 200) % 3
        set_leds(100 if step == 0 else 0,
                 100 if step == 1 else 0,
                 100 if step == 2 else 0)
    elif m == 1:
        # all three breathe together, 2 second period
        a = ms * 2.0 * math.pi / 2000.0
        d = int(50 + 50 * math.sin(a))
        set_leds(d, d, d)
    elif m == 2:
        # LED1 + LED3 on, then LED2 on (250 ms steps)
        if (ms // 250) % 2 == 0:
            set_leds(100, 0, 100)
        else:
            set_leds(0, 100, 0)
    elif m == 3:
        # rotating brightness wave (three phases, 1.5 second period)
        a = ms * 2.0 * math.pi / 1500.0
        set_leds(int(50 + 50 * math.sin(a)),
                 int(50 + 50 * math.sin(a + 2.094395)),
                 int(50 + 50 * math.sin(a + 4.188790)))
    elif m == 4:
        # all three strobe together (250 ms steps)
        if (ms // 250) % 2 == 0:
            set_leds(100, 100, 100)
        else:
            set_leds(0, 0, 0)
    elif m == 5:
        # beacon: on 800 ms, off 800 ms
        if (ms // 800) % 2 == 0:
            set_leds(100, 100, 100)
        else:
            set_leds(0, 0, 0)
    else:
        # all off
        set_leds(0, 0, 0)


mode_start = pyb.millis()
print('app started: LED modes, K1 = next mode')

while True:
    update_leds(pyb.millis() - mode_start, mode)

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
