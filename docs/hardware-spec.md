# DeskPulse ESP32-S3 v1.0 硬件设计规格书

> 本文档对应嘉立创EDA专业版工程 `DeskPulse_ESP32S3.eprj3`，作为 `jlc-zephyr` 项目的参考硬件基线板。

## 1. 整体架构与设计指标

- **目标定位**：面向 Zephyr RTOS + 跨 Wi-Fi MCU 换芯验证的高密度桌面交互验证板（支持 QSPI AMOLED / 圆形 SPI 屏 + 电容触摸 + 旋钮 + 存储 + 传感 + 音频 + 串口）。
- **板卡规格**：`60.0 × 45.0 mm`，双层 FR-4，1.6 mm 板厚，1 oz 铜厚，四角 2.0 mm 倒角，4× M3（Ø3.2 mm 非金属化/安装孔，距板边 3.5 mm）。
- **核心器件**：`ESP32-S3-WROOM-1-N16R8`（LCSC `C2913202`，16MB Quad Flash + 8MB Octal PSRAM，板载 PCB 天线）。
- **供电架构**：
  - USB Type-C `VBUS_5V`（双 5.1 kΩ CC1/CC2 下拉，符合 USB-C Sink 规范）→ `AMS1117-3.3`（1A SOT-223 LDO）→ 主系统 `3V3`。
  - 屏幕独立双轨电源：`AO3401A` P-MOS 高边开关（`IO42 / LCD_PWR_EN` 低电平导通，10 kΩ 上拉默认关断）输出 `LCD_3V3`，并级联 `ME6211C18M5G-N` 1.8V 300mA LDO 输出 `LCD_1V8`（专为 AMOLED `IOVCC` 供电，支持低功耗休眠彻底断电）。

---

## 2. ESP32-S3-WROOM-1-N16R8 完整引脚分配表

> **硬性电气红线检查**：
> - **Octal PSRAM 保留脚**：`GPIO35 / GPIO36 / GPIO37` 严禁复用，本设计全部显式标记 **NC**。
> - **Strapping 启动配置脚**：`GPIO0`（仅作 `BOOT` 轻触按键，带 10 kΩ 上拉，释放态稳定为高）、`GPIO3` / `GPIO45` / `GPIO46` 全部显式标记 **NC**，杜绝上电模式误触发或内部 VDD_SPI 电压错误。
> - **Wi-Fi 与 ADC 冲突规避**：光敏传感器 `ALS-PT19` 接 **`GPIO1`（`ADC1_CH0`）**，完全避开 Wi-Fi 工作期间不可用的 ADC2 通道。

| 模组引脚 | GPIO / 名称 | 原理图网络 | 所属子系统 | 说明 / 电气约束 |
| --- | --- | --- | --- | --- |
| 1, 40, 41 | `GND` / `EPAD` | `GND` | 电源地 | 底部大焊盘多过孔阵列散热与回流 |
| 2 | `3V3` | `3V3` | 主供电 | 就近布置 `C5 (10uF)` + `C6 (100nF)` |
| 3 | `EN` | `ESP_EN` | 复位 | `R4 (10k)` 上拉 + `C7 (1uF)` RC 延时 + `SW2` 复位键 |
| 4 | `GPIO4` | `I2C_SDA` | I2C0 总线 | `R10 (4.7k)` 上拉，连接 SHT30、触摸 IC 与 `J4` |
| 5 | `GPIO5` | `I2C_SCL` | I2C0 总线 | `R11 (4.7k)` 上拉，连接 SHT30、触摸 IC 与 `J4` |
| 6 | `GPIO6` | `BUZZER_PWM` | 音频 | 驱动 `Q1 (AO3400A)` NMOS 栅极，`R16 (10k)` 下拉 |
| 7 | `GPIO7` | `ENC_A` | EC11 旋钮 | `R13 (10k)` 上拉 + `C11 (100nF)` 硬件 RC 消抖 |
| 8 | `GPIO15` | `LCD_TE_BLK` | 显示接口 | AMOLED TE 同步信号 / TFT 背光 PWM 复用 |
| 9 | `GPIO16` | `LCD_RST` | 显示接口 | 屏幕复位 |
| 10 | `GPIO17` | `NC` | 预留 | 显式标记 No-Connect |
| 11 | `GPIO18` | `LCD_CS` | 显示接口 | QSPI / SPI 片选 |
| 12 | `GPIO8` | `ENC_B` | EC11 旋钮 | `R14 (10k)` 上拉 + `C12 (100nF)` 硬件 RC 消抖 |
| 13 | `GPIO19` | `USB_DM` | 原生 USB | USB Full-Speed D-，与 D+ 紧耦合走线 |
| 14 | `GPIO20` | `USB_DP` | 原生 USB | USB Full-Speed D+，支持免串口芯片烧录与 CDC/JTAG |
| 15 | `GPIO3` | `NC` | Strapping | JTAG 源选择 Strapping 脚，保留 NC |
| 16 | `GPIO46` | `NC` | Strapping | ROM 日志/启动 Strapping 脚，保留 NC |
| 17 | `GPIO9` | `ENC_SW` | EC11 旋钮 | 旋钮下压按键，`R15 (10k)` 上拉，低有效 |
| 18 | `GPIO10` | `FLASH_CS` | 外置 SPI Flash | SPI2 CS0，`R7 (10k)` 上拉防止总线浮空 |
| 19 | `GPIO11` | `FLASH_MOSI` | 外置 SPI Flash | SPI2 MOSI（连接 W25Q64 `DI`） |
| 20 | `GPIO12` | `FLASH_SCK` | 外置 SPI Flash | SPI2 SCLK |
| 21 | `GPIO13` | `FLASH_MISO` | 外置 SPI Flash | SPI2 MISO（连接 W25Q64 `DO`） |
| 22 | `GPIO14` | `USER_BTN` | 用户按键 | `SW4` 独立功能键，`R6 (10k)` 上拉，低有效 |
| 23 | `GPIO21` | `LCD_SCK` | 显示接口 | QSPI / SPI 时钟（SPI3） |
| 24 | `GPIO47` | `LCD_D0` | 显示接口 | QSPI D0 / 标准 SPI MOSI |
| 25 | `GPIO48` | `LCD_D1` | 显示接口 | QSPI D1 / 标准 SPI DC（数据/命令切换） |
| 26 | `GPIO45` | `NC` | Strapping | VDD_SPI 电压选择 Strapping 脚，保留 NC |
| 27 | `GPIO0` | `BOOT_BTN` | 下载按键 | `SW3` 下载键，`R5 (10k)` 上拉 |
| 28–30 | `GPIO35/36/37` | `NC` | Octal PSRAM | 模组内部 8MB Octal PSRAM 专用脚，严禁外接 |
| 31 | `GPIO38` | `LCD_D2` | 显示接口 | QSPI D2 |
| 32 | `GPIO39` | `LCD_D3` | 显示接口 | QSPI D3 |
| 33 | `GPIO40` | `TP_INT` | 电容触摸 | 触摸中断输入（CST816 / CST820 / FT3168） |
| 34 | `GPIO41` | `TP_RST` | 电容触摸 | 触摸复位输出 |
| 35 | `GPIO42` | `LCD_PWR_EN` | 屏幕供电控制 | 控制 `Q2 (AO3401A)` 栅极，低电平导通，`R17 (10k)` 上拉 |
| 36 | `RXD0 (GPIO44)` | `UART0_RX` | 串口调试 | 连接 `J3` Pin 4 |
| 37 | `TXD0 (GPIO43)` | `UART0_TX` | 串口调试 | 连接 `J3` Pin 3 |
| 38 | `GPIO2` | `USER_LED` | 状态指示 | 经 `R19 (1k)` 驱动 `LED2` 红色状态灯（高有效） |
| 39 | `GPIO1` | `ADC_LIGHT` | 环境光检测 | `ADC1_CH0`，连接 `ALS-PT19` + `R12 (10k)` + `C10 (100nF)` |

---

## 3. 显示与触摸接口（`J2`: 2×8P 2.54mm 排母）定义

`J2` 兼顾 **4 线 QSPI AMOLED**、**4 线 QSPI 圆形 TFT** 以及 **标准 4 线 SPI 屏**，通过一根简单转接板即可无缝适配多款主流高分辨率屏幕：

| 偶数脚 | 网络名 | 功能 | 奇数脚 | 网络名 | 功能 |
| --- | --- | --- | --- | --- | --- |
| Pin 2 | `LCD_3V3` | 受控 3.3V 主供电（VCI / VCC） | Pin 1 | `GND` | 地 |
| Pin 4 | `GND` | 地（与信号紧邻回流） | Pin 3 | `LCD_1V8` | 受控 1.8V 逻辑供电（AMOLED IOVCC） |
| Pin 6 | `LCD_SCK` | QSPI/SPI 时钟（`IO21`） | Pin 5 | `LCD_CS` | 片选（`IO18`） |
| Pin 8 | `LCD_D1` | QSPI D1 / SPI DC（`IO48`） | Pin 7 | `LCD_D0` | QSPI D0 / SPI MOSI（`IO47`） |
| Pin 10 | `LCD_D3` | QSPI D3（`IO39`） | Pin 9 | `LCD_D2` | QSPI D2（`IO38`） |
| Pin 12 | `LCD_TE_BLK` | TE 同步 / 背光 PWM（`IO15`） | Pin 11 | `LCD_RST` | 屏幕复位（`IO16`） |
| Pin 14 | `I2C_SCL` | 触摸 I2C 时钟（`IO5`） | Pin 13 | `I2C_SDA` | 触摸 I2C 数据（`IO4`） |
| Pin 16 | `TP_RST` | 触摸复位（`IO41`） | Pin 15 | `TP_INT` | 触摸中断（`IO40`） |

### 屏幕选型评估摘要

| 候选屏幕 | 分辨率 | 驱动 / 触摸 | 接口 | 预算估算 | 适配结论 |
| --- | --- | --- | --- | --- | --- |
| **1.78" AMOLED**（参考款） | `368 × 448` | `CO5300` + `FT3168`/`CST820` | QSPI + I2C + 1.8V/3.3V | ¥45–65 | **完全兼容**；Zephyr 主线已内置 `display_co5300.c` |
| **1.43" 圆形 AMOLED** | `466 × 466` | `CO5300` + `CST820` | QSPI + I2C + 1.8V/3.3V | ¥32–42 | **强烈推荐**；高性价比视网膜级圆屏，直接插 `J2` |
| **1.5" / 1.85" 圆形 IPS** | `360 × 360` | `ST77916` + `CST816` | QSPI + I2C + 3.3V | ¥22–30 | **性价比首选（≤¥40）**；纯 3.3V，可直接用 `LCD_3V3` 与 `LCD_TE_BLK` 控背光 |
| Samsung `LTE283QV-F01` | `320 × 240` | 裸屏 | 24-bit 并行 RGB（45P 0.3mm 交错 FPC）+ 5 串升压背光 | — | **不推荐**：需 28+ IO 与独立升压 IC，跨 Wi-Fi MCU 几乎无法兼容 |
| `H361VL01` | `480 × 800` | `NT35582` | 18-bit 并行 RGB666（非标模组 FPC） | — | **不推荐**：无公开模块引脚定义且并行 RGB 占用过多引脚 |

---

## 4. 完整 BOM 清单（全部为立创商城在售验证料号，24 种物料 / 55 颗器件）

| 类别 | 位号 | 数量 | 型号 / 参数 | 封装 | 立创编号 (LCSC) |
| --- | --- | --- | --- | --- | --- |
| 主控模组 | `U1` | 1 | `ESP32-S3-WROOM-1-N16R8` | SMD 25.5×18mm | `C2913202` |
| USB-C 接口 | `J1` | 1 | `TYPE-C-31-M-12` (16P) | USB-C SMD | `C165948` |
| 主 LDO | `U2` | 1 | `AMS1117-3.3` (1A) | SOT-223 | `C6186` |
| 1.8V 屏 LDO | `U6` | 1 | `ME6211C18M5G-N` (300mA) | SOT-23-5 | `C236671` |
| 外置 Flash | `U3` | 1 | `W25Q64JVSSIQ` (8MB SPI) | SOIC-8-208mil | `C179171` |
| 温湿度传感 | `U4` | 1 | `SHT30-DIS-B2.5KS` | DFN-8-EP 2.5×2.5 | `C77361` |
| 环境光传感 | `U5` | 1 | `ALS-PT19-315C/L177/TR8` | 0603 | `C146233` |
| 屏幕排母 | `J2` | 1 | `XY-PM254-2-08P-Z-8.5` (2×8P) | 2.54mm 直插 | `C53200760` |
| 调试/扩展排针 | `J3, J4` | 2 | `PZ254V-11-04P` (1×4P) | 2.54mm 直插 | `C2691448` |
| 旋转编码器 | `SW1` | 1 | `EC11E1534441` (带按键) | 插件 EC11 | `C2687287` |
| 轻触按键 | `SW2, SW3, SW4` | 3 | `TS-1187A-B-A-B` | SMD 5.1×5.1mm | `C318884` |
| 无源蜂鸣器 | `BZ1` | 1 | `MLT-8530` | SMD 8.5×8.5mm | `C9900000449` |
| NMOS 驱动 | `Q1` | 1 | `AO3400A` (N-CH 30V 5.7A) | SOT-23 | `C20917` |
| PMOS 开关 | `Q2` | 1 | `AO3401A` (P-CH -30V -4A) | SOT-23 | `C5122001` |
| 续流二极管 | `D1` | 1 | `1N4148W` | SOD-123 | `C81598` |
| 电源灯(绿) | `LED1` | 1 | `KT-0805G` | 0805 | `C2297` |
| 状态灯(红) | `LED2` | 1 | `KT-0603R` | 0603 | `C2286` |
| 电阻 10k | `R4–R9, R12–R18` | 13 | 10 kΩ ±1% 1/10W | 0603 | `C25804` |
| 电阻 4.7k | `R10, R11` | 2 | 4.7 kΩ ±1% 1/10W | 0603 | `C23162` |
| 电阻 5.1k | `R1, R2` | 2 | 5.1 kΩ ±1% 1/10W | 0603 | `C23186` |
| 电阻 1k | `R3, R19` | 2 | 1 kΩ ±1% 1/10W | 0603 | `C21190` |
| 电容 100nF | `C2, C4, C6, C8–C12, C14, C16` | 10 | 100 nF 50V X7R | 0603 | `C14663` |
| 电容 1uF | `C7, C15` | 2 | 1 µF 25V X5R | 0603 | `C15849` |
| 电容 10uF | `C1, C3, C5, C13` | 4 | 10 µF 16V X5R | 0603 | `C19702` |
