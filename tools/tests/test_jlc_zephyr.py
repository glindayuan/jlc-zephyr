"""End-to-end unit tests for jlc-zephyr against the real DeskPulse ESP32-S3 .enet netlist."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from jlc_zephyr.bom_report import group_bom, render_pinout_markdown  # noqa: E402
from jlc_zephyr.dashboard import render_dashboard_html  # noqa: E402
from jlc_zephyr.dts_gen import (  # noqa: E402
    extract_signal_gpios,
    generate_zephyr_board,
    verify_board_against_netlist,
)
from jlc_zephyr.migrate import (  # noqa: E402
    plan_migration,
    render_migration_markdown,
    render_target_overlay,
)
from jlc_zephyr.netlist import parse_enet  # noqa: E402
from jlc_zephyr.rules import audit_netlist  # noqa: E402

ENET_PATH = REPO_ROOT / "hardware" / "deskpulse-esp32s3" / "exports" / "deskpulse.enet"
ENET_V2_PATH = REPO_ROOT / "hardware" / "deskpulse-round-v2" / "exports" / "deskpulse_v2.enet"


class TestJlcZephyrPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert ENET_PATH.exists(), f"Missing real netlist fixture: {ENET_PATH}"
        cls.model = parse_enet(ENET_PATH)

    def test_netlist_counts_and_mcu_detection(self) -> None:
        self.assertEqual(len(self.model.components), 55)
        self.assertEqual(len(self.model.nets), 43)
        mcu = self.model.find_mcu()
        self.assertIsNotNone(mcu)
        self.assertEqual(mcu.designator, "U1")
        self.assertEqual(mcu.lcsc_part, "C2913202")

    def test_esp32s3_hardware_audit_passes_zero_errors(self) -> None:
        findings = audit_netlist(self.model, "esp32s3")
        errors = [f for f in findings if f.severity == "ERROR"]
        warns = [f for f in findings if f.severity == "WARN"]
        self.assertEqual(errors, [], f"Unexpected ERROR findings: {errors}")
        self.assertEqual(warns, [], f"Unexpected WARN findings: {warns}")
        self.assertGreaterEqual(len(findings), 8)

    def test_signal_extraction_matches_design_spec(self) -> None:
        sig = extract_signal_gpios(self.model)
        self.assertEqual(sig["ADC_LIGHT"], 1)
        self.assertEqual(sig["USER_LED"], 2)
        self.assertEqual(sig["I2C_SDA"], 4)
        self.assertEqual(sig["I2C_SCL"], 5)
        self.assertEqual(sig["BUZZER_PWM"], 6)
        self.assertEqual(sig["ENC_A"], 7)
        self.assertEqual(sig["ENC_B"], 8)
        self.assertEqual(sig["ENC_SW"], 9)
        self.assertEqual(sig["FLASH_CS"], 10)
        self.assertEqual(sig["FLASH_MOSI"], 11)
        self.assertEqual(sig["FLASH_SCK"], 12)
        self.assertEqual(sig["FLASH_MISO"], 13)
        self.assertEqual(sig["USB_DM"], 19)
        self.assertEqual(sig["USB_DP"], 20)
        self.assertEqual(sig["LCD_SCK"], 21)
        self.assertEqual(sig["LCD_D0"], 47)
        self.assertEqual(sig["LCD_D1"], 48)
        self.assertEqual(sig["LCD_D2"], 38)
        self.assertEqual(sig["LCD_D3"], 39)
        self.assertEqual(sig["LCD_PWR_EN"], 42)
        self.assertEqual(sig["UART0_TX"], 43)
        self.assertEqual(sig["UART0_RX"], 44)
        # Octal PSRAM pins must never appear in mapped signals
        for reserved in (35, 36, 37):
            self.assertNotIn(reserved, sig.values())

    def test_generate_board_and_drift_detection(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="jlc_zephyr_test_"))
        try:
            written = generate_zephyr_board(self.model, tmp)
            self.assertEqual(len(written), 7)
            # 1. Exact generated board must report 0 drift
            issues = verify_board_against_netlist(self.model, tmp)
            self.assertEqual(issues, [])
            # 2. Mutate I2C_SDA in pinctrl and verify drift detector catches it!
            pinctrl = tmp / "deskpulse_esp32s3-pinctrl.dtsi"
            pinctrl.write_text(
                pinctrl.read_text(encoding="utf-8").replace("I2C0_SDA_GPIO4", "I2C0_SDA_GPIO17"),
                encoding="utf-8",
            )
            drift = verify_board_against_netlist(self.model, tmp)
            self.assertEqual(len(drift), 1)
            self.assertEqual(drift[0].signal, "I2C_SDA")
            self.assertEqual(drift[0].expected_gpio, 4)
            self.assertEqual(drift[0].actual_in_dts, "17")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_cross_wifi_mcu_migration_solver(self) -> None:
        p_c6 = plan_migration(self.model, "esp32c6")
        # ESP32-C6 has 24 usable GPIOs vs 29 board signals (25 after QSPI drop + SPI2 share => 1-pin deficit)
        self.assertEqual(p_c6.feasibility, "NEEDS_IO_MITIGATION")
        self.assertTrue(any(r.status == "SHARED_BUS" for r in p_c6.remaps))
        self.assertTrue(any("缺口 1 路" in d for d in p_c6.hardware_deltas))

        p_rw = plan_migration(self.model, "rw612")
        self.assertEqual(p_rw.feasibility, "DROP_IN_COMPATIBLE")
        self.assertEqual(p_rw.mapped_count, p_rw.total_signals)

        p_nrf = plan_migration(self.model, "nrf5340_nrf7002")
        self.assertEqual(p_nrf.feasibility, "COMPATIBLE_WITH_BUS_SHARING")
        self.assertEqual(p_nrf.mapped_count, p_nrf.total_signals)

        md = render_migration_markdown([p_c6, p_rw, p_nrf])
        self.assertIn("ESP32-C6-WROOM-1-N8", md)
        self.assertIn("NXP RW612", md)
        self.assertIn("Nordic nRF5340", md)

    def test_bom_grouping_and_pinout_report(self) -> None:
        rows = group_bom(self.model)
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(int(r["qty"]) for r in rows), 55)
        basic_qty = sum(int(r["qty"]) for r in rows if r["smt_tier"] == "Basic")
        self.assertGreaterEqual(basic_qty, 40)
        md = render_pinout_markdown(self.model)
        self.assertIn("ESP32-S3-WROOM-1-N16R8", md)
        self.assertIn("C2913202", md)

    def test_programmatic_overlay_synthesis_and_dashboard(self) -> None:
        for target_id, expected_bus in [
            ("esp32c6", "&spi2"),
            ("rw612", "&flexcomm1"),
            ("nrf5340_nrf7002", "&spi4"),
        ]:
            plan = plan_migration(self.model, target_id)
            ov = render_target_overlay(plan)
            self.assertIn("AUTO-SYNTHESIZED BY jlc-zephyr migrate", ov)
            self.assertIn(expected_bus, ov)
            self.assertIn("sensirion,sht3xd", ov)
            self.assertIn("jedec,spi-nor", ov)
        html_doc = render_dashboard_html(self.model, "esp32s3")
        self.assertIn("<!DOCTYPE html>", html_doc)
        self.assertIn("DeskPulse ESP32-S3", html_doc)
        self.assertIn("HW-PSRAM-01", html_doc)
        self.assertIn("NXP RW612", html_doc)

    def test_fault_injected_netlist_catches_all_four_errors(self) -> None:
        fault_path = REPO_ROOT / "benchmarks" / "fixtures" / "fault_injected_esp32s3.enet"
        if not fault_path.exists():
            self.skipTest("fault fixture not generated yet")
        fault_model = parse_enet(fault_path)
        findings = audit_netlist(fault_model, "esp32s3")
        err_ids = {f.rule_id for f in findings if f.severity == "ERROR"}
        self.assertTrue({"HW-PSRAM-01", "HW-ADC-03", "HW-USBC-04", "HW-NET-07"}.issubset(err_ids), err_ids)

    def test_round_v2_netlist_and_ten_rule_audio_ioexp_audit(self) -> None:
        self.assertTrue(ENET_V2_PATH.exists(), f"Missing v2 netlist: {ENET_V2_PATH}")
        m2 = parse_enet(ENET_V2_PATH)
        self.assertEqual(len(m2.components), 68)
        self.assertEqual(len(m2.nets), 52)
        findings = audit_netlist(m2, "esp32s3")
        self.assertEqual([f for f in findings if f.severity in ("ERROR", "WARN")], [])
        rule_ids = {f.rule_id for f in findings}
        self.assertTrue({"HW-AUDIO-09", "HW-MIC-10", "HW-IOEXP-11"}.issubset(rule_ids), rule_ids)

    def test_round_v2_board_generation_and_ioexp_drift_detection(self) -> None:
        m2 = parse_enet(ENET_V2_PATH)
        tmp = Path(tempfile.mkdtemp(prefix="jlc_zephyr_v2_test_"))
        try:
            written = generate_zephyr_board(m2, tmp)
            self.assertEqual(len(written), 7)
            self.assertEqual(verify_board_against_netlist(m2, tmp), [])
            # Mutate I2S_BCLK in pinctrl and TCA9534 BTN_BACK in dts -> both caught!
            pinctrl = tmp / "deskpulse_round_v2-pinctrl.dtsi"
            pinctrl.write_text(
                pinctrl.read_text(encoding="utf-8").replace("I2S0_O_BCK_GPIO6", "I2S0_O_BCK_GPIO18"),
                encoding="utf-8",
            )
            dts = tmp / "deskpulse_round_v2_esp32s3_procpu.dts"
            dts.write_text(
                dts.read_text(encoding="utf-8").replace("<&ioexp 7 GPIO_ACTIVE_LOW>", "<&ioexp 3 GPIO_ACTIVE_LOW>"),
                encoding="utf-8",
            )
            drift = verify_board_against_netlist(m2, tmp)
            self.assertEqual({d.signal for d in drift}, {"I2S_BCLK", "ioexp:BTN_BACK"})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_round_v2_migration_and_dashboard(self) -> None:
        m2 = parse_enet(ENET_V2_PATH)
        p_rw = plan_migration(m2, "rw612")
        self.assertEqual(p_rw.feasibility, "DROP_IN_COMPATIBLE")
        self.assertTrue(any(r.domain == "I2S_AUDIO" for r in p_rw.remaps))
        self.assertTrue(any(r.domain == "IOEXP" for r in p_rw.remaps))
        html_doc = render_dashboard_html(m2, "esp32s3")
        self.assertIn("HW-AUDIO-09", html_doc)
        self.assertIn("HW-IOEXP-11", html_doc)


if __name__ == "__main__":
    unittest.main()
