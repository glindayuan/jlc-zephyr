# jlc-zephyr

**嘉立创EDA × Zephyr RTOS：面向跨 Wi-Fi MCU 硬件迁移的参考板、网表解析与设备树自动生成工具链**

> 标签：`#嘉立创EDA` `#AI生态热身赛` `#ZephyrRTOS` `#ESP32S3`

## 项目定位

在嵌入式产品开发中，更换主控 MCU（如跨厂或同厂换型）往往伴随着引脚重映射、Strapping/PSRAM/ADC 冲突排查、以及 Zephyr DeviceTree（`.dts` / `-pinctrl.dtsi`）与外设配置的大量重复人工修改。

`jlc-zephyr` 以一块基于 **ESP32-S3-WROOM-1-N16R8** 的标准双层功能验证板（**DeskPulse ESP32-S3 v1.0**）作为工程基准，打通 **嘉立创EDA专业版（CLI / `.eprj3` / `.enet` 网表） → 硬件电气规则自动审计 → Zephyr Out-of-Tree Board 设备树自动生成 → 跨 Wi-Fi MCU 换芯迁移分析** 的闭环工作流。

## 参考硬件规格（DeskPulse ESP32-S3 v1.0）

| 模块 | 器件 / 方案 | LCSC 编号 | 接口 / 关键特性 |
| --- | --- | --- | --- |
| 主控 MCU | `ESP32-S3-WROOM-1-N16R8` | `C2913202` | 双核 240MHz Wi-Fi/BLE，16MB Flash + 8MB Octal PSRAM，板载 PCB 天线 |
| USB 与供电 | `TYPE-C-31-M-12` + `AMS1117-3.3` | `C165948` / `C6186` | 原生 USB D+/D-（GPIO19/20），5.1k CC1/CC2 下拉，1A 3.3V LDO |
| 屏幕与触摸接口 | 2×8P 2.54mm 排母（`J2`） | `C53200760` | 统一兼容 **1.78" QSPI AMOLED (`CO5300`)** 及 **1.43"/1.5"/1.85" 圆形 QSPI 屏 (`CO5300`/`ST77916` + `CST816`/`CST820`)** |
| 屏幕双轨电源 | `AO3401A` P-MOS + `ME6211C18M5G-N` | `C5122001` / `C236671` | `IO42` 低有效可控 `LCD_3V3` + 1.8V AMOLED `IOVCC` |
| 外部存储 | `W25Q64JVSSIQ`（8MB SPI Flash） | `C179171` | 独立 SPI2 总线（`IO10–13`），支持字库/LVGL 资源存储 |
| 人机交互 | `EC11E1534441` 旋钮 + 3×微动按键 + 2×LED | `C2687287` / `C318884` | 正交编码器带硬件 RC 消抖与下压按键；独立 `RST` / `BOOT` / `USER` 按键 |
| 环境感知 | `SHT30-DIS` 温湿度 + `ALS-PT19` 光敏 | `C77361` / `C146233` | SHT30（I2C `0x44`，热隔离布局）+ ALS-PT19（`GPIO1 / ADC1_CH0`，不与 Wi-Fi 冲突） |
| 音频提示 | `MLT-8530` 无源蜂鸣器 + `AO3400A` + `1N4148W` | `C9900000449` / `C20917` | `IO6` PWM 驱动，带续流二极管与栅极下拉 |
| 调试与扩展 | `UART0` 4P（`J3`）+ `I2C` 4P（`J4`） | `C2691448` | 标准 2.54mm 排针，支持串口日志与外部 I2C 模块扩展 |
| 板卡结构 | `60 × 45 mm` 双层板 | — | 4× M3（Ø3.2mm）角部安装孔，顶部 ESP32 天线完整净空区 |

## 仓库目录规划

```text
jlc-zephyr/
├── docs/                           # 竞赛立项文档、硬件设计规格、选屏调研与评审报告
├── hardware/
│   └── deskpulse-esp32s3/          # 嘉立创EDA专业版工程 (.eprj3)、生产资料 (Gerber/BOM/CPL) 与预览图
├── boards/
│   └── jlc_zephyr/
│       └── deskpulse_esp32s3/      # Zephyr Out-of-Tree Board (.dts / -pinctrl.dtsi / Kconfig / board.yml)
└── tools/
    └── jlc_zephyr/                 # 嘉立创 .enet 网表解析、ESP32 规则审计、Zephyr DTS 生成与跨 MCU 换芯评估 CLI
```

## 当前进展

- [x] 初始化仓库结构与竞赛立项方案
- [x] 完成规范化原理图设计、官方 55 条规则网表审查与导出（55 颗器件 / 43 个网络 / 0 重叠 / 0 P0 / 0 P1 / 0 单端悬空网）
- [ ] 完成 `60 × 45 mm` 双层 PCB 布局、布线、双面铺铜与 0 DRC / 0 飞线验收
- [ ] 导出全套嘉立创生产制造文件（Gerber / BOM / CPL / PDF）
- [ ] 落地 `jlc-zephyr` 自动化引擎与 Zephyr Out-of-Tree Board 支持包
