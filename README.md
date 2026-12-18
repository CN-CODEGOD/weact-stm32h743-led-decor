# WeAct STM32H743 Camera-Color Traffic Light (red filtered)

> **English summary:** Firmware for a WeAct Studio STM32H743 (MiniSTM32H7xx) OpenMV board. Three independent red LEDs and one red series LED string are driven by Timer 2 hardware PWM. Because the red LEDs themselves interfere with the camera, red pixels are filtered out. Only yellow / green occluders select YELLOW (fast flash) / GREEN (slow breathing); RED (steady) is the fallback when no yellow/green is detected. No button is used. The LCD shows the OV7725 camera preview and the current state. GPL-3.0.

这是一个运行在 **WeAct Studio STM32H743 OpenMV 开发板** 上的自动灯饰项目。三颗独立红色 LED 加一条串联红色 LED 灯串，全部是红光；摄像头会**过滤红色像素**，只用黄色/绿色遮挡物来判断，红色 LED 自身的红光不会干扰判断。

## 状态

| 判定条件 | 状态 | 灯效 |
|---|---|---|
| 没有有效黄/绿（红色像素被过滤） | RED | 四路灯全部常亮 |
| 黄色遮挡物 | YELLOW | 四路灯全部快闪（亮 200 ms / 灭 200 ms） |
| 绿色遮挡物 | GREEN | 四路灯全部慢呼吸（2 秒周期） |

- 全自动，K1 不使用
- 屏幕左上角显示当前状态（`M1 RED` / `M2 YELLOW` / `M3 GREEN`）
- 屏幕仍然显示摄像头实时预览
- 拍照保存功能不在当前版本中

## 摄像头颜色判断

程序读取画面中间的 160×80 区域：

1. 先用 LAB 阈值 `(0, 100, -128, 15, -128, 127)` 过滤红色像素（`A > 15` 的红色区域不参与统计）
2. 对剩余像素计算 LAB `a/b` 均值，得到色相 `hue` 和色度 `chroma`
3. `chroma > 8` 才算有效颜色
4. 黄色：`hue` 70° ~ 115°
5. 绿色：`hue` 115° ~ 180°
6. 连续 3 帧识别为同一颜色才切换；连续 3 帧没有有效黄/绿时默认 RED
7. 关闭自动白平衡，避免摄像头把颜色自动纠正掉

实测遮挡物数据（过滤红色后）：

- 黄色：`a≈-2~-7, b≈8~20, hue≈90~109`
- 绿色：`a≈-19~-22, b≈13~19, hue≈135~143`
- 红色遮挡物和红色 LED 会被过滤，不作为判断依据

## 硬件

- 开发板：WeAct Studio MiniSTM32H7xx，STM32H743VIT6，480 MHz，2 MB Flash，1 MB RAM
- 存储：8 MB SPI Flash + 8 MB QSPI Flash，microSD 卡槽
- 屏幕：0.96 寸 ST7735 TFT，80×160
- 摄像头：OV7725，8-bit DCMI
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

三颗 LED 的负极可以并在一起，只接一个 GND。小 LED 总电流很小，一个 GND 足够。

如果 LED 没有自带限流电阻，必须每颗串 220Ω~1kΩ。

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

> 灯串单独测试时用了几伏电源，就按那个电压给它供电。A5 只负责控制通断 / PWM，不负责供电。不要把串联灯串直接接到 A5 和 GND。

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
- 摄像头预览：QQVGA 160×120，取中间 160×80 显示到屏幕
- 摄像头自动白平衡在初始化后关闭，以便稳定判断颜色

更详细说明见 [docs/software.md](docs/software.md)。

## 安装到板子

1. 确认板子运行 WeAct 的 OpenMV 固件（版本见上）。
2. 把 `src/main.py` 和 `src/st7735.py` 复制到开发板 U 盘根目录。
3. 复位或重新上电。
4. 用黄色、绿色遮挡物分别盖住摄像头，灯效应在 YELLOW / GREEN 之间切换；移开后默认回到 RED。

也可以用 OpenMV IDE 打开 `src/main.py` 运行，但屏幕驱动和引脚是按 WeAct 板子的固件环境写的，不是通用 OpenMV 官方库。

## 目录

```text
.
├── src/
│   ├── main.py        # 过滤红色，黄/绿判断，默认红灯
│   └── st7735.py      # WeAct/OpenMV ST7735 驱动（GPL-3.0，见 THIRD_PARTY.md）
├── docs/
│   ├── hardware.md    # 板卡信息、引脚、电源
│   ├── software.md    # 固件、屏幕驱动、PWM、颜色判断实现
│   └── series_led_driver.md  # 串联 LED 的驱动和供电安全说明
├── LICENSE            # GPL-3.0
├── THIRD_PARTY.md     # 第三方代码来源和许可
└── README.md
```

## 已知限制

- 颜色判断使用过滤红色后的画面平均值，遮挡物需要尽量盖住镜头并占满画面；颜色太浅或环境光太强时可能判不准。
- 红色遮挡物不会触发任何状态，红灯是“没有黄/绿”时的默认状态。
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
