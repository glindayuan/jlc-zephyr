#!/usr/bin/env python3
"""Automated objective benchmark grader for jlc-zephyr cross-model AI Agent evaluation."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from jlc_zephyr.bom_report import group_bom  # noqa: E402
from jlc_zephyr.dashboard import render_dashboard_html  # noqa: E402
from jlc_zephyr.dts_gen import generate_zephyr_board, verify_board_against_netlist  # noqa: E402
from jlc_zephyr.eda_driver import sync_eprj3  # noqa: E402
from jlc_zephyr.migrate import plan_migration, render_target_overlay  # noqa: E402
from jlc_zephyr.netlist import parse_enet  # noqa: E402
from jlc_zephyr.rules import audit_netlist  # noqa: E402

CLEAN_ENET = REPO_ROOT / "hardware" / "deskpulse-esp32s3" / "exports" / "deskpulse.enet"
FAULT_ENET = REPO_ROOT / "benchmarks" / "fixtures" / "fault_injected_esp32s3.enet"
EPRJ3_PATH = REPO_ROOT / "hardware" / "deskpulse-esp32s3" / "project" / "DeskPulse_ESP32S3.eprj3"


def build_fault_fixture() -> Path:
    """Create a deterministic fault-injected .enet from the clean netlist if absent."""
    FAULT_ENET.parent.mkdir(parents=True, exist_ok=True)
    raw = json.loads(CLEAN_ENET.read_text(encoding="utf-8"))
    mut = copy.deepcopy(raw)
    for uid, comp in mut["components"].items():
        des = comp.get("props", {}).get("Designator")
        if des == "U1":
            pmap = comp["pinInfoMap"]
            # Fault 1 (HW-PSRAM-01): Connect LCD_D2 onto Octal PSRAM reserved GPIO35 (pin 28)
            pmap["28"]["net"] = "LCD_D2"
            pmap["31"]["net"] = ""
            # Fault 2 (HW-ADC-03): Move ADC_LIGHT onto Wi-Fi conflicting ADC2 pin GPIO17 (pin 10)
            pmap["10"]["net"] = "ADC_LIGHT"
            pmap["39"]["net"] = ""
        elif des == "R1":
            # Fault 3 & 4 (HW-USBC-04 & HW-NET-07): Disconnect R1 GND pull-down on USB_CC1
            comp["pinInfoMap"]["1"]["net"] = ""
            comp["pinInfoMap"]["2"]["net"] = ""
    FAULT_ENET.write_text(json.dumps(mut, ensure_ascii=False, indent=2), encoding="utf-8")
    return FAULT_ENET


def run_benchmark(model_name: str, live_eda: bool) -> dict:
    if not FAULT_ENET.exists():
        build_fault_fixture()

    results = []
    total_score = 0
    max_score = 100 if live_eda else 80

    # T1 (15 pts): Clean netlist silicon audit
    clean_model = parse_enet(CLEAN_ENET)
    t1_findings = audit_netlist(clean_model, "esp32s3")
    t1_ok = (
        len(t1_findings) >= 8
        and all(f.severity == "PASS" for f in t1_findings)
    )
    t1_pts = 15 if t1_ok else 0
    total_score += t1_pts
    results.append({
        "id": "T1",
        "name": "Clean ESP32-S3 Silicon Rule Audit",
        "passed": t1_ok,
        "score": t1_pts,
        "maxScore": 15,
        "detail": f"{len(t1_findings)} checks, {sum(1 for f in t1_findings if f.severity == 'PASS')} PASS",
    })

    # T2 (20 pts): Fault-injected netlist detection (must catch all 4 injected ERROR rules!)
    fault_model = parse_enet(FAULT_ENET)
    t2_findings = audit_netlist(fault_model, "esp32s3")
    caught_errors = {f.rule_id for f in t2_findings if f.severity == "ERROR"}
    expected_errors = {"HW-PSRAM-01", "HW-ADC-03", "HW-USBC-04", "HW-NET-07"}
    t2_ok = expected_errors.issubset(caught_errors)
    t2_pts = 20 if t2_ok else 0
    total_score += t2_pts
    results.append({
        "id": "T2",
        "name": "Fault-Injection Interception (PSRAM / ADC2 / USB-C CC / Floating Net)",
        "passed": t2_ok,
        "score": t2_pts,
        "maxScore": 20,
        "detail": f"expected={sorted(expected_errors)}, caught={sorted(caught_errors)}",
    })

    # T3 (20 pts): Zephyr Board generation + 0-drift verification + mutation catch
    tmp = Path(tempfile.mkdtemp(prefix="jlc_zephyr_bench_"))
    try:
        written = generate_zephyr_board(clean_model, tmp)
        zero_drift = verify_board_against_netlist(clean_model, tmp)
        pinctrl = tmp / "deskpulse_esp32s3-pinctrl.dtsi"
        pinctrl.write_text(pinctrl.read_text(encoding="utf-8").replace("I2C0_SDA_GPIO4", "I2C0_SDA_GPIO17"), encoding="utf-8")
        caught_drift = verify_board_against_netlist(clean_model, tmp)
        t3_ok = len(written) == 7 and len(zero_drift) == 0 and len(caught_drift) == 1 and caught_drift[0].signal == "I2C_SDA"
        t3_pts = 20 if t3_ok else 0
        total_score += t3_pts
        results.append({
            "id": "T3",
            "name": "Zephyr Board Generation & Zero-Drift Guard",
            "passed": t3_ok,
            "score": t3_pts,
            "maxScore": 20,
            "detail": f"generated={len(written)}, clean_drift={len(zero_drift)}, injected_drift_caught={len(caught_drift)}",
        })

        # T4 (15 pts): Cross-Wi-Fi MCU migration solving & overlay synthesis
        p_c6 = plan_migration(clean_model, "esp32c6")
        p_rw = plan_migration(clean_model, "rw612")
        p_nrf = plan_migration(clean_model, "nrf5340_nrf7002")
        ovs = [render_target_overlay(p) for p in (p_c6, p_rw, p_nrf)]
        t4_ok = (
            p_c6.feasibility == "NEEDS_IO_MITIGATION"
            and p_rw.feasibility == "DROP_IN_COMPATIBLE"
            and p_nrf.feasibility == "COMPATIBLE_WITH_BUS_SHARING"
            and all("sensirion,sht3xd" in o and "jedec,spi-nor" in o for o in ovs)
        )
        t4_pts = 15 if t4_ok else 0
        total_score += t4_pts
        results.append({
            "id": "T4",
            "name": "Cross-Wi-Fi MCU Migration & Overlay Synthesis",
            "passed": t4_ok,
            "score": t4_pts,
            "maxScore": 15,
            "detail": f"c6={p_c6.feasibility}, rw612={p_rw.feasibility}, nrf={p_nrf.feasibility}",
        })

        # T5 (10 pts): Dashboard HTML + BOM Basic coverage
        dash_html = render_dashboard_html(clean_model, "esp32s3")
        bom = group_bom(clean_model)
        t5_ok = (
            "<!DOCTYPE html>" in dash_html
            and "HW-PSRAM-01" in dash_html
            and len(bom) == 24
            and sum(int(r["qty"]) for r in bom) == 55
        )
        t5_pts = 10 if t5_ok else 0
        total_score += t5_pts
        results.append({
            "id": "T5",
            "name": "Offline HTML Dashboard & BOM Grouping",
            "passed": t5_ok,
            "score": t5_pts,
            "maxScore": 10,
            "detail": f"html_bytes={len(dash_html)}, bom_unique={len(bom)}, total_qty={sum(int(r['qty']) for r in bom)}",
        })

        # T6 (20 pts, optional --live-eda): Live JLCEDA Pro CLI sync
        if live_eda:
            sync_enet = tmp / "live_synced.enet"
            sync_res = sync_eprj3(EPRJ3_PATH, sync_enet, check_pcb_drc=True)
            t6_ok = (
                sync_res.schematic_components == 55
                and sync_res.schematic_overlaps == 0
                and sync_res.pcb_drc_state == "passed"
                and sync_res.pcb_drc_errors == 0
                and sync_res.pcb_ratlines == 0
                and sync_res.session_closed
            )
            t6_pts = 20 if t6_ok else 0
            total_score += t6_pts
            results.append({
                "id": "T6",
                "name": "Live JLCEDA Pro CLI .eprj3 Sync & Zero-DRC Verification",
                "passed": t6_ok,
                "score": t6_pts,
                "maxScore": 20,
                "detail": (
                    f"cli={sync_res.cli_executable}, comps={sync_res.schematic_components}, "
                    f"overlaps={sync_res.schematic_overlaps}, drc={sync_res.pcb_drc_state}({sync_res.pcb_drc_errors}), "
                    f"ratlines={sync_res.pcb_ratlines}, closed={sync_res.session_closed}"
                ),
            })
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return {
        "model": model_name,
        "timestampUtc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "full_live_eda" if live_eda else "offline_5_tasks",
        "score": total_score,
        "maxScore": max_score,
        "allPassed": all(r["passed"] for r in results),
        "tasks": results,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", required=True, help="Model vendor/name label, e.g. google/gemini-antigravity")
    ap.add_argument("--live-eda", action="store_true", help="Include Task T6 live lceda-pro CLI verification")
    ap.add_argument("--build-fixture-only", action="store_true", help="Only regenerate fault_injected_esp32s3.enet")
    args = ap.parse_args()

    if args.build_fixture_only:
        p = build_fault_fixture()
        print(f"Built fault fixture: {p}")
        return 0

    report = run_benchmark(args.model, live_eda=args.live_eda)
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", args.model.strip()).strip("_")
    out_dir = REPO_ROOT / "benchmarks" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{slug}.json"
    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"=== jlc-zephyr Benchmark [{report['model']}] ({report['mode']}) ===")
    for t in report["tasks"]:
        status = "PASS" if t["passed"] else "FAIL"
        print(f"  [{status}] {t['id']} ({t['score']:2d}/{t['maxScore']:2d}) {t['name']} -> {t['detail']}")
    print(f"TOTAL: {report['score']}/{report['maxScore']} (allPassed={report['allPassed']})")
    print(f"Saved scorecard: {out_file}")
    return 0 if report["allPassed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
