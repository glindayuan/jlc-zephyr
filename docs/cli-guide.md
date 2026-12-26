# `jlc-zephyr` CLI 使用指南

`jlc-zephyr` 是一个零外部 Python 依赖（仅依赖 Python 3.10+ 标准库）的命令行工具，直接读取 **嘉立创EDA专业版** 导出的 `.enet` 网表文件，打通 **硬件规则审计 → Zephyr Out-of-Tree Board 自动生成 → 原理图/设备树零漂移门禁 → 跨 Wi-Fi MCU 换芯迁移评估** 四个环节。

## 1. 硬件电气规则审计（`audit`）

针对目标 MCU 芯片手册红线（如 ESP32-S3 Octal PSRAM 保留脚、Strapping 脚上下拉、Wi-Fi ADC2 冲突、USB-C CC1/CC2 5.1k 下拉、I2C 上拉、蜂鸣器续流二极管、电源轨去耦、单端悬空网）执行确定性检查：

```bash
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3
```

## 2. 从原理图网表自动生成 Zephyr HWMv2 Board（`generate-board`）

无需手抄引脚表，直接生成 100% 引脚对齐的 Zephyr Out-of-Tree Board（包含 `board.yml`、`board.cmake`、`Kconfig.*`、`*_defconfig`、`-pinctrl.dtsi` 与 `.dts`）：

```bash
PYTHONPATH=tools python3 -m jlc_zephyr generate-board \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --out boards/jlc_zephyr/deskpulse_esp32s3
```

## 3. 硬件-软件引脚一致性门禁（`verify-dts`）

可集成至 GitHub Actions CI（已配置 `.github/workflows/ci.yml`）：只要改过原理图引脚但忘了同步更新 Zephyr `.dts` / `-pinctrl.dtsi`，立即报错阻断合并：

```bash
PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-dir boards/jlc_zephyr/deskpulse_esp32s3
```

## 4. 跨 Wi-Fi MCU 换芯迁移分析（`migrate`）

解析当前参考板的全部外设信号需求（29 路信号），自动求解映射到其他 Zephyr 主线 Wi-Fi 平台的引脚表，并给出总线共享、GPIO 缺口与 BOM 调整建议：

```bash
PYTHONPATH=tools python3 -m jlc_zephyr migrate \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --targets esp32c6 rw612 nrf5340_nrf7002 \
  --out-md docs/mcu-migration-report.md
```

## 5. 运行自动化单元测试

```bash
python3 -m unittest discover -s tools/tests -v
```
