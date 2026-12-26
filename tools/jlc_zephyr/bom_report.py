"""Generate structured pinout & BOM summary reports directly from JLCEDA Pro .enet netlists."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from .netlist import Component, NetlistModel

# Commonly verified JLCPCB Basic SMT parts (0-fee SMT feeder on JLCPCB)
JLCPCB_BASIC_PARTS = {
    "C6186",   # AMS1117-3.3
    "C20917",  # AO3400A
    "C81598",  # 1N4148W
    "C2297",   # KT-0805G
    "C2286",   # KT-0603R
    "C318884", # TS-1187A-B-A-B
    "C25804",  # 10k 0603
    "C23162",  # 4.7k 0603
    "C23186",  # 5.1k 0603
    "C21190",  # 1k 0603
    "C14663",  # 100nF 0603
    "C15849",  # 1uF 0603
    "C19702",  # 10uF 0603
}


def group_bom(model: NetlistModel) -> List[Dict[str, object]]:
    """Group components by LCSC part number and annotate JLCPCB Basic vs Extended status."""
    groups: Dict[str, List[Component]] = defaultdict(list)
    for comp in model.components.values():
        key = comp.lcsc_part or comp.manufacturer_part or comp.name
        groups[key].append(comp)

    rows: List[Dict[str, object]] = []
    for key, comps in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        rep = comps[0]
        des_list = sorted(c.designator for c in comps)
        is_basic = rep.lcsc_part in JLCPCB_BASIC_PARTS
        rows.append({
            "lcsc": rep.lcsc_part or "-",
            "part": rep.manufacturer_part or rep.name or rep.value,
            "value": rep.value,
            "footprint": rep.footprint,
            "qty": len(comps),
            "designators": des_list,
            "smt_tier": "Basic" if is_basic else "Extended",
        })
    return rows


def render_pinout_markdown(model: NetlistModel) -> str:
    """Render an auto-extracted MCU pinout & grouped BOM Markdown report."""
    mcu = model.find_mcu()
    if not mcu:
        raise ValueError("No MCU found in netlist")

    lines = [
        f"# 自动提取引脚表与 BOM 分析（{mcu.manufacturer_part or mcu.name}）",
        "",
        f"> 数据源：`{model.source_path}`（共 `{len(model.components)}` 颗器件 / `{len(model.nets)}` 个有效网络）",
        "",
        "## 1. 主控全引脚连接表",
        "",
        "| 物理脚号 | 引脚名称 | 原理图网络 | 对端连接器件 |",
        "| --- | --- | --- | --- |",
    ]

    for pnum, pin in sorted(mcu.pins.items(), key=lambda kv: (int(kv[0]) if kv[0].isdigit() else 999, kv[0])):
        net = pin.net or "NC"
        if pin.net:
            peers = sorted({
                f"{p.designator}.{p.pin_number}"
                for p in model.components_on_net(pin.net)
                if p.designator != mcu.designator
            })
            peer_str = ", ".join(peers[:8]) + (" ..." if len(peers) > 8 else "")
        else:
            peer_str = "未连接 (No-Connect)"
        lines.append(f"| `{pnum}` | `{pin.pin_name}` | `{net}` | {peer_str} |")

    bom_rows = group_bom(model)
    basic_qty = sum(int(r["qty"]) for r in bom_rows if r["smt_tier"] == "Basic")
    total_qty = sum(int(r["qty"]) for r in bom_rows)
    lines.extend([
        "",
        "## 2. BOM 归类与嘉立创 SMT 基础库覆盖率",
        "",
        f"- 物料种类：`{len(bom_rows)}` 种，总贴片/插件数：`{total_qty}` 颗",
        f"- 嘉立创基础库覆盖：`{basic_qty}/{total_qty}` 颗（`{basic_qty * 100.0 / max(total_qty, 1):.1f}%`，显著降低 SMT 换料费）",
        "",
        "| LCSC 编号 | 料号 / 描述 | 封装 | 数量 | 库类型 | 位号列表 |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for r in bom_rows:
        des = ", ".join(r["designators"])  # type: ignore[arg-type]
        lines.append(
            f"| `{r['lcsc']}` | {r['part']} | `{r['footprint']}` | {r['qty']} | `{r['smt_tier']}` | {des} |"
        )
    return "\n".join(lines) + "\n"
