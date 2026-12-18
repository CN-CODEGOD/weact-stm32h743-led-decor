# WeAct STM32H743 Red / Green / Warning Light Set

> **English summary:** Firmware for a WeAct Studio STM32H743 (MiniSTM32H7xx) OpenMV board. Three independent red LEDs and one red series LED string are driven by Timer 2 hardware PWM. All lights are red, so three states are distinguished by patterns: WARNING (fast flash), RED (steady on), GREEN (slow breathing). K1 cycles the states. The LCD shows the OV7725 camera preview and the current state. GPL-3.0.

这是一个运行在 **WeAct Studio STM32H743 OpenMV 开发板** 上的灯饰项目。三颗独立红色 LED 加一条串联红色 LED 灯串，全部是红光，用灯效区分三种状态：

| 模式 | 灯效 |
|---|---|
| 1 WARNING | 四路灯全部快闪（亮 200 ms / 灭 200 ms） |
| 2 RED | 四路灯全部常亮 |
| 3 GREEN | 四路灯全部慢呼吸（2 秒周期） |

按一下板载 **K1（PC13，高电平有效）** 循环切换：`WARNING → RED → GREEN → WARNING ...`。屏幕左上角显示当前模式，屏幕仍然显示摄像头实时预览。

> 当前测试状态：三颗独立 LED 已接在 A1/A2/A3；串联 LED 灯串还没有接到板子，代码已经准备好 **A5** 的 PWM 控制信号。串联灯必须经过三极管/MOSFET 驱动，不能直接接 GPIO。

## 硬件

- 开发板：WeAct Studio MiniSTM32H7xx，STM32H743VIT6，480 MHz，2 MB Flash，1 MB RAM
- 存储：8 MB SPI Flash + 8 MB QSPI Flash，microSD 卡槽
- 屏幕：0.96 寸 ST7735 TFT，80×160
- 摄像头：OV7725，8-bit DCMI
- 按键：K1（PC13，用户键）、NRST、BOOT0
- 固件：MicroPython v1.12-omv / OpenMV 89c4ea8-dirty 2020-06-06（`WeActStudio with STM32H7xx`）

详细板卡信息、排针和引脚占用见 [docs/hardware.md](docs/hardware.md)。

## 输出引脚

| 灯 | 控制脚 | 说明 |
|---|---|---|
| LED1 | A1（PA1） | Timer 2 CH2 PWM |
| LED2 | A2（PA2） | Timer 2 CH3 PWM |
| LED3 | A3（PA3） | Timer 2 CH4 PWM |
| 串联 LED 灯串 | A5（PA5） | Timer 2 CH1 PWM，**仅控制信号** |

## 接线

### 三颗独立 LED（可以直接接）

| LED | 接法 |
|---|---|
| LED1 | A1 → 220Ω~1kΩ → LED 正极；负极 → GND |
| LED2 | A2 → 220Ω~1kΩ → LED 正极；负极 → GND |
| LED3 | A3 → 220Ω~1kΩ → LED 正极；负极 → GND |

三颗 LED 的负极可以并在一起，只接板子上的**一个 GND**。小 LED 总电流很小，一个 GND 足够。

如果 LED 没有自带限流电阻，必须每颗串 220Ω~1kΩ。不要把 LED 直接跨接在 GPIO 和 GND 之间。

### 串联 LED 灯串（A5 控制，需要驱动）

A5 只输出 3.3 V 控制信号，**不能直接接灯串**。推荐用低边开关：

- NPN 三极管（S8050/2N2222）：
  - A5 → 1kΩ → 基极 B
  - 发射极 E → GND
  - 集电极 C → 灯串负极
  - 灯串正极 → 灯串额定电压电源（3V/5V/12V）
- 或 N 沟道 MOSFET（AO3400 等）：
  - A5 → 100Ω~1kΩ → 栅极 G
  - G → 10kΩ → GND
  - 源极 S → GND
  - 漏极 D → 灯串负极
  - 灯串正极 → 灯串额定电压电源
- 灯串电源的地和板子 GND 必须共地。

> 灯串单独测试时用了几伏电源，就按那个电压给它供电。A5 只负责控制通断/ PWM，不负责供电。不要把串联灯串直接接到 A5 和 GND。

详细驱动说明见 [docs/series_led_driver.md](docs/series_led_driver.md)。

## 驱动信息

当前固件自带的 `lcd` 模块不支持 WeAct 的 0.96 寸 80×160 面板：

- `lcd.init(type=2)` 后 `lcd.width()` / `lcd.height()` 是 `None`
- 默认 `lcd.init()` 按 128×160 处理，和实际 80×160 不匹配

因此项目直接使用 WeAct SDK 的 `st7735.py`，通过 SPI4 初始化屏幕（`GREENTAB80x160` + `rotation(3)`，横屏 160×80）。

其他细节：

- 四路灯全部用 `Timer 2` 硬件 PWM：A1 CH2、A2 CH3、A3 CH4、A5 CH1
- 屏幕背光 PE10：**低电平点亮**
- 摄像头 OV7725 在板上倒装，代码使用 `set_hmirror(True)` + `set_vflip(True)` 做 180° 翻转
- K1 PC13：内部下拉，按下为高电平
- 摄像头预览：QQVGA 160×120，取中间 160×80 显示到屏幕
- 拍照保存功能已从当前版本移除

更详细说明见 [docs/software.md](docs/software.md)。

## 安装到板子

1. 确认板子运行 WeAct 的 OpenMV 固件（版本见上）。
2. 把 `src/main.py` 和 `src/st7735.py` 复制到开发板 U 盘根目录。
3. 复位或重新上电。

也可以用 OpenMV IDE 打开 `src/main.py` 运行，但屏幕驱动和引脚是按 WeAct 板子的固件环境写的，不是通用 OpenMV 官方库。

## 目录

```text
.
├── src/
│   ├── main.py        # 警告 / 红灯 / 绿灯 + K1 切换 + 摄像头预览
│   └── st7735.py      # WeAct/OpenMV ST7735 驱动（GPL-3.0，见 THIRD_PARTY.md）
├── docs/
│   ├── hardware.md    # 板卡信息、引脚、电源
│   ├── software.md    # 固件、屏幕驱动、PWM、模式实现
│   └── series_led_driver.md  # 串联 LED 的驱动和供电安全说明
├── LICENSE            # GPL-3.0
├── THIRD_PARTY.md     # 第三方代码来源和许可
└── README.md
```

## 已知限制

- 灯效由摄像头预览主循环更新，刷新率受摄像头/TFT 刷新速度影响；呼吸/快闪的时序不是严格的定时器中断更新。
- 串联 LED 的控制逻辑已经写好，但在当前测试中尚未接到板子；需要先完成三极管/MOSFET 驱动和供电。
- 风扇未包含在当前版本中。
- 当前固件是 2020 年的 WeAct OpenMV 构建；在其他固件版本上，`machine.Pin('A1')` 等接口和 Timer2 PWM 可能不同。

## 许可

本项目以 **GPL-3.0** 开源。主要原因是 `src/st7735.py` 来自 WeAct Studio 的 `MiniSTM32H7xx` 仓库（GPL-3.0），同时保留其原始作者署名。详见 [LICENSE](LICENSE) 和 [THIRD_PARTY.md](THIRD_PARTY.md)。

## 参考与致谢

- WeAct Studio `MiniSTM32H7xx`：<https://github.com/WeActStudio/MiniSTM32H7xx>
- OpenMV：<https://github.com/openmv/openmv>
- `st7735.py` 原始 1.8 寸驱动：Guy Carver；0.96 寸 80×160 适配：WeAct Studio

本项目为个人实验项目，与 WeAct Studio、OpenMV 官方无隶属关系。
