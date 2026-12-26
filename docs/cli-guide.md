# `jlc-zephyr` CLI 使用指南

`jlc-zephyr` 是一个零外部 Python 依赖（仅需 Python 3.10+ 标准库）的命令行工具，直接打通 **嘉立创EDA专业版（CLI / `.eprj3` / `.enet`） → 硬件硅片规则审计 → Zephyr Out-of-Tree Board 自动生成 → 零漂移门禁 → 跨 Wi-Fi MCU 换芯求解与 Overlay 自动合成 → 离线交互式 HTML 仪表盘** 全流程。

## 1. 一键实机联动嘉立创EDA专业版（`sync`）

自动检测本机 `lceda-pro` / `easyeda-pro`，无头打开 `.eprj3` → 校验原理图重叠与 PCB DRC/飞线 → 导出 `.enet` → 执行硅片红线审计 → 生成 Zephyr Board 并校验 0 引脚漂移 → 自动销毁临时会话：

```bash
# 旗舰 v2.0 圆形 AI 语音旋钮（Ø 58.0 mm）
PYTHONPATH=tools python3 -m jlc_zephyr sync \
  --project hardware/deskpulse-round-v2/project/DeskPulse_Round_v2/DeskPulse_Round_v2.eprj3 \
  --netlist-out hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --board-out boards/jlc_zephyr/deskpulse_round_v2 \
  --mcu esp32s3

# 基线 v1.0 矩形开发板（60 × 45 mm）
PYTHONPATH=tools python3 -m jlc_zephyr sync \
  --project hardware/deskpulse-esp32s3/project/DeskPulse_ESP32S3.eprj3 \
  --netlist-out hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-out boards/jlc_zephyr/deskpulse_esp32s3 \
  --mcu esp32s3
```

## 2. 离线硅片、音频与 IO 扩展红线审计（`audit`）

针对目标 MCU 芯片手册红线（ESP32-S3 Octal PSRAM 保留脚、Strapping 脚上下拉、Wi-Fi ADC2 冲突、USB-C CC1/CC2 5.1k 下拉、I2C 上拉、蜂鸣器续流二极管、电源轨去耦、单端悬空网、**NS4168 功放 5V 独立供电与无爆音下拉静音、MSM261S4030H0R I2S 麦声道固定与使能、TCA9534 地址固定与开漏 INT# 上拉**）执行确定性检查：

```bash
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --mcu esp32s3
```

## 3. 自动生成 Zephyr HWMv2 Board 与零漂移门禁（`generate-board` / `verify-dts`）

```bash
PYTHONPATH=tools python3 -m jlc_zephyr generate-board \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --out boards/jlc_zephyr/deskpulse_esp32s3

PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-dir boards/jlc_zephyr/deskpulse_esp32s3
```

## 4. 跨 Wi-Fi MCU 换芯求解与目标板 Overlay 自动合成（`migrate`）

```bash
PYTHONPATH=tools python3 -m jlc_zephyr migrate \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --targets esp32c6 rw612 nrf5340_nrf7002 \
  --out-md docs/mcu-migration-report.md \
  --emit-overlays samples/deskpulse_demo/boards
```

## 5. 离线交互式 HTML 协同仪表盘与 BOM 基础库分析（`dashboard` / `pinout`）

```bash
PYTHONPATH=tools python3 -m jlc_zephyr dashboard \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3 \
  --out docs/deskpulse-dashboard.html

PYTHONPATH=tools python3 -m jlc_zephyr pinout \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --out-md docs/pinout-and-bom-audit.md
```

## 6. 一键本地门禁与跨模型 Benchmark 评分

```bash
# 本地完整门禁（11 项单元测试 + 双代硬件硅片/音频审计 + 双代 DTS 零漂移校验）
bash scripts/ci_check.sh

# AI Agent 赛道跨厂商模型客观评测（加 --live-eda 含实机 lceda-pro CLI 联动测试）
python3 benchmarks/grade_benchmark.py --model "google/gemini-antigravity" --live-eda
```
