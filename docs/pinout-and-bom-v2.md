# 自动提取引脚表与 BOM 分析（ESP32-S3-WROOM-1-N16R8）

> 数据源：`hardware/deskpulse-round-v2/exports/deskpulse_v2.enet`（共 `68` 颗器件 / `52` 个有效网络）

## 1. 主控全引脚连接表

| 物理脚号 | 引脚名称 | 原理图网络 | 对端连接器件 |
| --- | --- | --- | --- |
| `1` | `GND` | `GND` | C1.1, C10.1, C11.1, C12.1, C13.1, C14.1, C15.1, C16.1 ... |
| `2` | `3V3` | `3V3` | C19.2, C20.2, C21.2, C3.2, C4.2, C5.2, C6.2, C8.2 ... |
| `3` | `EN` | `ESP_EN` | C7.2, R4.1, SW2.1, SW2.2 |
| `4` | `IO4` | `I2C_SDA` | J2.13, J4.3, R10.1, U4.1, U9.15 |
| `5` | `IO5` | `I2C_SCL` | J2.14, J4.4, R11.1, U4.4, U9.14 |
| `6` | `IO6` | `I2S_BCLK` | U7.6, U8.3 |
| `7` | `IO7` | `I2S_WS` | U7.3, U8.2 |
| `8` | `IO15` | `LCD_TE_BLK` | J2.12 |
| `9` | `IO16` | `ENC_B` | C12.2, R14.1, SW1.B |
| `10` | `IO17` | `IOEXP_INT` | R20.1, U9.13 |
| `11` | `IO18` | `LCD_CS` | J2.5 |
| `12` | `IO8` | `I2S_MIC_SD` | U7.7 |
| `13` | `IO19` | `USB_DM` | J1.A7, J1.B7 |
| `14` | `IO20` | `USB_DP` | J1.A6, J1.B6 |
| `15` | `IO3` | `NC` | 未连接 (No-Connect) |
| `16` | `IO46` | `NC` | 未连接 (No-Connect) |
| `17` | `IO9` | `I2S_SPK_SD` | U8.4 |
| `18` | `IO10` | `FLASH_CS` | R7.1, U3.1 |
| `19` | `IO11` | `FLASH_MOSI` | U3.5 |
| `20` | `IO12` | `FLASH_SCK` | U3.6 |
| `21` | `IO13` | `FLASH_MISO` | U3.2 |
| `22` | `IO14` | `BTN_PTT` | R6.1, SW4.1 |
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
| `34` | `IO41` | `ENC_SW` | R15.1, SW1.D |
| `35` | `IO42` | `AMP_CTRL` | R21.2, U8.1 |
| `36` | `RXD0` | `UART0_RX` | J3.4 |
| `37` | `TXD0` | `UART0_TX` | J3.3 |
| `38` | `IO2` | `ENC_A` | C11.2, R13.1, SW1.A |
| `39` | `IO1` | `ADC_LIGHT` | C10.2, R12.2, U5.2 |
| `40` | `GND` | `GND` | C1.1, C10.1, C11.1, C12.1, C13.1, C14.1, C15.1, C16.1 ... |
| `41` | `GND` | `GND` | C1.1, C10.1, C11.1, C12.1, C13.1, C14.1, C15.1, C16.1 ... |

## 2. BOM 归类与嘉立创 SMT 基础库覆盖率

- 物料种类：`26` 种，总贴片/插件数：`68` 颗
- 嘉立创基础库覆盖：`49/68` 颗（`72.1%`，显著降低 SMT 换料费）

| LCSC 编号 | 料号 / 描述 | 封装 | 数量 | 库类型 | 位号列表 |
| --- | --- | --- | --- | --- | --- |
| `C25804` | 0603WAF1002T5E | `e3f79e48dac19f21` | 17 | `Basic` | R12, R13, R14, R15, R17, R18, R20, R21, R22, R23, R24, R4, R5, R6, R7, R8, R9 |
| `C14663` | CC0603KRX7R9BB104 | `1b9703c4313edf02` | 13 | `Basic` | C10, C11, C12, C14, C16, C18, C19, C2, C21, C4, C6, C8, C9 |
| `C19702` | CL10A106KP8NNNC | `1b9703c4313edf02` | 5 | `Basic` | C1, C13, C17, C3, C5 |
| `C71858` | 轻触开关,2*4塑头,180G,行程0.15mm,贴片侧按 | `7239a24b76f9ae3a` | 4 | `Extended` | SW4, SW5, SW6, SW7 |
| `C15849` | CL10A105KB8NNNC | `1b9703c4313edf02` | 3 | `Basic` | C15, C20, C7 |
| `C21190` | 0603WAF1001T5E | `e3f79e48dac19f21` | 2 | `Basic` | R19, R3 |
| `C23162` | 0603WAF4701T5E | `e3f79e48dac19f21` | 2 | `Basic` | R10, R11 |
| `C23186` | 0603WAF5101T5E | `e3f79e48dac19f21` | 2 | `Basic` | R1, R2 |
| `C318884` | TS-1187A-B-A-B | `ada34cda3806e284` | 2 | `Basic` | SW2, SW3 |
| `C9900014670` | GH1.25-4P卧贴 | `0690e0af7b1f07cd` | 2 | `Extended` | J3, J4 |
| `C146233` | ALS-PT19-315C/L177/TR8 | `b801fb7c9ff2d4c4` | 1 | `Extended` | U5 |
| `C165948` | TYPE-C-31-M-12 | `d3824989ad199a6c` | 1 | `Extended` | J1 |
| `C179171` | W25Q64JVSSIQ | `b2f6d59751753522` | 1 | `Extended` | U3 |
| `C2286` | KT-0603R | `edbb6e338ff0d5ec` | 1 | `Basic` | LED2 |
| `C2297` | KT-0805G | `3c98e5445b17ff7f` | 1 | `Basic` | LED1 |
| `C236671` | ME6211C18M5G-N | `53785df4f452506d` | 1 | `Extended` | U6 |
| `C2687287` | EC11E1534441 | `ab99aa13467491cf` | 1 | `Extended` | SW1 |
| `C2840615` | MSM261S4030H0R | `760200fe2bf7b3d1` | 1 | `Extended` | U7 |
| `C2911695` | FPC-1MM-16P下接翻盖 | `4958a1cb727f4b22` | 1 | `Extended` | J2 |
| `C2913202` | ESP32-S3-WROOM-1-N16R8 | `a4e657165abf0995` | 1 | `Extended` | U1 |
| `C5122001` | AO3401A | `87048511b7a21374` | 1 | `Extended` | Q2 |
| `C6186` | AMS1117-3.3 | `dba17afdf36937c5` | 1 | `Basic` | U2 |
| `C77361` | SHT30-DIS-B2.5KS | `d95b1bb5afa9d1e1` | 1 | `Extended` | U4 |
| `C783615` | TCA9534PWR | `b8e17aeb9ec51bc8` | 1 | `Extended` | U9 |
| `C910588` | NS4168 | `f70524ba6e4ce082` | 1 | `Extended` | U8 |
| `C9900014668` | GH1.25-2P卧贴 | `937a33b73d931d0f` | 1 | `Extended` | J5 |
