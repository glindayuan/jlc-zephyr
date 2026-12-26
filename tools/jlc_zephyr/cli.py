"""Command-line interface for jlc-zephyr."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from .bom_report import group_bom, render_pinout_markdown
from .dashboard import write_dashboard
from .dts_gen import generate_zephyr_board, verify_board_against_netlist
from .eda_driver import sync_eprj3
from .migrate import plan_migration, render_migration_markdown, render_target_overlay
from .netlist import parse_enet
from .rules import MCU_PROFILES, audit_netlist


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="jlc-zephyr",
        description="JLCEDA Pro (.enet) -> Hardware Audit, Zephyr DTS Generator & Cross-Wi-Fi MCU Migration CLI",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_audit = sub.add_parser("audit", help="Audit a JLCEDA Pro .enet netlist against MCU hardware rules")
    p_audit.add_argument("--netlist", required=True, help="Path to .enet file")
    p_audit.add_argument("--mcu", default="esp32s3", choices=sorted(MCU_PROFILES), help="Target MCU profile")
    p_audit.add_argument("--json", action="store_true", help="Output JSON")

    p_gen = sub.add_parser("generate-board", help="Generate Zephyr HWMv2 Out-of-Tree Board from .enet netlist")
    p_gen.add_argument("--netlist", required=True, help="Path to .enet file")
    p_gen.add_argument("--out", required=True, help="Output board directory")

    p_ver = sub.add_parser("verify-dts", help="Verify zero pin drift between .enet netlist and Zephyr board DTS")
    p_ver.add_argument("--netlist", required=True, help="Path to .enet file")
    p_ver.add_argument("--board-dir", required=True, help="Path to generated Zephyr board directory")

    p_mig = sub.add_parser("migrate", help="Generate cross-Wi-Fi MCU pin remapping & migration report")
    p_mig.add_argument("--netlist", required=True, help="Path to .enet file")
    p_mig.add_argument("--targets", nargs="+", default=["esp32c6", "rw612", "nrf5340_nrf7002"], help="Target MCU IDs")
    p_mig.add_argument("--out-md", help="Optional Markdown report output path")
    p_mig.add_argument("--emit-overlays", help="Optional directory to auto-synthesize Zephyr target .overlay files")
    p_mig.add_argument("--json", action="store_true", help="Output JSON")

    p_dash = sub.add_parser("dashboard", help="Generate self-contained offline interactive HTML dashboard")
    p_dash.add_argument("--netlist", required=True, help="Path to .enet file")
    p_dash.add_argument("--mcu", default="esp32s3", choices=sorted(MCU_PROFILES), help="Active MCU profile")
    p_dash.add_argument("--out", required=True, help="Output HTML file path")

    p_pin = sub.add_parser("pinout", help="Extract full MCU pinout & JLCPCB Basic-part BOM analysis")
    p_pin.add_argument("--netlist", required=True, help="Path to .enet file")
    p_pin.add_argument("--out-md", help="Optional Markdown output path")
    p_pin.add_argument("--json", action="store_true", help="Output grouped BOM JSON")

    p_sync = sub.add_parser("sync", help="Live JLCEDA Pro CLI sync: .eprj3 -> .enet + PCB DRC + Audit + Zephyr Board")
    p_sync.add_argument("--project", required=True, help="Path to local .eprj3 project file")
    p_sync.add_argument("--netlist-out", required=True, help="Where to save exported .enet netlist")
    p_sync.add_argument("--board-out", help="Optional Zephyr board directory to regenerate")
    p_sync.add_argument("--mcu", default="esp32s3", choices=sorted(MCU_PROFILES), help="Active MCU profile")
    p_sync.add_argument("--cli", help="Optional lceda-pro / easyeda-pro executable override")
    p_sync.add_argument("--skip-pcb-drc", action="store_true", help="Skip PCB DRC & ratlines check")
    p_sync.add_argument("--json", action="store_true", help="Output structured JSON summary")

    args = parser.parse_args(argv)

    if args.cmd == "sync":
        res = sync_eprj3(
            args.project,
            args.netlist_out,
            cli_override=args.cli,
            check_pcb_drc=not args.skip_pcb_drc,
        )
        model = parse_enet(res.netlist_path)
        findings = audit_netlist(model, args.mcu)
        errors = [f for f in findings if f.severity == "ERROR"]
        board_files = []
        drift = []
        if args.board_out:
            board_files = [str(p) for p in generate_zephyr_board(model, args.board_out)]
            drift = [dataclasses.asdict(d) for d in verify_board_against_netlist(model, args.board_out)]
        payload = {
            "edaSync": dataclasses.asdict(res),
            "auditTotal": len(findings),
            "auditErrors": len(errors),
            "boardFiles": board_files,
            "dtsDriftCount": len(drift),
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"[jlc-zephyr sync] CLI: {res.cli_executable}")
            print(f"  原理图: {res.schematic_components} 器件, {len(model.nets)} 网络, 重叠={res.schematic_overlaps}")
            if res.pcb_drc_state is not None:
                print(f"  PCB 复核: DRC={res.pcb_drc_state} (错误={res.pcb_drc_errors}), 飞线={res.pcb_ratlines}")
            print(f"  硅片红线审计 [{args.mcu}]: {len(findings)} 项检查, {len(errors)} 个 ERROR")
            if args.board_out:
                print(f"  Zephyr Board: 生成 {len(board_files)} 个文件, 引脚漂移={len(drift)}")
            print(f"  会话清理: session_closed={res.session_closed}")
        failed = bool(errors or drift or res.schematic_overlaps > 0 or (res.pcb_drc_errors or 0) > 0 or (res.pcb_ratlines or 0) > 0)
        return 1 if failed else 0

    model = parse_enet(args.netlist)

    if args.cmd == "audit":
        findings = audit_netlist(model, args.mcu)
        errors = [f for f in findings if f.severity == "ERROR"]
        if args.json:
            print(json.dumps([dataclasses.asdict(f) for f in findings], ensure_ascii=False, indent=2))
        else:
            print(f"jlc-zephyr 硬件规则审计 [{args.mcu}] — 器件: {len(model.components)}, 网络: {len(model.nets)}")
            for f in findings:
                print(f"  [{f.severity:5s}] {f.rule_id} | {f.title}: {f.detail}")
                if f.evidence:
                    print(f"          证据: {', '.join(f.evidence)}")
            print(f"审计汇总: {len(findings)} 项检查, {len(errors)} 个 ERROR")
        return 1 if errors else 0

    if args.cmd == "generate-board":
        written = generate_zephyr_board(model, args.out)
        print(f"已从网表生成 Zephyr Out-of-Tree Board（共 {len(written)} 个文件）:")
        for p in written:
            print(f"  - {p}")
        return 0

    if args.cmd == "verify-dts":
        issues = verify_board_against_netlist(model, args.board_dir)
        if issues:
            print(f"检测到 {len(issues)} 处原理图与 Zephyr 设备树引脚不一致:")
            for it in issues:
                print(f"  - {it.signal}: 网表=GPIO{it.expected_gpio}, DTS={it.actual_in_dts} ({it.file})")
            return 2
        print("校验通过：Zephyr 设备树 (.dts / -pinctrl.dtsi) 与嘉立创原理图网表 100% 引脚一致（0 漂移）！")
        return 0

    if args.cmd == "migrate":
        plans = [plan_migration(model, t) for t in args.targets]
        if args.out_md:
            md = render_migration_markdown(plans)
            Path(args.out_md).write_text(md, encoding="utf-8")
            print(f"已写入跨 Wi-Fi MCU 迁移报告: {args.out_md}")
        if args.emit_overlays:
            ov_dir = Path(args.emit_overlays)
            ov_dir.mkdir(parents=True, exist_ok=True)
            for p in plans:
                fname = p.target_zephyr_board.replace("/", "_") + ".overlay"
                out_f = ov_dir / fname
                out_f.write_text(render_target_overlay(p), encoding="utf-8")
                print(f"已自动合成目标板 Overlay: {out_f}")
        if args.json:
            print(json.dumps([dataclasses.asdict(p) for p in plans], ensure_ascii=False, indent=2))
        else:
            for p in plans:
                print(f"  ESP32-S3 -> {p.target_display_name}: {p.feasibility} ({p.mapped_count}/{p.total_signals} signals)")
        return 0

    if args.cmd == "dashboard":
        out_p = write_dashboard(model, args.out, mcu_id=args.mcu)
        print(f"已生成离线交互式硬件-软件协同仪表盘: {out_p}")
        return 0

    if args.cmd == "pinout":
        if args.out_md:
            Path(args.out_md).write_text(render_pinout_markdown(model), encoding="utf-8")
            print(f"已写入引脚表与 BOM 分析报告: {args.out_md}")
        if args.json:
            print(json.dumps(group_bom(model), ensure_ascii=False, indent=2))
        elif not args.out_md:
            print(render_pinout_markdown(model))
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
