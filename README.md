# jlc-zephyr

**嘉立创EDA × Zephyr RTOS：面向跨 Wi-Fi MCU 硬件迁移的参考板、网表解析审计与设备树自动生成工具链**

> 参赛标签：`#嘉立创EDA` `#AI生态热身赛` `#ZephyrRTOS` `#ESP32S3`

---

## 核心价值与闭环流程

嵌入式产品“换芯”（如 ESP32-S3 → ESP32-C6 / NXP RW612 / Nordic nRF5340+nRF7002）最大的工程痛点不是写业务逻辑，而是 **原理图引脚变更 → 芯片手册红线排查 → Zephyr DeviceTree（`.dts` / `-pinctrl.dtsi`）同步 → 跨芯片总线/GPIO 缺口评估** 之间长期割裂、全靠人工对照。

`jlc-zephyr` 在本仓库完整落地了从 **嘉立创EDA专业版真实工程 → 0 DRC 双层可打板 PCB → 网表规则审计 → Zephyr Out-of-Tree Board 自动生成 → GitHub Actions 零漂移 CI 门禁 → 跨 Wi-Fi MCU 换芯求解器** 的全链路工程闭环：

1. **参考硬件基线（`hardware/deskpulse-esp32s3/`）**：`60.0 × 45.0 mm` 双层 `ESP32-S3-WROOM-1-N16R8` 验证板（55 颗立创实测料号 / 43 个命名网络 / 4×M3 安装孔 / 45°倒角双面 GND 铺铜 / 完整 PCB 天线净空区）。
2. **确定性硬件规则审计（`jlc-zephyr audit`）**：直接读取嘉立创 `.enet` 网表，自动拦截 Octal PSRAM（`GPIO35/36/37`）冲突、Strapping（`GPIO0/3/45/46`）风险、Wi-Fi ADC2 冲突、USB-C 双 5.1k CC 缺失、I2C 上拉缺失、感性蜂鸣器无续流二极管与单端悬空网。
3. **Zephyr HWMv2 Board 自动生成与 CI 零漂移门禁（`generate-board` / `verify-dts`）**：从 `.enet` 网表零手工抄录生成 `boards/jlc_zephyr/deskpulse_esp32s3/` 全套设备树与引脚复用文件，并在 GitHub Actions 中强制校核硬件与设备树 100% 一致。
4. **跨 Wi-Fi MCU 换芯求解器（`jlc-zephyr migrate`）**：自动求解 `ESP32-S3 → ESP32-C6 / NXP RW612 / Nordic nRF5340+nRF7002` 引脚重映射表，自动发现单 SPI 总线复用、QSPI 降级与 GPIO 缺口并给出可落地方案；上层 Zephyr 固件（`samples/deskpulse_demo/src/main.c`）**零行修改**即可跨芯片切换。

---

## 硬件视觉预览（嘉立创EDA专业版实测导出）

### 1. 规范化模块化原理图（5 功能区 / 55 器件 / 43 网络 / 0 重叠）

![DeskPulse ESP32-S3 Schematic](hardware/deskpulse-esp32s3/previews/deskpulse_schematic.png)

### 2. 60×45mm 双层 PCB 最终成品（0 DRC / 0 飞线 / 45° 倒角双面 GND 铺铜）

![DeskPulse ESP32-S3 PCB](hardware/deskpulse-esp32s3/previews/deskpulse_pcb_routed.png)

### 3. Gerber 生产层逐层渲染验收（Top Copper `GTL` / Bottom Copper `GBL` / Top Silk `GTO`）

| 顶层铜皮 (`GTL`) | 底层铜皮 (`GBL`) | 顶层丝印 (`GTO`) |
| :---: | :---: | :---: |
| ![GTL](hardware/deskpulse-esp32s3/previews/gerber/GTL.png) | ![GBL](hardware/deskpulse-esp32s3/previews/gerber/GBL.png) | ![GTO](hardware/deskpulse-esp32s3/previews/gerber/GTO.png) |

---

## 工程质量验收指标（全部实测通过）

| 验收维度 | 检查工具 / 方式 | 实测结果 | 证据文件 |
| --- | --- | --- | --- |
| 原理图结构与重叠 | `lceda-pro` Source API + `checkComponentOverlaps()` | **55 器件 / 43 网络 / 0 重叠 / 0 单端悬空网** | [deskpulse_schematic.svg](hardware/deskpulse-esp32s3/previews/deskpulse_schematic.svg) |
| 原理图格式校验 | `lceda-pro format validate --file P1.esch2` | **`ok: true`, `error: 0`** | [P1.esch2](hardware/deskpulse-esp32s3/project/sch/Schematic1/P1.esch2) |
| 官方 55 条规则审查 | `easyeda-schematic-review`（v0.0.2） | **0 P0 / 0 P1 / 0 R001** | [schematic_review_report.html](hardware/deskpulse-esp32s3/review/schematic_review_report.html) |
| PCB 原生 DRC | `PCB_Drc.checkDetailed({ includeGroups: true })` | **`state: passed`, 8 大类全 `0` 错误** | [PCB1.epcb2](hardware/deskpulse-esp32s3/project/pcb/PCB1.epcb2) |
| PCB 飞线连通率 | `PCB_Document.getRatlines()` | **`0` 飞线（100% 全通，1049 线 / 136 孔）** | [DeskPulse_ESP32S3_Gerber.zip](hardware/deskpulse-esp32s3/manufacturing/DeskPulse_ESP32S3_Gerber.zip) |
| Gerber 边界与丝印 QA | `gerber_view.py` + `silk_check.py` | **实测 `60.00 × 45.01 mm`，底层丝印 0 撞焊盘，天线区全净空** | [gerber/](hardware/deskpulse-esp32s3/previews/gerber/) |
| 硬件硅片红线审计 | `jlc-zephyr audit --mcu esp32s3` | **8/8 项 `PASS`，故障注入夹具 4/4 精准拦截** | [pinout-and-bom-audit.md](docs/pinout-and-bom-audit.md) |
| 原理图 ↔ DTS 一致性 | `jlc-zephyr verify-dts` + `unittest` | **8/8 单元测试通过，0 引脚漂移** | [ci_check.sh](scripts/ci_check.sh) |
| 实机 CLI 同步 & 多模型基准 | `jlc-zephyr sync` + `grade_benchmark.py --live-eda` | **6/6 项实测 `100/100` PASS，0 残留会话** | [cross-model-eval.md](benchmarks/cross-model-eval.md) |

---

## 参考硬件规格（DeskPulse ESP32-S3 v1.0）

| 模块 | 器件 / 方案 | LCSC 编号 | 接口 / 关键设计 |
| --- | --- | --- | --- |
| 主控 MCU | `ESP32-S3-WROOM-1-N16R8` | `C2913202` | 双核 240MHz Wi-Fi/BLE，16MB Flash + 8MB Octal PSRAM，`GPIO35/36/37` 保留 NC |
| USB 与主供电 | `TYPE-C-31-M-12` + `AMS1117-3.3` | `C165948` / `C6186` | 原生 USB D+/D-（`IO19/20`），双 5.1k CC1/CC2，1A 3.3V LDO（左上热区） |
| 屏幕与触摸接口 | 2×8P 2.54mm 排母（`J2`） | `C53200760` | 兼容 **1.78" QSPI AMOLED (`CO5300`)**、**1.43" 466×466 圆屏**及 **≤¥40 360×360 圆形屏 (`ST77916+CST816`)** |
| 屏幕双轨电源 | `AO3401A` P-MOS + `ME6211C18M5G-N` | `C5122001` / `C236671` | `IO42` 低有效可控 `LCD_3V3` + 1.8V AMOLED `IOVCC` |
| 外部存储 | `W25Q64JVSSIQ`（8MB SPI Flash） | `C179171` | 独立 SPI2 总线（`IO10–13`），支持字库/LVGL 资源存储 |
| 人机交互 | `EC11E1534441` 旋钮 + 3×微动按键 + 2×LED | `C2687287` / `C318884` | 正交编码器带 10k/100nF 硬件 RC 消抖；独立 `RST`/`BOOT`/`USER` 按键 |
| 环境感知 | `SHT30-DIS` 温湿度 + `ALS-PT19` 光敏 | `C77361` / `C146233` | SHT30（I2C `0x44`，距 LDO >37mm 热隔离）+ ALS-PT19（`GPIO1/ADC1_CH0`，避开 Wi-Fi ADC2 冲突） |
| 音频提示 | `MLT-8530` 无源蜂鸣器 + `AO3400A` + `1N4148W` | `C9900000449` / `C20917` | `IO6` PWM 驱动，带续流保护与栅极下拉 |
| 调试与扩展 | `UART0` 4P（`J3`）+ `I2C` 4P（`J4`） | `C2691448` | 2.54mm 排针，背面完整镜像丝印引脚定义 |

---

## 快速体验 `jlc-zephyr` 工具链（零外部 Python 依赖）

```bash
# 1. 运行自动化单元测试（直接基于真实 deskpulse.enet 网表）
python3 -m unittest discover -s tools/tests -v

# 2. 对嘉立创网表执行 ESP32-S3 硅片电气红线审计
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3

# 3. 自动生成 Zephyr HWMv2 Out-of-Tree Board，并校核与原理图 0 引脚漂移
PYTHONPATH=tools python3 -m jlc_zephyr generate-board \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --out boards/jlc_zephyr/deskpulse_esp32s3
PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-dir boards/jlc_zephyr/deskpulse_esp32s3

# 4. 一键生成跨 Wi-Fi MCU 迁移报告、目标板 Overlay 与离线交互式 HTML 仪表盘
PYTHONPATH=tools python3 -m jlc_zephyr migrate \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --out-md docs/mcu-migration-report.md \
  --emit-overlays samples/deskpulse_demo/boards

PYTHONPATH=tools python3 -m jlc_zephyr dashboard \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3 \
  --out docs/deskpulse-dashboard.html

# 5. 实机联动嘉立创EDA专业版 .eprj3 一键同步（需安装 lceda-pro v4.1.70+）
PYTHONPATH=tools python3 -m jlc_zephyr sync \
  --project hardware/deskpulse-esp32s3/project/DeskPulse_ESP32S3.eprj3 \
  --netlist-out hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-out boards/jlc_zephyr/deskpulse_esp32s3 \
  --mcu esp32s3

# 6. 运行 AI Agent 赛道跨模型客观评测（离线 80 分 / 含 --live-eda 满分 100 分）
python3 benchmarks/grade_benchmark.py --model "your-vendor/model-name" --live-eda
```

---

## 仓库目录结构

```text
jlc-zephyr/
├── scripts/ci_check.sh                      # 本地/CI 一键门禁：8 项单元测试 + 硅片红线审计 + DTS 零漂移
├── skills/jlc-zephyr/SKILL.md               # 跨厂商 AI Agent 赛道标准 Skill（适配 Gemini/Claude/GPT/DeepSeek/Qwen 等）
├── benchmarks/
│   ├── cross-model-eval.md                  # AI Agent 赛道 6 项跨模型客观评测规范与成绩表
│   ├── grade_benchmark.py                   # 自动化评测与 JSON 成绩单生成脚本
│   ├── fixtures/fault_injected_esp32s3.enet # 故障注入反例网表（PSRAM/ADC2/CC1/悬空网 4 错注入）
│   └── results/                             # 实机评测成绩单 JSON（已含 Google Gemini 100/100 基线）
├── docs/
│   ├── deskpulse-dashboard.html             # 离线零外链交互式硬件-软件协同仪表盘
│   ├── ci-template.yml                      # GitHub Actions 工作流模板（复制到 .github/workflows/ 即可启用）
│   ├── architecture.md                      # 系统架构、硬件分区与协同流水线
│   ├── cli-guide.md                         # jlc-zephyr CLI 使用说明
│   ├── hardware-spec.md                     # DeskPulse ESP32-S3 完整硬件设计规格与选屏评估
│   ├── mcu-migration-report.md              # 自动生成的跨 Wi-Fi MCU 换芯迁移与引脚重映射报告
│   ├── pinout-and-bom-audit.md              # 自动提取的全引脚连接表与嘉立创基础库 BOM 分析
│   └── proposal-registration.md             # 嘉立创EDA AI 生态热身赛立项文档
├── hardware/deskpulse-esp32s3/
│   ├── project/                             # 嘉立创EDA专业版完整源工程 (DeskPulse_ESP32S3.eprj3)
│   ├── manufacturing/                       # 嘉立创一键打板包 (Gerber ZIP / BOM / CPL / PDF / 3D STEP)
│   ├── exports/                             # 原理图 .enet 网表与原理图 BOM
│   ├── previews/                            # 高清原理图、PCB 图与 Gerber 逐层渲染验收图
│   └── review/                              # 官方 55 条规则网表审查 HTML 报告
├── boards/jlc_zephyr/deskpulse_esp32s3/     # 自动生成的 Zephyr HWMv2 Board + 双屏 Overlay（CO5300 / 360×360 圆屏）
├── samples/deskpulse_demo/                  # 硬件无关 Zephyr 示例固件 + RW612 / ESP32-C6 跨芯片 Overlay
└── tools/
    ├── jlc_zephyr/                          # 网表解析、规则审计、DTS 生成、跨 MCU 求解器与 BOM 分析 CLI
    └── tests/                               # 端到端自动化单元测试套件
```
