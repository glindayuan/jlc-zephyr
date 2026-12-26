#!/usr/bin/env bash
# Local & CI Hardware-Software Co-Design Gate for jlc-zephyr
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=== [1/4] Running jlc-zephyr unit tests (v1.0 + v2.0 Round) ==="
python3 -m unittest discover -s tools/tests -v

echo "=== [2/4] Auditing DeskPulse v1.0 (Rectangular) & v2.0 (Ø58mm Round Voice Dial) ==="
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --mcu esp32s3

echo "=== [3/4] Verifying zero pin drift on v1.0 Board (ESP32-S3) ==="
PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-dir boards/jlc_zephyr/deskpulse_esp32s3

echo "=== [4/4] Verifying zero pin drift on v2.0 Round Board (ESP32-S3 + I2S + TCA9534) ==="
PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-round-v2/exports/deskpulse_v2.enet \
  --board-dir boards/jlc_zephyr/deskpulse_round_v2

echo "=== ALL HARDWARE-SOFTWARE CHECKS PASSED ==="
