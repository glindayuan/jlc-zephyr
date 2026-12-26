---
name: jlc-zephyr
description: >-
  嘉立创EDA专业版 × Zephyr RTOS 硬件-软件协同技能：直接读取 .eprj3 工程或 .enet 网表，
  执行 MCU 硅片电气红线审计（ESP32-S3 Octal PSRAM/Strapping/Wi-Fi ADC2/USB-C CC/I2C 上拉/续流保护）、
  自动生成 100% 引脚一致的 Zephyr HWMv2 Out-of-Tree Board（.dts / -pinctrl.dtsi / Kconfig）、
  校核原理图与设备树零漂移、求解跨 Wi-Fi MCU（ESP32-C6 / NXP RW612 / Nordic nRF5340+nRF7002）换芯引脚重映射与 Overlay，
  并输出交互式离线 HTML 协同仪表盘。适用于嘉立创EDA AI 生态工作流、硬件评审、Zephyr 移植与跨芯片换型。
metadata:
  version: "0.1.0"
  author: "glindayuan"
  repository: "https://github.com/glindayuan/jlc-zephyr"
  competition_tag: "#嘉立创EDA AI生态热身赛"
---

# `jlc-zephyr` — 嘉立创EDA × Zephyr RTOS 跨 MCU 协同技能

本技能面向任意支持 Shell/工具调用的 AI Agent（Gemini / Claude / GPT / DeepSeek / Qwen / GLM 等），通过零外部依赖的确定性 Python CLI 与嘉立创EDA专业版内置 CLI（`lceda-pro` / `easyeda-pro`）完成硬件网表审计、Zephyr 设备树自动生成与跨 Wi-Fi MCU 换芯评估。

## 触发场景

- 用户提供嘉立创EDA专业版 `.eprj3` 工程或 `.enet` 网表，要求审查 MCU 引脚合法性（PSRAM / Strapping / ADC2-WiFi / USB-C / I2C / 续流保护）。
- 用户要求根据原理图自动生成或同步更新 Zephyr RTOS DeviceTree（`.dts` / `-pinctrl.dtsi` / `board.yml`）。
- 用户希望排查“改了原理图却忘了改设备树”的引脚漂移问题（`verify-dts`）。
- 用户需要评估把当前硬件平台更换为另一颗支持 Zephyr 的 Wi-Fi MCU（如 `ESP32-S3` → `ESP32-C6` / `NXP RW612` / `Nordic nRF5340+nRF7002`）的引脚重映射、总线复用与软件改动。

## 核心原则

1. **单一事实来源**：严禁靠记忆手抄 MCU 引脚号，所有 Zephyr 设备树与迁移表必须由 `.enet` 真实网表解析产出。
2. **禁止静默放行**：`audit` 或 `verify-dts` 返回非零退出码（存在 `ERROR` 或引脚漂移）时必须逐条列出证据并阻断交付。
3. **会话安全清理**：通过 `sync` 调用本地 `lceda-pro` 时仅操作自身创建的无头会话，结束后自动 `--destroy`，绝不关闭 `origin:user` 的用户窗口。
4. **跨模型确定性**：所有检查与代码生成由 `python3 -m jlc_zephyr` 确定性执行，确保不同厂商大模型得到可复现、可评分的一致工程结果。

## 标准执行命令

在仓库根目录执行（仅需 Python 3.10+ 标准库，无需 `pip install`）：

### 1. 实机联动嘉立创EDA专业版（`.eprj3` → `.enet` + PCB DRC + 审计 + Zephyr Board）

```bash
PYTHONPATH=tools python3 -m jlc_zephyr sync \
  --project hardware/deskpulse-esp32s3/project/DeskPulse_ESP32S3.eprj3 \
  --netlist-out hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-out boards/jlc_zephyr/deskpulse_esp32s3 \
  --mcu esp32s3
```

### 2. 离线硅片电气红线审计

```bash
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3
```

### 3. 自动生成 Zephyr Board 与零漂移门禁

```bash
PYTHONPATH=tools python3 -m jlc_zephyr generate-board \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --out boards/jlc_zephyr/deskpulse_esp32s3

PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-dir boards/jlc_zephyr/deskpulse_esp32s3
```

### 4. 跨 Wi-Fi MCU 换芯求解与目标板 Overlay 自动合成

```bash
PYTHONPATH=tools python3 -m jlc_zephyr migrate \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --targets esp32c6 rw612 nrf5340_nrf7002 \
  --out-md docs/mcu-migration-report.md \
  --emit-overlays samples/deskpulse_demo/boards
```

### 5. 生成离线交互式 HTML 协同仪表盘与 BOM 分析

```bash
PYTHONPATH=tools python3 -m jlc_zephyr dashboard \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3 \
  --out docs/deskpulse-dashboard.html

PYTHONPATH=tools python3 -m jlc_zephyr pinout \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --out-md docs/pinout-and-bom-audit.md
```

## 验收交付标准

完成任务后向用户汇报：
- 检出器件数、命名网络数、硅片审计通过/失败项（含精确规则 ID 与引脚证据）；
- 原理图重叠数、PCB DRC 错误数与飞线数（若运行了 `sync`）；
- 生成或校核的 Zephyr Board 文件清单与零漂移结论；
- 跨 Wi-Fi MCU 换芯可行性评级与 GPIO/总线改动要点；
- 确认所有临时 EDA CLI 会话已销毁。
