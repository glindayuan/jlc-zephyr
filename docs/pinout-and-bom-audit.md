# 自动提取引脚表与 BOM 分析（ESP32-S3-WROOM-1-N16R8）

> 数据源：`hardware/deskpulse-esp32s3/exports/deskpulse.enet`（共 `55` 颗器件 / `43` 个有效网络）

## 1. 主控全引脚连接表

| 物理脚号 | 引脚名称 | 原理图网络 | 对端连接器件 |
| --- | --- | --- | --- |
| `1` | `GND` | `GND` | C1.1, C10.1, C11.1, C12.1, C13.1, C14.1, C15.1, C16.1 ... |
| `2` | `3V3` | `3V3` | BZ1.1, C3.2, C4.2, C5.2, C6.2, C8.2, C9.2, D1.1 ... |
| `3` | `EN` | `ESP_EN` | C7.2, R4.1, SW2.1, SW2.2 |
| `4` | `IO4` | `I2C_SDA` | J2.13, J4.3, R10.1, U4.1 |
| `5` | `IO5` | `I2C_SCL` | J2.14, J4.4, R11.1, U4.4 |
| `6` | `IO6` | `BUZZER_PWM` | Q1.1, R16.2 |
| `7` | `IO7` | `ENC_A` | C11.2, R13.1, SW1.A |
| `8` | `IO15` | `LCD_TE_BLK` | J2.12 |
| `9` | `IO16` | `LCD_RST` | J2.11 |
| `10` | `IO17` | `NC` | 未连接 (No-Connect) |
| `11` | `IO18` | `LCD_CS` | J2.5 |
| `12` | `IO8` | `ENC_B` | C12.2, R14.1, SW1.B |
| `13` | `IO19` | `USB_DM` | J1.A7, J1.B7 |
| `14` | `IO20` | `USB_DP` | J1.A6, J1.B6 |
| `15` | `IO3` | `NC` | 未连接 (No-Connect) |
| `16` | `IO46` | `NC` | 未连接 (No-Connect) |
| `17` | `IO9` | `ENC_SW` | R15.1, SW1.D |
| `18` | `IO10` | `FLASH_CS` | R7.1, U3.1 |
| `19` | `IO11` | `FLASH_MOSI` | U3.5 |
| `20` | `IO12` | `FLASH_SCK` | U3.6 |
| `21` | `IO13` | `FLASH_MISO` | U3.2 |
| `22` | `IO14` | `USER_BTN` | R6.1, SW4.1, SW4.2 |
| `23` | `IO21` | `LCD_SCK` | J2.6 |
| `24` | `IO47` | `LCD_D0` | J2.7 |
| `25` | `IO48` | `LCD_D1` | J2.8 |
| `26` | `IO45` | `NC` | 未连接 (No-Connect) |
| `27` | `IO0` | `BOOT_BTN` | R5.1, SW3.1, SW3.2 |
| `28` | `IO35` | `NC` | 未连接 (No-Connect) |
| `29` | `IO36` | `NC` | 未连接 (No-Connect) |
| `30` | `IO37` | `NC` | 未连接 (No-Connect) |
| `31` | `IO38` | `LCD_D2` | J2.9 |
| `32` | `IO39` | `LCD_D3` | J2.10 |
| `33` | `IO40` | `TP_INT` | J2.15 |
| `34` | `IO41` | `TP_RST` | J2.16 |
| `35` | `IO42` | `LCD_PWR_EN` | Q2.1, R17.1 |
| `36` | `RXD0` | `UART0_RX` | J3.4 |
| `37` | `TXD0` | `UART0_TX` | J3.3 |
| `38` | `IO2` | `USER_LED` | R19.2 |
| `39` | `IO1` | `ADC_LIGHT` | C10.2, R12.2, U5.2 |
| `40` | `GND` | `GND` | C1.1, C10.1, C11.1, C12.1, C13.1, C14.1, C15.1, C16.1 ... |
| `41` | `GND` | `GND` | C1.1, C10.1, C11.1, C12.1, C13.1, C14.1, C15.1, C16.1 ... |

## 2. BOM 归类与嘉立创 SMT 基础库覆盖率

- 物料种类：`24` 种，总贴片/插件数：`55` 颗
- 嘉立创基础库覆盖：`43/55` 颗（`78.2%`，显著降低 SMT 换料费）

| LCSC 编号 | 料号 / 描述 | 封装 | 数量 | 库类型 | 位号列表 |
| --- | --- | --- | --- | --- | --- |
| `C25804` | 0603WAF1002T5E | `dd87371398875713` | 13 | `Basic` | R12, R13, R14, R15, R16, R17, R18, R4, R5, R6, R7, R8, R9 |
| `C14663` | CC0603KRX7R9BB104 | `d58d8580467cd816` | 10 | `Basic` | C10, C11, C12, C14, C16, C2, C4, C6, C8, C9 |
| `C19702` | CL10A106KP8NNNC | `d58d8580467cd816` | 4 | `Basic` | C1, C13, C3, C5 |
| `C318884` | TS-1187A-B-A-B | `46ce8c2f7b6547bb` | 3 | `Basic` | SW2, SW3, SW4 |
| `C15849` | CL10A105KB8NNNC | `d58d8580467cd816` | 2 | `Basic` | C15, C7 |
| `C21190` | 0603WAF1001T5E | `dd87371398875713` | 2 | `Basic` | R19, R3 |
| `C23162` | 0603WAF4701T5E | `dd87371398875713` | 2 | `Basic` | R10, R11 |
| `C23186` | 0603WAF5101T5E | `dd87371398875713` | 2 | `Basic` | R1, R2 |
| `C2691448` | PZ254V-11-04P | `491e554e9125c774` | 2 | `Extended` | J3, J4 |
| `C146233` | ALS-PT19-315C/L177/TR8 | `582622ae408d418a` | 1 | `Extended` | U5 |
| `C165948` | TYPE-C-31-M-12 | `29c74d7c96979733` | 1 | `Extended` | J1 |
| `C179171` | W25Q64JVSSIQ | `1847211adafc2d52` | 1 | `Extended` | U3 |
| `C20917` | AO3400A | `4591e3dc684231f9` | 1 | `Basic` | Q1 |
| `C2286` | KT-0603R | `fca3dde6e560e50e` | 1 | `Basic` | LED2 |
| `C2297` | KT-0805G | `68ce95a276b6ff33` | 1 | `Basic` | LED1 |
| `C236671` | ME6211C18M5G-N | `cefc3f6c5c00f2bc` | 1 | `Extended` | U6 |
| `C2687287` | EC11E1534441 | `67e4b561a33919d2` | 1 | `Extended` | SW1 |
| `C2913202` | ESP32-S3-WROOM-1-N16R8 | `7d3a3ca43e6d26f6` | 1 | `Extended` | U1 |
| `C5122001` | AO3401A | `4591e3dc684231f9` | 1 | `Extended` | Q2 |
| `C53200760` | XY-PM254-2-08P-Z-8.5 | `e1837cb204db4446` | 1 | `Extended` | J2 |
| `C6186` | AMS1117-3.3 | `df25897ca9bb343f` | 1 | `Basic` | U2 |
| `C77361` | SHT30-DIS-B2.5KS | `acf09e58e2082e01` | 1 | `Extended` | U4 |
| `C81598` | 1N4148W | `d391d5a3f3412ce3` | 1 | `Basic` | D1 |
| `C9900000449` | MLT-8530 | `7c86c33703c96cf0` | 1 | `Extended` | BZ1 |
