"""Parser for JLCEDA / EasyEDA Pro (.enet) netlist files."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class PinRef:
    designator: str
    pin_number: str
    pin_name: str
    net: str
    component_name: str = ""
    lcsc_part: str = ""


@dataclass
class Component:
    uid: str
    designator: str
    name: str
    value: str
    footprint: str
    lcsc_part: str
    manufacturer_part: str
    pins: Dict[str, PinRef] = field(default_factory=dict)


@dataclass
class NetlistModel:
    source_path: str
    version: str
    project_id: str
    components: Dict[str, Component] = field(default_factory=dict)
    nets: Dict[str, List[PinRef]] = field(default_factory=dict)

    def find_mcu(self) -> Optional[Component]:
        """Locate the primary MCU module/IC by known families or highest pin count."""
        for comp in self.components.values():
            hay = f"{comp.name} {comp.value} {comp.manufacturer_part}".upper()
            if any(k in hay for k in ("ESP32", "RW612", "NRF53", "STM32", "WROOM", "WROVER")):
                return comp
        if not self.components:
            return None
        return max(self.components.values(), key=lambda c: len(c.pins))

    def mcu_gpio_map(self, mcu: Optional[Component] = None) -> Dict[int, Tuple[str, str]]:
        """Return {gpio_num: (net_name, raw_pin_name)} for an ESP32-family MCU."""
        mcu = mcu or self.find_mcu()
        if not mcu:
            return {}
        mapping: Dict[int, Tuple[str, str]] = {}
        for pin in mcu.pins.values():
            gpio = extract_gpio_number(pin.pin_name)
            if gpio is not None:
                mapping[gpio] = (pin.net, pin.pin_name)
        return mapping

    def components_on_net(self, net_name: str) -> List[PinRef]:
        return list(self.nets.get(net_name, []))


def extract_gpio_number(pin_name: str) -> Optional[int]:
    """Parse ESP32-style GPIO number from pin names such as IO4, GPIO18, TXD0, RXD0."""
    raw = pin_name.strip().upper()
    if raw == "TXD0":
        return 43
    if raw == "RXD0":
        return 44
    m = re.match(r"^(?:GPIO|IO)(\d+)$", raw)
    if m:
        return int(m.group(1))
    return None


def parse_enet(path: str | Path) -> NetlistModel:
    """Parse a JLCEDA Pro .enet JSON file into a structured NetlistModel."""
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    if "components" not in data or not isinstance(data["components"], dict):
        raise ValueError(f"Unsupported or malformed .enet file: {p}")

    model = NetlistModel(
        source_path=str(p),
        version=str(data.get("version", "")),
        project_id=str(data.get("projectId", "")),
    )

    for uid, raw_comp in data["components"].items():
        props = raw_comp.get("props") or {}
        designator = str(props.get("Designator") or uid).strip()
        name = str(props.get("Name") or props.get("Device") or "").strip()
        value = str(props.get("Value") or props.get("Resistance") or props.get("Capacitance") or "").strip()
        footprint = str(props.get("Footprint Name") or props.get("Footprint") or "").strip()
        lcsc = str(props.get("Supplier Part") or "").strip()
        mfr_part = str(props.get("Manufacturer Part") or "").strip()

        comp = Component(
            uid=uid,
            designator=designator,
            name=name,
            value=value,
            footprint=footprint,
            lcsc_part=lcsc,
            manufacturer_part=mfr_part,
        )

        pin_map = raw_comp.get("pinInfoMap") or {}
        for pnum, pinfo in pin_map.items():
            net = str(pinfo.get("net") or "").strip()
            pname = str(pinfo.get("name") or pnum).strip()
            pref = PinRef(
                designator=designator,
                pin_number=str(pnum),
                pin_name=pname,
                net=net,
                component_name=mfr_part or name,
                lcsc_part=lcsc,
            )
            comp.pins[str(pnum)] = pref
            if net:
                model.nets.setdefault(net, []).append(pref)

        model.components[designator] = comp

    return model
