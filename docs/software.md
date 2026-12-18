# 软件与驱动信息

## 运行环境

- 固件：WeAct Studio OpenMV 固件，`MicroPython v1.12-omv`，构建日期 2020-06-06
- 板卡：WeAct Studio STM32H743（`machine="WeActStudio with STM32H7xx"`）
- 需要板子自带的 `sensor`、`pyb`、`machine`、`image` 等模块
- 依赖文件：`main.py`、`st7735.py`（两者放在 U 盘根目录）

## 屏幕驱动

### 为什么不用固件自带的 lcd 模块

当前固件的 `lcd` 模块是旧版，不能正确初始化 WeAct 的 0.96 寸 80×160 面板：

- `lcd.init(type=2)` 后 `lcd.width()` / `lcd.height()` 返回 `None`
- `lcd.init()` 默认按 128×160 工作，和实际 80×160 不匹配
- 该固件的 `lcd` 模块里也没有 WeAct fork 里的 `LCD_SHIELD_0_96` 等常量

所以项目直接使用 WeAct SDK 里的 `st7735.py`，通过 SPI4 驱动屏幕。

### st7735.py 的初始化

```python
spi = SPI(-1, baudrate=20000000, polarity=0, phase=0,
          sck=Pin('E12'), mosi=Pin('E14'), miso=Pin('A0'))
dc  = Pin('E13', Pin.OUT, Pin.PULL_NONE)
cs  = Pin('E11', Pin.OUT, Pin.PULL_NONE)
rst = Pin('E15', Pin.OUT, Pin.PULL_NONE)

tft = TFT(spi, dc, rst, cs)
tft.init_7735(TFT.GREENTAB80x160)
tft.rotation(3)
```

- 面板：0.96 寸 ST7735，80×160
- 初始化类型：`GREENTAB80x160`
- `rotation(3)` 后为横屏 160×80
- 背光 PE10 为**低电平点亮**（`bl.value(0)`）

## 灯的 PWM

四颗/四路灯全部使用 STM32 的硬件 PWM，并且都在 Timer 2 上：

```python
pwm_timer = pyb.Timer(2, freq=1000)
led1   = pwm_timer.channel(2, pyb.Timer.PWM, pin=Pin('A1'))
led2   = pwm_timer.channel(3, pyb.Timer.PWM, pin=Pin('A2'))
led3   = pwm_timer.channel(4, pyb.Timer.PWM, pin=Pin('A3'))
series = pwm_timer.channel(1, pyb.Timer.PWM, pin=Pin('A5'))
```

- Timer 2 频率 1 kHz
- 三颗独立 LED 分别对应 A1 / A2 / A3
- 串联 LED 灯串控制信号在 A5（PA5，Timer 2 CH1）
- A5 只输出 3.3V PWM 控制信号，必须外接三极管/MOSFET 驱动灯串

## 三种状态的实现

`update_lights(ms, mode)` 根据模式和时间计算四路 PWM 占空比：

| 模式 | 实现 |
|---|---|
| WARNING | 每 200 ms 四路全部亮/灭切换，即快闪 |
| RED | 四路全部设为 100%，常亮 |
| GREEN | 四路用同一个 sin() 做 2 秒周期的慢呼吸 |

切换模式时 `mode_start = pyb.millis()`，让新模式从相位 0 开始。

## 按键

- K1 是 PC13，内部下拉，按下为高电平
- 代码用 30 ms 去抖，检测到按下后切换模式，并等待松开
- 当前版本 K1 只切换 WARNING / RED / GREEN；拍照保存功能已移除

## 摄像头预览

- OV7725 在板上倒装，因此使用：

  ```python
  sensor.set_hmirror(True)
  sensor.set_vflip(True)
  ```

- 预览分辨率：QQVGA 160×120
- 每次取 `img.copy([0, 20, 160, 80])`，显示中间 160×80 到 LCD
- 屏幕左上角叠加当前状态名（`M1 WARNING` / `M2 RED` / `M3 GREEN`）

## 当前版本不包含

- 拍照保存（早期版本实现过 `IMG_xxxx.jpg` 保存，当前 main.py 已移除）
- 风扇控制

## 已知限制

- 灯效更新在摄像头预览主循环里，刷新率受摄像头/TFT 刷新速度影响，呼吸和快闪的时序不是严格的定时器中断更新
- 当前代码使用 `machine.Pin('A1')` 这类实际端口名，依赖板子的 WeAct 固件；换到官方 OpenMV 固件或其他板子时，引脚名、Timer 通道和 `pyb` API 可能需要修改
- 屏幕驱动 `st7735.py` 来自 WeAct，按 GPL-3.0 随项目分发
- 串联 LED 的控制逻辑已实现，但在当前测试中尚未接上负载；需要先接好三极管/MOSFET 驱动并确认灯串额定电压
