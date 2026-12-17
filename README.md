# WeAct STM32H743 LED Decor (OpenMV / MicroPython)

> **English summary:** Firmware for a WeAct Studio STM32H743 (MiniSTM32H7xx) OpenMV board. It drives three independent LEDs with hardware PWM (Timer 2), cycles seven lighting modes with the onboard K1 button, and keeps a live OV7725 camera preview on the onboard 0.96" ST7735 LCD. Tested with the board-specific OpenMV MicroPython firmware. GPL-3.0.

这是一个运行在 **WeAct Studio STM32H743 OpenMV 开发板** 上的三灯灯饰项目：

- 三颗独立 LED 接 A1 / A2 / A3，硬件 PWM 控制亮度
- K1 按键循环切换 7 种灯效，包括“关灯”
- 板载 0.96 寸 ST7735 屏幕显示摄像头实时预览
- 当前版本聚焦三颗 LED；摄像头拍照保存、风扇、串联 LED 灯暂未启用

## 功能

| 模式 | 名称 | 效果 |
|---|---|---|
| 1 | CHASE | 三灯依次亮：LED1 → LED2 → LED3 |
| 2 | BREATHE | 三灯同步呼吸（2 秒周期） |
| 3 | ALT | LED1 + LED3 与 LED2 交替闪 |
| 4 | WAVE | 三灯相位错开的旋转亮度波（1.5 秒周期） |
| 5 | STROBE | 三灯同步爆闪 |
| 6 | BEACON | 三灯慢闪：亮 0.8 秒、灭 0.8 秒 |
| 7 | OFF | 三灯全部关闭 |

按一下板载 **K1（PC13，高电平有效）** 切换到下一个模式。屏幕左上角显示 `M1 CHASE` ~ `M7 OFF`。

## 硬件

测试环境：

- 开发板：WeAct Studio MiniSTM32H7xx，STM32H743VIT6，480 MHz，2 MB Flash，1 MB RAM
- 存储：8 MB SPI Flash + 8 MB QSPI Flash，microSD 卡槽
- 屏幕：0.96 寸 ST7735 TFT，80×160
- 摄像头：OV7725，8-bit DCMI
- 按键：K1（PC13，用户键）、NRST、BOOT0
- USB-C 供电/下载；板载 3V / 5V / GND 排针
- 固件：MicroPython v1.12-omv / OpenMV 89c4ea8-dirty 2020-06-06
  （`machine="WeActStudio with STM32H7xx"`）

详细板卡信息、排针和引脚占用见 [docs/hardware.md](docs/hardware.md)。

## 接线

| LED | 控制脚 | 接法 |
|---|---|---|
| LED1 | A1（PA1） | A1 → 220Ω~1kΩ → LED 正极；LED 负极 → GND |
| LED2 | A2（PA2） | A2 → 220Ω~1kΩ → LED 正极；LED 负极 → GND |
| LED3 | A3（PA3） | A3 → 220Ω~1kΩ → LED 正极；LED 负极 → GND |

三颗 LED 的负极可以全部并在一起，只接板子上的**一个 GND 脚**。三颗小 LED 总电流很小，一个 GND 足够；可以用面包板地线排或把三根负极拧在一起再接一根到 GND。

> 如果 LED 没有自带限流电阻，必须每颗串 220Ω~1kΩ。不要把 LED 直接跨接在 GPIO 和 GND 之间。

## 驱动信息

这块板当前 OpenMV 固件自带的 `lcd` 模块**不支持** WeAct 的 0.96 寸 80×160 面板：

- `lcd.init(type=2)` 后 `lcd.width()` / `lcd.height()` 都是 `None`
- 默认 `lcd.init()` 按 128×160 初始化，和实际 80×160 面板不匹配

因此本项目直接使用 WeAct SDK 里的 `st7735.py` 驱动，通过 SPI4 初始化屏幕（`GREENTAB80x160` + `rotation(3)`，横屏 160×80）。

其他驱动细节：

- LED PWM：`Timer 2` 的 CH2 / CH3 / CH4，对应 PA1 / PA2 / PA3
- 屏幕背光：PE10，**低电平点亮**
- 摄像头：OV7725 在板上倒装，代码中用了 `sensor.set_hmirror(True)` + `sensor.set_vflip(True)` 做 180° 翻转
- K1：PC13 使用内部下拉，按下为高电平
- 摄像头预览：QQVGA（160×120），取中间 160×80 显示到屏幕

更详细的驱动/软件说明见 [docs/software.md](docs/software.md)。

## 安装到板子

1. 确认板子运行的是 WeAct 的 OpenMV 固件（固件版本见上）。
2. 把 `src/main.py` 和 `src/st7735.py` 复制到开发板 U 盘根目录。
3. 复位或重新上电。

也可以用 OpenMV IDE 打开 `src/main.py` 并运行；但本项目的屏幕驱动是按 WeAct 板子的引脚和固件环境写的，不是通用 OpenMV 官方库。

## 目录

```text
.
├── src/
│   ├── main.py        # 三灯灯效 + K1 切换 + 摄像头预览
│   └── st7735.py      # WeAct/OpenMV ST7735 驱动（GPL-3.0，见 THIRD_PARTY.md）
├── docs/
│   ├── hardware.md    # 板卡信息、引脚、电源
│   ├── software.md    # 固件、屏幕驱动、PWM、模式实现
│   └── fan_and_series_led.md  # 以后接风扇/串联灯的安全说明
├── LICENSE            # GPL-3.0
├── THIRD_PARTY.md     # 第三方代码来源和许可
└── README.md
```

## 已知限制

- 摄像头拍照保存功能已从当前版本移除；屏幕仍保留摄像头预览。
- 灯效由主循环更新，摄像头预览会占用一部分 CPU，因此呼吸/波浪等效果的亮度变化不是严格的帧同步 PWM。
- 风扇和串联 LED 灯未接入当前代码。它们不能直接接 GPIO，必须通过三极管/MOSFET/继电器驱动；说明见 [docs/fan_and_series_led.md](docs/fan_and_series_led.md)。
- 当前固件是 2020 年的 WeAct OpenMV 构建；在其他固件版本上，`machine.Pin('A1')` 等接口和 Timer2 PWM 可能不同。

## 许可

本项目以 **GPL-3.0** 开源。主要原因是 `src/st7735.py` 来自 WeAct Studio 的 `MiniSTM32H7xx` 仓库（GPL-3.0），同时保留其原始作者署名。详见 [LICENSE](LICENSE) 和 [THIRD_PARTY.md](THIRD_PARTY.md)。

## 参考与致谢

- WeAct Studio `MiniSTM32H7xx`：<https://github.com/WeActStudio/MiniSTM32H7xx>
- OpenMV：<https://github.com/openmv/openmv>
- `st7735.py` 原始 1.8 寸驱动：Guy Carver；0.96 寸 80×160 适配：WeAct Studio

本项目为个人实验项目，与 WeAct Studio、OpenMV 官方无隶属关系。
