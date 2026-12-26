# 跨 Wi-Fi MCU 硬件换芯迁移分析报告（自动生成）

> 本文档由 `jlc-zephyr migrate` 直接解析实测原理图网表 `hardware/deskpulse-esp32s3/exports/deskpulse.enet` 自动生成，评估将 DeskPulse ESP32-S3 迁移至其他 Zephyr 主线 Wi-Fi 平台的引脚映射、总线调整与软件改动。

## 1. 跨平台可行性总览

| 目标平台 | 架构 / 无线规格 | Zephyr 基准板 | 信号覆盖 | 迁移结论 | 核心改动摘要 |
| --- | --- | --- | --- | --- | --- |
| **ESP32-C6-WROOM-1-N8** | RISC-V RV32IMAC 160MHz / Wi-Fi 6 (802.11ax 2.4GHz) | `esp32c6_devkitc` | `26/30` | 🟡 需 1-2 脚裁剪或 I2C 扩展 | 目标芯片 ESP32-C6-WROOM-1-N8 仅提供 1 路通用 SPI：W25Q64 与屏幕需共用 SPI2（共享 SCK/MOSI/MISO + 独立双 CS）。 |
| **NXP RW612 (Tri-Radio Wi-Fi 6)** | Arm Cortex-M33 260MHz + TrustZone / Wi-Fi 6 Dual-Band (2.4/5GHz) | `frdm_rw612` | `30/30` | ✅ 1:1 完整平移 | 无需裁剪外设或合并总线，所有 30 路信号与 QSPI/PSRAM 能力 1:1 平移。 |
| **Nordic nRF5340 + nRF7002 (Wi-Fi 6 Companion)** | Dual Arm Cortex-M33 (128MHz + 64MHz) / Wi-Fi 6 Dual-Band (via nRF7002 QSPI) | `nrf7002dk/nrf5340/cpuapp` | `30/30` | ⚠️ 轻微裁剪/复用可迁移 | 目标芯片无 8MB Octal PSRAM，需依赖片内 512KB SRAM 分块渲染（Double Partial Buffer）。 |

## 2.1 迁移方案：ESP32-S3 → ESP32-C6-WROOM-1-N8

- **目标芯片**：ESP32-C6-WROOM-1-N8（Espressif，RISC-V RV32IMAC 160MHz）
- **无线与存储**：Wi-Fi 6 (802.11ax 2.4GHz) + BLE 5.3 + 802.15.4 (Thread/Zigbee)，Flash 8MB / RAM 512KB / PSRAM 0MB
- **迁移评级**：🟡 需 1-2 脚裁剪或 I2C 扩展（映射 `26/30` 路信号）

### 硬件与原理图改动清单
- 目标芯片 ESP32-C6-WROOM-1-N8 仅提供 1 路通用 SPI：W25Q64 与屏幕需共用 SPI2（共享 SCK/MOSI/MISO + 独立双 CS）。
- 目标芯片不支持硬件 QSPI 屏显：J2 的 LCD_D2 / LCD_D3 悬空，屏幕降级为 4 线 SPI 模式（兼容 ST7789 / ST77916 4-wire SPI）。
- 目标芯片无 8MB Octal PSRAM，需依赖片内 512KB SRAM 分块渲染（Double Partial Buffer）。
- 引脚数量缺口 2 路（需 26 路 GPIO，目标仅 24 路）：方案 A（零增量成本）利用原生 USB-Serial 替代 UART0 排针释放 2 路 GPIO 或将 LCD_PWR_EN 常通释放 1 路；方案 B（全功能保留）在现有 I2C0 总线挂载 1 颗低成本 IO 扩展芯片（如 TCA9534 / XL9555）托管慢速控制脚。

### Zephyr RTOS 软件与设备树改动清单
- 将 &spi3 合并至 &spi2，并在 &spi2 的 cs-gpios 中为 W25Q64 (@0) 与屏幕 (@1) 分配双片选。
- 显示驱动切换为 4-wire MIPI-DBI SPI，刷新帧率较 QSPI 降低约 3-4 倍，建议开启 LVGL 局部刷新。
- Kconfig 中关闭 CONFIG_ESP_SPIRAM，配置 CONFIG_LV_Z_VDB_SIZE=10（约 20-30KB 渲染缓冲）。
- 若选方案 A：关闭 uart0 排针或移除 lcd-power-regulator；若选方案 B：在 &i2c0 下新增 ti,tca9534 节点即可无缝复用原 GPIO 语义。

### 自动求解引脚重映射表

| 原理图网络 | 功能域 | 原 ESP32-S3 引脚 | 目标映射引脚 | 状态 | 说明 |
| --- | --- | --- | --- | --- | --- |
| `BOOT_BTN` | `GPIO` | `GPIO0` | `GPIO7` | `MAPPED` |  |
| `ADC_LIGHT` | `ADC` | `GPIO1` | `GPIO0` | `MAPPED` | Wi-Fi 安全 ADC 通道 |
| `ENC_A` | `QDEC` | `GPIO2` | `GPIO10` | `MAPPED` |  |
| `I2C_SDA` | `I2C` | `GPIO4` | `GPIO11` | `MAPPED` |  |
| `I2C_SCL` | `I2C` | `GPIO5` | `GPIO14` | `MAPPED` |  |
| `I2S_BCLK` | `I2S_AUDIO` | `GPIO6` | `GPIO18` | `MAPPED` |  |
| `I2S_WS` | `I2S_AUDIO` | `GPIO7` | `GPIO19` | `MAPPED` |  |
| `I2S_MIC_SD` | `I2S_AUDIO` | `GPIO8` | `GPIO20` | `MAPPED` |  |
| `I2S_SPK_SD` | `I2S_AUDIO` | `GPIO9` | `GPIO21` | `MAPPED` |  |
| `FLASH_CS` | `FLASH_SPI` | `GPIO10` | `GPIO22` | `MAPPED` |  |
| `FLASH_MOSI` | `FLASH_SPI` | `GPIO11` | `GPIO23` | `MAPPED` | 复用 SPI2 时钟/数据 |
| `FLASH_SCK` | `FLASH_SPI` | `GPIO12` | `GPIO8` | `MAPPED` | 复用 SPI2 时钟/数据; 位于目标芯片 Strapping 脚（需核验上下拉） |
| `FLASH_MISO` | `FLASH_SPI` | `GPIO13` | `GPIO9` | `MAPPED` | 位于目标芯片 Strapping 脚（需核验上下拉） |
| `BTN_PTT` | `GPIO` | `GPIO14` | `GPIO15` | `MAPPED` | 位于目标芯片 Strapping 脚（需核验上下拉） |
| `LCD_TE_BLK` | `DISPLAY_QSPI` | `GPIO15` | `GPIO1` | `MAPPED` |  |
| `ENC_B` | `QDEC` | `GPIO16` | `GPIO2` | `MAPPED` |  |
| `IOEXP_INT` | `IOEXP` | `GPIO17` | `GPIO3` | `MAPPED` |  |
| `LCD_CS` | `DISPLAY_QSPI` | `GPIO18` | `GPIO6` | `MAPPED` |  |
| `USB_DM` | `USB` | `GPIO19` | `GPIO12` | `MAPPED` | Native USB D- |
| `USB_DP` | `USB` | `GPIO20` | `GPIO13` | `MAPPED` | Native USB D+ |
| `LCD_SCK` | `DISPLAY_QSPI` | `GPIO21` | `复用 FLASH_SCK (GPIO8)` | `SHARED_BUS` | 单 SPI 控制器共用 SCK/MOSI |
| `LCD_D2` | `DISPLAY_QSPI` | `GPIO38` | `NC (4-wire SPI 模式省略)` | `DROPPED` | 降级 4 线 SPI，释放引脚 |
| `LCD_D3` | `DISPLAY_QSPI` | `GPIO39` | `NC (4-wire SPI 模式省略)` | `DROPPED` | 降级 4 线 SPI，释放引脚 |
| `TP_INT` | `TOUCH` | `GPIO40` | `GPIO4` | `MAPPED` | 位于目标芯片 Strapping 脚（需核验上下拉） |
| `ENC_SW` | `QDEC` | `GPIO41` | `GPIO5` | `MAPPED` | 位于目标芯片 Strapping 脚（需核验上下拉） |
| `AMP_CTRL` | `I2S_AUDIO` | `GPIO42` | `UNMAPPED` | `DROPPED` | 目标芯片 GPIO 总数不足 |
| `UART0_TX` | `UART` | `GPIO43` | `GPIO16` | `MAPPED` | UART0 TX |
| `UART0_RX` | `UART` | `GPIO44` | `GPIO17` | `MAPPED` | UART0 RX |
| `LCD_D0` | `DISPLAY_QSPI` | `GPIO47` | `复用 FLASH_MOSI (GPIO23)` | `SHARED_BUS` | 单 SPI 控制器共用 SCK/MOSI |
| `LCD_D1` | `DISPLAY_QSPI` | `GPIO48` | `UNMAPPED` | `DROPPED` | 目标芯片 GPIO 总数不足 |

## 2.2 迁移方案：ESP32-S3 → NXP RW612 (Tri-Radio Wi-Fi 6)

- **目标芯片**：NXP RW612 (Tri-Radio Wi-Fi 6)（NXP，Arm Cortex-M33 260MHz + TrustZone）
- **无线与存储**：Wi-Fi 6 Dual-Band (2.4/5GHz) + BLE 5.4 + 802.15.4，Flash 64MB / RAM 1280KB / PSRAM 8MB
- **迁移评级**：✅ 1:1 完整平移（映射 `30/30` 路信号）

### 硬件与原理图改动清单
- 无需裁剪外设或合并总线，所有 30 路信号与 QSPI/PSRAM 能力 1:1 平移。

### Zephyr RTOS 软件与设备树改动清单
- 得益于 Zephyr 统一设备模型，上层应用代码（SHT30/SPI-NOR/EC11/LVGL/Wi-Fi Socket）零修改，仅切换 board=frdm_rw612 与对应 pinctrl/overlay。

### 自动求解引脚重映射表

| 原理图网络 | 功能域 | 原 ESP32-S3 引脚 | 目标映射引脚 | 状态 | 说明 |
| --- | --- | --- | --- | --- | --- |
| `BOOT_BTN` | `GPIO` | `GPIO0` | `GPIO4` | `MAPPED` |  |
| `ADC_LIGHT` | `ADC` | `GPIO1` | `GPIO42` | `MAPPED` | Wi-Fi 安全 ADC 通道 |
| `ENC_A` | `QDEC` | `GPIO2` | `GPIO5` | `MAPPED` |  |
| `I2C_SDA` | `I2C` | `GPIO4` | `GPIO6` | `MAPPED` |  |
| `I2C_SCL` | `I2C` | `GPIO5` | `GPIO7` | `MAPPED` |  |
| `I2S_BCLK` | `I2S_AUDIO` | `GPIO6` | `GPIO8` | `MAPPED` |  |
| `I2S_WS` | `I2S_AUDIO` | `GPIO7` | `GPIO9` | `MAPPED` |  |
| `I2S_MIC_SD` | `I2S_AUDIO` | `GPIO8` | `GPIO10` | `MAPPED` |  |
| `I2S_SPK_SD` | `I2S_AUDIO` | `GPIO9` | `GPIO11` | `MAPPED` |  |
| `FLASH_CS` | `FLASH_SPI` | `GPIO10` | `GPIO12` | `MAPPED` |  |
| `FLASH_MOSI` | `FLASH_SPI` | `GPIO11` | `GPIO13` | `MAPPED` |  |
| `FLASH_SCK` | `FLASH_SPI` | `GPIO12` | `GPIO14` | `MAPPED` |  |
| `FLASH_MISO` | `FLASH_SPI` | `GPIO13` | `GPIO15` | `MAPPED` |  |
| `BTN_PTT` | `GPIO` | `GPIO14` | `GPIO16` | `MAPPED` |  |
| `LCD_TE_BLK` | `DISPLAY_QSPI` | `GPIO15` | `GPIO17` | `MAPPED` |  |
| `ENC_B` | `QDEC` | `GPIO16` | `GPIO18` | `MAPPED` |  |
| `IOEXP_INT` | `IOEXP` | `GPIO17` | `GPIO19` | `MAPPED` |  |
| `LCD_CS` | `DISPLAY_QSPI` | `GPIO18` | `GPIO20` | `MAPPED` |  |
| `USB_DM` | `USB` | `GPIO19` | `USB_DM (专用脚)` | `DEDICATED` | 独立原生 USB 物理引脚，节省 GPIO |
| `USB_DP` | `USB` | `GPIO20` | `USB_DP (专用脚)` | `DEDICATED` | 独立原生 USB 物理引脚，节省 GPIO |
| `LCD_SCK` | `DISPLAY_QSPI` | `GPIO21` | `GPIO21` | `MAPPED` |  |
| `LCD_D2` | `DISPLAY_QSPI` | `GPIO38` | `GPIO22` | `MAPPED` |  |
| `LCD_D3` | `DISPLAY_QSPI` | `GPIO39` | `GPIO23` | `MAPPED` |  |
| `TP_INT` | `TOUCH` | `GPIO40` | `GPIO24` | `MAPPED` |  |
| `ENC_SW` | `QDEC` | `GPIO41` | `GPIO25` | `MAPPED` |  |
| `AMP_CTRL` | `I2S_AUDIO` | `GPIO42` | `GPIO26` | `MAPPED` |  |
| `UART0_TX` | `UART` | `GPIO43` | `GPIO3` | `MAPPED` | UART0 TX |
| `UART0_RX` | `UART` | `GPIO44` | `GPIO2` | `MAPPED` | UART0 RX |
| `LCD_D0` | `DISPLAY_QSPI` | `GPIO47` | `GPIO27` | `MAPPED` |  |
| `LCD_D1` | `DISPLAY_QSPI` | `GPIO48` | `GPIO28` | `MAPPED` |  |

## 2.3 迁移方案：ESP32-S3 → Nordic nRF5340 + nRF7002 (Wi-Fi 6 Companion)

- **目标芯片**：Nordic nRF5340 + nRF7002 (Wi-Fi 6 Companion)（Nordic Semiconductor，Dual Arm Cortex-M33 (128MHz + 64MHz)）
- **无线与存储**：Wi-Fi 6 Dual-Band (via nRF7002 QSPI) + BLE 5.3 + LE Audio，Flash 1MB / RAM 512KB / PSRAM 0MB
- **迁移评级**：⚠️ 轻微裁剪/复用可迁移（映射 `30/30` 路信号）

### 硬件与原理图改动清单
- 目标芯片无 8MB Octal PSRAM，需依赖片内 512KB SRAM 分块渲染（Double Partial Buffer）。

### Zephyr RTOS 软件与设备树改动清单
- Kconfig 中关闭 CONFIG_ESP_SPIRAM，配置 CONFIG_LV_Z_VDB_SIZE=10（约 20-30KB 渲染缓冲）。
- 得益于 Zephyr 统一设备模型，上层应用代码（SHT30/SPI-NOR/EC11/LVGL/Wi-Fi Socket）零修改，仅切换 board=nrf7002dk/nrf5340/cpuapp 与对应 pinctrl/overlay。

### 自动求解引脚重映射表

| 原理图网络 | 功能域 | 原 ESP32-S3 引脚 | 目标映射引脚 | 状态 | 说明 |
| --- | --- | --- | --- | --- | --- |
| `BOOT_BTN` | `GPIO` | `GPIO0` | `GPIO0` | `MAPPED` |  |
| `ADC_LIGHT` | `ADC` | `GPIO1` | `GPIO4` | `MAPPED` | Wi-Fi 安全 ADC 通道 |
| `ENC_A` | `QDEC` | `GPIO2` | `GPIO1` | `MAPPED` |  |
| `I2C_SDA` | `I2C` | `GPIO4` | `GPIO2` | `MAPPED` |  |
| `I2C_SCL` | `I2C` | `GPIO5` | `GPIO3` | `MAPPED` |  |
| `I2S_BCLK` | `I2S_AUDIO` | `GPIO6` | `GPIO8` | `MAPPED` |  |
| `I2S_WS` | `I2S_AUDIO` | `GPIO7` | `GPIO9` | `MAPPED` |  |
| `I2S_MIC_SD` | `I2S_AUDIO` | `GPIO8` | `GPIO10` | `MAPPED` |  |
| `I2S_SPK_SD` | `I2S_AUDIO` | `GPIO9` | `GPIO11` | `MAPPED` |  |
| `FLASH_CS` | `FLASH_SPI` | `GPIO10` | `GPIO12` | `MAPPED` |  |
| `FLASH_MOSI` | `FLASH_SPI` | `GPIO11` | `GPIO19` | `MAPPED` |  |
| `FLASH_SCK` | `FLASH_SPI` | `GPIO12` | `GPIO21` | `MAPPED` |  |
| `FLASH_MISO` | `FLASH_SPI` | `GPIO13` | `GPIO23` | `MAPPED` |  |
| `BTN_PTT` | `GPIO` | `GPIO14` | `GPIO24` | `MAPPED` |  |
| `LCD_TE_BLK` | `DISPLAY_QSPI` | `GPIO15` | `GPIO29` | `MAPPED` |  |
| `ENC_B` | `QDEC` | `GPIO16` | `GPIO30` | `MAPPED` |  |
| `IOEXP_INT` | `IOEXP` | `GPIO17` | `GPIO31` | `MAPPED` |  |
| `LCD_CS` | `DISPLAY_QSPI` | `GPIO18` | `GPIO32` | `MAPPED` |  |
| `USB_DM` | `USB` | `GPIO19` | `USB_DM (专用脚)` | `DEDICATED` | 独立原生 USB 物理引脚，节省 GPIO |
| `USB_DP` | `USB` | `GPIO20` | `USB_DP (专用脚)` | `DEDICATED` | 独立原生 USB 物理引脚，节省 GPIO |
| `LCD_SCK` | `DISPLAY_QSPI` | `GPIO21` | `GPIO33` | `MAPPED` |  |
| `LCD_D2` | `DISPLAY_QSPI` | `GPIO38` | `GPIO34` | `MAPPED` |  |
| `LCD_D3` | `DISPLAY_QSPI` | `GPIO39` | `GPIO35` | `MAPPED` |  |
| `TP_INT` | `TOUCH` | `GPIO40` | `GPIO36` | `MAPPED` |  |
| `ENC_SW` | `QDEC` | `GPIO41` | `GPIO37` | `MAPPED` |  |
| `AMP_CTRL` | `I2S_AUDIO` | `GPIO42` | `GPIO38` | `MAPPED` |  |
| `UART0_TX` | `UART` | `GPIO43` | `GPIO20` | `MAPPED` | UART0 TX |
| `UART0_RX` | `UART` | `GPIO44` | `GPIO22` | `MAPPED` | UART0 RX |
| `LCD_D0` | `DISPLAY_QSPI` | `GPIO47` | `GPIO39` | `MAPPED` |  |
| `LCD_D1` | `DISPLAY_QSPI` | `GPIO48` | `GPIO40` | `MAPPED` |  |
