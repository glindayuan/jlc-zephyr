#!/usr/bin/env bash
# Local & CI Hardware-Software Co-Design Gate for jlc-zephyr
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=== [1/3] Running jlc-zephyr unit tests ==="
python3 -m unittest discover -s tools/tests -v

echo "=== [2/3] Auditing JLCEDA Pro netlist against ESP32-S3 silicon rules ==="
PYTHONPATH=tools python3 -m jlc_zephyr audit \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --mcu esp32s3

echo "=== [3/3] Verifying zero pin drift between schematic netlist and Zephyr DTS ==="
PYTHONPATH=tools python3 -m jlc_zephyr verify-dts \
  --netlist hardware/deskpulse-esp32s3/exports/deskpulse.enet \
  --board-dir boards/jlc_zephyr/deskpulse_esp32s3

echo "=== ALL HARDWARE-SOFTWARE CHECKS PASSED ==="
