# WeAct STM32H743 Camera-Occlusion Traffic Light

> **English summary:** Firmware for a WeAct Studio STM32H743 (MiniSTM32H7xx) OpenMV board. Three independent red LEDs and one red series LED string are driven by Timer 2 hardware PWM. Color detection has been removed. The camera only detects whether its lens is covered; each cover/release gesture advances the state RED → YELLOW → GREEN → RED. RED is steady, YELLOW is fast flash, GREEN is slow breathing. The brightness measurement excludes red pixels so the red LEDs do not interfere. The LCD shows the OV7725 preview and current state. GPL-3.0.

这是一个运行在 **WeAct Studio STM32H743 OpenMV 开发板** 上的自动灯饰项目。三颗独立红色 LED 加一条串联红色 LED 灯串，全部是红光；颜色识别已经去掉，只根据摄像头被遮挡的情况切换状态。

## 状态和切换

每完成一次“盖住 → 松开”，状态切换一次：

`RED → YELLOW → GREEN → RED`

| 状态 | 灯效 |
|---|---|
| RED | 四路灯全部常亮 |
| YELLOW | 四路灯全部快闪（亮 200 ms / 灭 200 ms） |
| GREEN | 四路灯全部慢呼吸（2 秒周期） |

- 全自动，K1 不使用
- 屏幕左上角显示当前状态（`M1 RED` / `M2 YELLOW` / `M3 GREEN`）
- 屏幕仍然显示摄像头实时预览
- 拍照保存功能不在当前版本中

## 遮挡判断

- 开机时摄像头必须**不被遮挡**，程序先测出当前场景的基线亮度
- 判断区域：画面中间 160×80
- 只统计非红色像素（LAB `A <= 15`），减少红色 LED 的干扰
- 冻结自动白平衡、自动曝光和自动增益，避免盖住镜头后摄像头自动把画面调亮
- 亮度低于基线约 35% 连续 2 帧 → 认为被遮挡，切换状态
- 亮度高于基线约 65% 连续 2 帧 → 认为已经松开，等待下一次遮挡
- 状态切换在“检测到遮挡”时发生，遮挡期间不会重复切换

实测数据（当前房间/遮挡物）：

- 基线亮度：55
- 盖住镜头：`2~15`
- 松开后：`53~55`
- 状态切换顺序实测为 `RED → YELLOW → GREEN → RED`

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
- 自动白平衡、自动曝光和自动增益在初始化后冻结，用于稳定遮挡判断

更详细说明见 [docs/software.md](docs/software.md)。

## 安装到板子

1. 确认板子运行 WeAct 的 OpenMV 固件（版本见上）。
2. 把 `src/main.py` 和 `src/st7735.py` 复制到开发板 U 盘根目录。
3. 复位或重新上电，**开机时不要挡住摄像头**。
4. 每盖住镜头一次再松开，状态就切到下一档：`RED → YELLOW → GREEN → RED`。

也可以用 OpenMV IDE 打开 `src/main.py` 运行，但屏幕驱动和引脚是按 WeAct 板子的固件环境写的，不是通用 OpenMV 官方库。

## 目录

```text
.
├── src/
│   ├── main.py        # 摄像头遮挡切换 RED / YELLOW / GREEN
│   └── st7735.py      # WeAct/OpenMV ST7735 驱动（GPL-3.0，见 THIRD_PARTY.md）
├── docs/
│   ├── hardware.md    # 板卡信息、引脚、电源
│   ├── software.md    # 固件、屏幕驱动、PWM、遮挡检测实现
│   └── series_led_driver.md  # 串联 LED 的驱动和供电安全说明
├── LICENSE            # GPL-3.0
├── THIRD_PARTY.md     # 第三方代码来源和许可
└── README.md
```

## 已知限制

- 遮挡判断基于“当前场景亮度”和“盖住后亮度”的对比，开机时必须让摄像头看到正常场景；房间亮度变化大时需要重新上电获取新基线。
- 背景如果本身很暗，盖住/松开的亮度差别会变小，可能导致判断不稳定。
- 红色像素被排除，结果主要看非红色区域的亮度。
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
