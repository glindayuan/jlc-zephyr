"""Command-line interface for jlc-zephyr."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from .bom_report import group_bom, render_pinout_markdown
from .dts_gen import generate_zephyr_board, verify_board_against_netlist
from .migrate import plan_migration, render_migration_markdown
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
    p_mig.add_argument("--json", action="store_true", help="Output JSON")

    p_pin = sub.add_parser("pinout", help="Extract full MCU pinout & JLCPCB Basic-part BOM analysis")
    p_pin.add_argument("--netlist", required=True, help="Path to .enet file")
    p_pin.add_argument("--out-md", help="Optional Markdown output path")
    p_pin.add_argument("--json", action="store_true", help="Output grouped BOM JSON")

    args = parser.parse_args(argv)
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
        if args.json:
            print(json.dumps([dataclasses.asdict(p) for p in plans], ensure_ascii=False, indent=2))
        else:
            for p in plans:
                print(f"  ESP32-S3 -> {p.target_display_name}: {p.feasibility} ({p.mapped_count}/{p.total_signals} signals)")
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
