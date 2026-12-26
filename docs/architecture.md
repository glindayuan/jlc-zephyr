# `jlc-zephyr` 系统架构与硬件-软件协同流水线

## 1. 端到端工程流水线

```mermaid
flowchart LR
    A["嘉立创EDA专业版 (lceda-pro CLI)<br/>DeskPulse_ESP32S3.eprj3"] --> B["Source API 规范化原理图<br/>55 器件 / 43 网络 / 0 重叠"]
    B --> C["官方 55 条规则网表审查<br/>easyeda-schematic-review (0 P0/P1)"]
    B --> D["60×45mm 双层 PCB 布局布线<br/>双面 45° 倒角铺铜 + 天线净空 (0 DRC / 0 飞线)"]
    D --> E["生产制造文件包<br/>Gerber / BOM / CPL / iBOM / PDF / 3D STEP"]
    E --> F["Gerber 逐层视觉与丝印 QA<br/>gerber_view.py + silk_check.py"]

    B --> G["deskpulse.enet 网表"]
    G --> H["jlc-zephyr audit<br/>ESP32-S3 PSRAM / Strapping / ADC2 规则校验"]
    G --> I["jlc-zephyr generate-board<br/>自动生成 Zephyr HWMv2 .dts / -pinctrl.dtsi"]
    I --> J["jlc-zephyr verify-dts<br/>GitHub Actions 硬件-软件零漂移门禁"]
    G --> K["jlc-zephyr migrate<br/>跨 Wi-Fi MCU 换芯求解 (C6 / RW612 / nRF7002)"]
    I --> L["samples/deskpulse_demo<br/>跨平台零修改 Zephyr 固件"]
```

## 2. 硬件功能分区与热/射频隔离设计（60 × 45 mm 双层板）

| 区域 | 物理坐标区域 | 包含模块 | 关键工程考量 |
| --- | --- | --- | --- |
| **顶部居中** | `x: 17.6–25.9 mm`, 顶边 | `U1` (`ESP32-S3-WROOM-1-N16R8`) + 天线净空区 | PCB 天线齐平顶边，顶/底层铺铜按 45° 倒角完整退让，并叠加 `MULTI` 层 `NO_WIRES/NO_FILLS/NO_POURS` 禁止区 |
| **左上区** | 左上角至左中 | `J4 (I2C)`、`U2 (AMS1117-3.3)`、`C1–C4`、`LED1`、`J1 (Type-C)`、`R1/R2` | USB-C 贴左板边，5.1k CC1/CC2 紧靠引脚；LDO 集中于左上，与右上 `SHT30` 间距 > 37 mm 形成热隔离 |
| **左下区** | 左下边至下左 | `SW2 (RST)`、`SW3 (BOOT)`、`Q2 (AO3401A)`、`U6 (ME6211 1.8V)` | 复位/下载键沿左边方便按压；屏幕 3.3V P-MOS 开关与 1.8V LDO 紧邻 `J2` 电源脚降低压降 |
| **中下区** | `U1` 正下方 | `U3 (W25Q64 8MB)`、`BZ1 (MLT-8530)`、`J2 (2×8P QSPI 屏接口)` | `W25Q64` 紧贴 `U1` 底部 SPI2 引脚；`J2` 位于底部居中，QSPI 6 线直下短距走线 |
| **右侧区** | 右上至右下 | `U4 (SHT30)`、`U5 (ALS-PT19)`、`SW1 (EC11)`、`SW4 (USER)`、`LED2`、`J3 (UART0)` | `U5` 紧靠 `U1` `IO1 (ADC1_CH0)` 缩短模拟路径；`EC11` 居中靠右符合旋钮人机工学，中心槽口叠加禁布区 |

## 3. 为什么选择「原理图网表 → Zephyr DeviceTree」路线？

1. **单一事实来源（Single Source of Truth）**：硬件引脚变更只要重新导出 `.enet`，运行 `jlc-zephyr generate-board` 即可同步刷新 `-pinctrl.dtsi` 与 `.dts`，`verify-dts` 在 CI 中自动阻断“改了原理图忘改代码”的经典翻车。
2. **芯片红线左移（Shift-Left Silicon Rules）**：把 ESP32-S3 Octal PSRAM（`GPIO35/36/37`）、Strapping（`GPIO0/3/45/46`）、Wi-Fi ADC2 冲突、USB-C CC 5.1k 下拉、I2C 上拉与感性续流等资深硬件踩坑经验编码为可复用的确定性规则。
3. **跨 Wi-Fi MCU 换芯量化评估**：自动分析目标芯片（`ESP32-C6` / `NXP RW612` / `Nordic nRF5340+nRF7002`）的 SPI 控制器数、QSPI 支持、PSRAM 容量与 GPIO 缺口，给出可执行的总线合并或 IO 扩展方案，上层 Zephyr 应用代码（`samples/deskpulse_demo/src/main.c`）零行修改。
