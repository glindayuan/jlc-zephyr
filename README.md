# jlc-zephyr

**嘉立创EDA × Zephyr RTOS：面向跨 Wi-Fi MCU 硬件迁移的圆形 AI 语音旋钮参考板、网表解析审计与设备树自动生成工具链**

> 参赛标签：`#嘉立创EDA` `#AI生态热身赛` `#ZephyrRTOS` `#ESP32S3`

---

## 核心价值与闭环流程

嵌入式产品“换芯”（如 ESP32-S3 → ESP32-C6 / NXP RW612 / Nordic nRF5340+nRF7002）最大的工程痛点不是写业务逻辑，而是 **原理图引脚变更 → 芯片手册红线排查 → Zephyr DeviceTree（`.dts` / `-pinctrl.dtsi`）同步 → 跨芯片总线/GPIO 缺口评估** 之间长期割裂、全靠人工对照。

`jlc-zephyr` 在本仓库完整落地了从 **嘉立创EDA专业版真实工程 → 0 DRC 双层可打板 PCB → 网表规则审计 → Zephyr Out-of-Tree Board 自动生成 → 零漂移 CI 门禁 → 跨 Wi-Fi MCU 换芯求解器** 的全链路工程闭环，并提供 **两代完整实测参考硬件**：

- **旗舰 v2.0 圆形 AI 语音旋钮（`hardware/deskpulse-round-v2/`）**：**Ø 58.0 mm 圆形 2 层双面智能旋钮 PCB**（顶面 46 颗主控/音频/围边按键 + 底面 22 颗 ≤ 2.0 mm 圆屏直插器件，**零 2.54 mm 排针**），集成 **1.00 mm 间距 16P 翻盖 FPC 圆屏直插接口**、**全双工 I2S 数字麦克风 + 2.5 W Class-D 功放**、**4 枚径向侧按围边按键 + EC11 编码器 + RST/BOOT**、**TCA9534 I2C IO 扩展（`0x20`）**、**W25Q64 8 MB Flash**、**SHT30** 与 **ALS 光敏**。
- **基线 v1.0 矩形开发板（`hardware/deskpulse-esp32s3/`）**：`60.0 × 45.0 mm` 单面贴装 2 层参考板（55 器件 / 43 网络 / 0 DRC / 0 飞线），用于双代硬件回归与跨板验证。

---

## 旗舰 v2.0 圆形 AI 语音旋钮视觉预览（Ø 58.0 mm，嘉立创实测导出）

### 1. v2.0 模块化原理图（5 功能区 / 68 器件 / 52 网络 / 0 重叠 / 0 P0-P1）

![DeskPulse Round v2.0 Schematic](hardware/deskpulse-round-v2/exports/deskpulse_v2_sch.png)

### 2. Ø 58.0 mm 圆形双面 PCB 最终成品（0 DRC / 0 飞线 / 32 段圆弧双面铺铜 + 15 颗缝合孔）

![DeskPulse Round v2.0 PCB](hardware/deskpulse-round-v2/exports/pcb_v2_routed_zero_drc.png)

### 3. Gerber 生产层逐层看图质检（Top `GTL` / Bottom `GBL` / Top Silk `GTO` / Bottom Silk `GBO` / Outline `GKO`）

| 顶层铜皮 (`GTL`) | 底层铜皮 (`GBL`) | 圆形板框 (`GKO`, Ø 58.0 mm) |
| :---: | :---: | :---: |
| ![GTL](hardware/deskpulse-round-v2/gerber_qa/GTL.png) | ![GBL](hardware/deskpulse-round-v2/gerber_qa/GBL.png) | ![GKO](hardware/deskpulse-round-v2/gerber_qa/GKO.png) |

| 顶层丝印 (`GTO`) | 底层丝印 (`GBO`, 正确镜像) | 顶层阻焊 (`GTS`) |
| :---: | :---: | :---: |
| ![GTO](hardware/deskpulse-round-v2/gerber_qa/GTO.png) | ![GBO](hardware/deskpulse-round-v2/gerber_qa/GBO.png) | ![GTS](hardware/deskpulse-round-v2/gerber_qa/GTS.png) |

---

## 双代硬件工程质量验收指标（全部实测通过）

| 验收维度 | 旗舰 v2.0（Ø 58.0 mm 圆形语音旋钮） | 基线 v1.0（60×45 mm 矩形板） |
| --- | --- | --- |
| **原理图规模与重叠** | **68 器件 / 52 网络 / 0 重叠 / 0 单端悬空** | 55 器件 / 43 网络 / 0 重叠 / 0 单端悬空 |
| **嘉立创 `.esch2` 格式校验** | **`ok: true`, `error: 0`** | `ok: true`, `error: 0` |
| **官方 55 条规则审图** | **0 P0 / 0 P1 / 0 R001**（[报告](hardware/deskpulse-round-v2/schematic_review_report.html)） | 0 P0 / 0 P1 / 0 R001（[报告](hardware/deskpulse-esp32s3/review/schematic_review_report.html)） |
| **PCB 原生 8 大类 DRC** | **`state: passed`, 全 8 类 `0` 错误** | `state: passed`, 全 8 类 `0` 错误 |
| **PCB 飞线与布线规模** | **`0` 飞线（2143 走线 / 217 过孔 / 15 缝合孔）** | `0` 飞线（1049 走线 / 136 过孔） |
| **板框、外壳与射频净空** | **实测真圆弧 Ø 58.01 mm**，4×M2.5 NPTH，12 点钟天线全净空 | 60.00 × 45.01 mm 圆角矩形，4×M3 NPTH |
| **硬件硅片与音频审计** | **10/10 PASS**（含 I2S 功放 5V/防爆音、MEMS 麦、TCA9534 `0x20`） | 8/8 PASS（故障注入 4/4 拦截） |
| **Zephyr 设备树零漂移** | **0 引脚漂移**（含 17 路 MCU 脚 + 7 路 TCA9534 扩展脚） | 0 引脚漂移 |
| **自动化单测 & 实机 CLI** | **11/11 单元测试 PASS + 实机 `lceda-pro sync` 0 残留会话** | 6/6 项客观评测 `100/100` PASS |

---

## 旗舰 v2.0 圆形 AI 语音旋钮硬件规格（`DeskPulse Round v2.0`）

| 模块 | 器件 / 方案 | LCSC 编号 | 接口 / 关键工程设计 |
| --- | --- | --- | --- |
| **主控 MCU** | `ESP32-S3-WROOM-1-N16R8` | `C2913202` | 16 MB Flash + 8 MB Octal PSRAM，`IO35–37` / `IO3/45/46` 严格 NC；天线完整位于 12 点钟圆弧内且双面全净空 |
| **圆屏直插接口（无排针）** | `FPC-1MM-16P 下接翻盖 ZIF`（`J2`） | `C2911695` | **1.00 mm 大间距手焊友好**，置于底面圆屏侧直插免折弯；支持 **1.85" 360×360 (`ST77916+CST816`)** / 1.5" / 1.43" 466×466 AMOLED |
| **屏幕双轨受控电源** | `AO3401A` P-MOS + `ME6211C18` | `C5122001` / `C236671` | 由 `TCA9534 P0` 控制，支持 3.3 V + 1.8 V AMOLED `IOVCC` 上电时序 |
| **全双工 I2S 麦克风** | `MSM261S4030H0R`（`U7`） | `C2840615` | 1.0 mm 间距数字 MEMS 麦（61 dB SNR，左声道），置于 10:30 安静 `3V3` 区，距喇叭 **> 38 mm 声学隔离** |
| **2.5 W Class-D 功放 + 喇叭座** | `NS4168` ESOP-8（`U8`）+ `GH1.25-2P`（`J5`） | `C910588` / `C9900014668` | 1.27 mm 间距手焊友好，**独立 `VBUS_5V` 供电**；`IO42 AMP_CTRL` 配 10 kΩ 下拉实现上电无爆音静音 |
| **围边按键 + 旋钮（共 6 键）** | 4× 侧按 `C71858` + `EC11` + `RST/BOOT` | `C71858` / `C2687287` / `C318884` | `PTT(IO14)`、`BACK / VOL+ / VOL-(TCA9534 P5–P7)` 4 枚柱头径向朝外适配 Ø 62 mm 圆柱外壳 + `EC11` 带硬件 RC 消抖 |
| **I2C GPIO 扩展** | `TCA9534PWR`（`U9`, `0x20`） | `C783615` | `A0/A1/A2=GND`，开漏 `INT#` 接 `IO17` 并配 10 kΩ 上拉 |
| **本地存储与传感** | `W25Q64JVSSIQ` + `SHT30-DIS` + `ALS-PT19` | `C179171` / `C77361` / `C146233` | 8 MB SPI2 Flash；SHT30(`0x44`) 距 LDO **> 36 mm 热隔离**；光敏走 `GPIO1/ADC1_CH0` 避开 Wi-Fi ADC2 |
| **USB 与卧贴扩展口** | `TYPE-C-31-M-12` + 2× `GH1.25-4P` | `C165948` / `C9900014670` | 6 点钟 USB-C 平齐外缘（双 5.1 kΩ CC 下拉）；`J3` UART0 / `J4` I2C 全卧贴零排针 |

---

## 快速体验 `jlc-zephyr` 工具链（零外部 Python 依赖）

```bash
# 1. 一键运行本地 CI 门禁（11 项单测 + v1.0/v2.0 硬件红线审计 + 双代 Zephyr DTS 零漂移校验）
bash scripts/ci_check.sh

# 2. 对 v2.0 圆形 AI 语音旋钮网表执行 10 项硅片/音频/IO扩展规则审计
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --mcu esp32s3

# 3. 从 v2.0 网表自动生成 Zephyr HWMv2 Board（含 I2S0 + TCA9534@20 + 6 键）并校核 0 引脚漂移
PYTHONPATH=tools python3 -m jlc_zephyr generate-board \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --out boards/jlc_zephyr/deskpulse_round_v2
PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --board-dir boards/jlc_zephyr/deskpulse_round_v2

# 4. 生成 v2.0 跨 Wi-Fi MCU 迁移报告、目标板 Overlay 与离线交互式 HTML 仪表盘
PYTHONPATH=tools python3 -m jlc_zephyr migrate \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --out-md docs/mcu-migration-v2.md \
  --emit-overlays samples/deskpulse_demo/boards_v2
PYTHONPATH=tools python3 -m jlc_zephyr dashboard \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --mcu esp32s3 \
  --out docs/deskpulse-v2-dashboard.html

# 5. 实机联动嘉立创EDA专业版 .eprj3 一键同步（需安装 lceda-pro v4.1.70+）
PYTHONPATH=tools python3 -m jlc_zephyr sync \
  --project hardware/deskpulse-round-v2/project/DeskPulse_Round_v2/DeskPulse_Round_v2.eprj3 \
  --netlist-out hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --board-out boards/jlc_zephyr/deskpulse_round_v2 \
  --mcu esp32s3

# 6. 运行 AI Agent 赛道跨模型客观评测（离线 80 分 / 含 --live-eda 满分 100 分）
python3 benchmarks/grade_benchmark.py --model "your-vendor/model-name" --live-eda
```

---

## 仓库目录结构

```text
jlc-zephyr/
├── scripts/ci_check.sh                      # 本地/CI 一键门禁：11 项单测 + 双代硬件审计 + 双代 DTS 零漂移
├── skills/jlc-zephyr/SKILL.md               # 跨厂商 AI Agent 赛道标准 Skill
├── benchmarks/                              # AI Agent 赛道 6 项跨模型客观评测基准与成绩单
├── hardware/
│   ├── deskpulse-round-v2/                  # ★ 旗舰 v2.0 Ø58.0mm 圆形 AI 语音旋钮全套工程
│   │   ├── project/DeskPulse_Round_v2/      #   嘉立创EDA专业版完整源工程 (.eprj3)
│   │   ├── mfg/                             #   嘉立创一键打板包 (Gerber / BOM / CPL / PDF / 3D STEP.zip)
│   │   ├── gerber_qa/                       #   7 层 Gerber 逐层渲染看图质检 PNG (GTL/GBL/GTO/GBO/GTS/GBS/GKO)
│   │   ├── exports/                         #   .enet 网表、原理图 BOM/SVG/PNG、PCB 成品预览图
│   │   └── schematic_review_report.html     #   官方 55 条规则网表审查 HTML 报告 (0 P0 / 0 P1)
│   └── deskpulse-esp32s3/                   # 基线 v1.0 60×45mm 矩形参考板全套工程与打板包
├── boards/jlc_zephyr/
│   ├── deskpulse_round_v2/                  # ★ v2.0 自动生成的 Zephyr HWMv2 Board (I2S0 + TCA9534 + 6 键)
│   └── deskpulse_esp32s3/                   # v1.0 自动生成的 Zephyr HWMv2 Board + 双屏 Overlay
├── samples/deskpulse_demo/                  # 硬件无关 Zephyr 示例固件 + v1/v2 跨芯片 Overlay
├── docs/
│   ├── hardware-spec-v2-round.md            # ★ v2.0 圆形外壳、1.0mm FPC、全双工音频与引脚规格书
│   ├── deskpulse-v2-dashboard.html          # ★ v2.0 离线零外链交互式硬件-软件协同仪表盘
│   ├── pinout-and-bom-v2.md                 # ★ v2.0 自动提取引脚表与嘉立创基础库 BOM 分析
│   ├── mcu-migration-v2.md                  # ★ v2.0 跨 Wi-Fi MCU 换芯迁移报告
│   └── (v1.0 规格/架构/CLI 指南/报名立项资料/CI 模板)
└── tools/
    ├── jlc_zephyr/                          # 网表解析、11 条硬件审计、DTS 生成、跨 MCU 求解器与实机 EDA 驱动
    └── tests/                               # 11 项端到端自动化单元测试套件
```
