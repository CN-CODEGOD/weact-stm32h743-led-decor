# 硬件信息

## 开发板

- 型号：WeAct Studio MiniSTM32H7xx
- MCU：STM32H743VIT6，ARM Cortex-M7，最高 480 MHz
- 存储：2 MB 内部 Flash，1 MB RAM；板载 8 MB SPI Flash 和 8 MB QSPI Flash；microSD 卡槽
- 显示：0.96 寸 ST7735 TFT，80×160
- 摄像头：OV7725，8-bit DCMI
- USB：USB-C（供电/下载/串口）
- 按键：K1（PC13）、NRST、BOOT0
- 排针：2×22 Pin 2.54 mm，丝印为 A1~A14、B1~B14、D1~D12、E0~E6、GND、3V、5V、V+ 等

板子运行的是 WeAct 提供的 OpenMV 固件：

```text
MicroPython v1.12-omv OpenMV 89c4ea8-dirty 2020-06-06; WeActStudio-STM32H7xx
```

`os.uname()` 结果：

```text
(sysname='pyboard', nodename='pyboard', release='1.12.0',
 version='v1.12-omv on 2020-06-06',
 machine='WeActStudio with STM32H7xx')
```

## WeAct 内部代号与实际引脚

来自 WeAct `MiniSTM32H7xx` 文档的 P0~P16 / LED_BLUE 映射：

| 代号 | 实际引脚 |
|---|---|
| P0 | PB15 |
| P1 | PB14 |
| P2 | PB13 |
| P3 | PB12 |
| P4 | PB10 |
| P5 | PB11 |
| P6 | PA5 |
| P7 | PD12 |
| P8 | PD13 |
| P9 | PD14 |
| P10 | PD15 |
| P11 | PA13 |
| P12 | PA14 |
| P13 | PA0 |
| P14 | PA1 |
| P15 | PA2 |
| P16 | PA3 |
| LED_BLUE | PE3 |

> 本项目按板子排针丝印（A1、A2、A3……）接线，所以外接 LED 直接用 A1 / A2 / A3；程序里使用 `machine.Pin('A1')` 等实际端口名。

## 本项目使用的引脚

| 功能 | 引脚 | 说明 |
|---|---|---|
| LED1 | A1（PA1） | Timer 2 CH2 PWM |
| LED2 | A2（PA2） | Timer 2 CH3 PWM |
| LED3 | A3（PA3） | Timer 2 CH4 PWM |
| 用户按键 K1 | PC13 | 内部下拉，按下为高电平 |
| 屏幕 SCK | PE12 | SPI4 |
| 屏幕 MOSI | PE14 | SPI4 |
| 屏幕 DC | PE13 | 数据/命令 |
| 屏幕 CS | PE11 | 片选 |
| 屏幕 RST | PE15 | 复位 |
| 屏幕背光 | PE10 | **低电平点亮** |
| 摄像头 | DCMI 专用引脚 | OV7725 |

## 摄像头与屏幕

- 屏幕驱动：ST7735，80×160，横屏使用（驱动内部 `rotation(3)` 后为 160×80）
- 屏幕初始化：WeAct 的 `st7735.py` 中 `TFT.GREENTAB80x160`
- 摄像头：OV7725，摄像头模组在板上倒装；代码里通过 `sensor.set_hmirror(True)` 和 `sensor.set_vflip(True)` 做 180° 翻转
- 预览帧：QQVGA 160×120，取中间 160×80 显示
- 当前版本不拍照保存，只显示实时预览

## 电源与 GND

- LED 正极经 220Ω~1kΩ 电阻接到 A1/A2/A3；负极接 GND
- 三颗 LED 的负极可以共用一个 GND：用面包板地线排或把三根负极并在一起，再接一根到板子 GND
- 板子提供 3V、5V、GND 排针；本项目 LED 使用 3.3V GPIO 高电平驱动
- 风扇、串联 LED 灯串等负载不能直接接 GPIO；需要三极管/MOSFET/继电器，详见 [fan_and_series_led.md](fan_and_series_led.md)

## 参考

- WeAct Studio MiniSTM32H7xx：<https://github.com/WeActStudio/MiniSTM32H7xx>
- WeAct OpenMV 移植：<https://github.com/WeActStudio/openmv>
- OpenMV：<https://openmv.io/>
