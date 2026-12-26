"""MCU silicon profiles and electrical hardware rule audit engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set

from .netlist import NetlistModel


@dataclass(frozen=True)
class AuditFinding:
    rule_id: str
    severity: str  # PASS | INFO | WARN | ERROR
    title: str
    detail: str
    evidence: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class McuProfile:
    id: str
    display_name: str
    vendor: str
    arch: str
    zephyr_board_base: str
    zephyr_soc: str
    wifi_standard: str
    ble_standard: str
    flash_mb: int
    ram_kb: int
    psram_mb: int
    native_usb: bool
    has_qspi_display: bool
    gp_spi_controllers: int
    usable_gpios: List[int]
    adc1_gpios: Set[int]
    adc2_wifi_conflict_gpios: Set[int]
    strapping_gpios: Set[int]
    psram_reserved_gpios: Set[int]
    usb_dm_gpio: int | None
    usb_dp_gpio: int | None
    uart0_tx_gpio: int
    uart0_rx_gpio: int
    notes: str = ""


MCU_PROFILES: Dict[str, McuProfile] = {
    "esp32s3": McuProfile(
        id="esp32s3",
        display_name="ESP32-S3-WROOM-1-N16R8",
        vendor="Espressif",
        arch="Xtensa LX7 Dual-Core 240MHz",
        zephyr_board_base="esp32s3_devkitc",
        zephyr_soc="esp32s3",
        wifi_standard="Wi-Fi 4 (802.11b/g/n)",
        ble_standard="BLE 5.0",
        flash_mb=16,
        ram_kb=512,
        psram_mb=8,
        native_usb=True,
        has_qspi_display=True,
        gp_spi_controllers=2,  # SPI2 + SPI3
        usable_gpios=[
            0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18,
            19, 20, 21, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48,
        ],
        adc1_gpios={1, 2, 3, 4, 5, 6, 7, 8, 9, 10},
        adc2_wifi_conflict_gpios={11, 12, 13, 14, 15, 16, 17, 18, 19, 20},
        strapping_gpios={0, 3, 45, 46},
        psram_reserved_gpios={35, 36, 37},
        usb_dm_gpio=19,
        usb_dp_gpio=20,
        uart0_tx_gpio=43,
        uart0_rx_gpio=44,
        notes="N16R8 uses Octal PSRAM on GPIO35/36/37; ADC2 unavailable while Wi-Fi active.",
    ),
    "esp32c6": McuProfile(
        id="esp32c6",
        display_name="ESP32-C6-WROOM-1-N8",
        vendor="Espressif",
        arch="RISC-V RV32IMAC 160MHz",
        zephyr_board_base="esp32c6_devkitc",
        zephyr_soc="esp32c6",
        wifi_standard="Wi-Fi 6 (802.11ax 2.4GHz)",
        ble_standard="BLE 5.3 + 802.15.4 (Thread/Zigbee)",
        flash_mb=8,
        ram_kb=512,
        psram_mb=0,
        native_usb=True,
        has_qspi_display=False,
        gp_spi_controllers=1,  # Only SPI2 general-purpose!
        usable_gpios=[
            0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
        ],
        adc1_gpios={0, 1, 2, 3, 4, 5, 6},
        adc2_wifi_conflict_gpios=set(),
        strapping_gpios={4, 5, 8, 9, 15},
        psram_reserved_gpios=set(),
        usb_dm_gpio=12,
        usb_dp_gpio=13,
        uart0_tx_gpio=16,
        uart0_rx_gpio=17,
        notes="Single GP-SPI2 controller & 24 GPIOs: Flash+Display must share SPI2 (dual-CS) and drop QSPI D2/D3.",
    ),
    "rw612": McuProfile(
        id="rw612",
        display_name="NXP RW612 (Tri-Radio Wi-Fi 6)",
        vendor="NXP",
        arch="Arm Cortex-M33 260MHz + TrustZone",
        zephyr_board_base="frdm_rw612",
        zephyr_soc="rw612",
        wifi_standard="Wi-Fi 6 Dual-Band (2.4/5GHz)",
        ble_standard="BLE 5.4 + 802.15.4",
        flash_mb=64,
        ram_kb=1280,
        psram_mb=8,
        native_usb=True,
        has_qspi_display=True,
        gp_spi_controllers=4,  # Flexcomm + LCDIC
        usable_gpios=list(range(0, 64)),
        adc1_gpios={42, 43, 44, 45, 46, 47, 48, 49},
        adc2_wifi_conflict_gpios=set(),
        strapping_gpios={0, 1},
        psram_reserved_gpios=set(),
        usb_dm_gpio=None,  # Dedicated USB HS pins
        usb_dp_gpio=None,
        uart0_tx_gpio=3,
        uart0_rx_gpio=2,
        notes="Dedicated LCDIC QSPI controller + Flexcomm I2C/SPI + 1.2MB SRAM; highest drop-in headroom.",
    ),
    "nrf5340_nrf7002": McuProfile(
        id="nrf5340_nrf7002",
        display_name="Nordic nRF5340 + nRF7002 (Wi-Fi 6 Companion)",
        vendor="Nordic Semiconductor",
        arch="Dual Arm Cortex-M33 (128MHz + 64MHz)",
        zephyr_board_base="nrf7002dk/nrf5340/cpuapp",
        zephyr_soc="nrf5340",
        wifi_standard="Wi-Fi 6 Dual-Band (via nRF7002 QSPI)",
        ble_standard="BLE 5.3 + LE Audio",
        flash_mb=1,
        ram_kb=512,
        psram_mb=0,
        native_usb=True,
        has_qspi_display=True,
        gp_spi_controllers=4,  # SPIM0..SPIM4 (SPIM4 32MHz)
        usable_gpios=list(range(0, 48)),
        adc1_gpios={4, 5, 6, 7, 25, 26, 27, 28},
        adc2_wifi_conflict_gpios=set(),
        strapping_gpios=set(),
        psram_reserved_gpios={13, 14, 15, 16, 17, 18},  # QSPI bus used by nRF7002 companion
        usb_dm_gpio=None,  # Dedicated USB pins
        usb_dp_gpio=None,
        uart0_tx_gpio=20,
        uart0_rx_gpio=22,
        notes="nRF7002 occupies QSPI; display runs on 32MHz SPIM4; best Zephyr mainline power-management maturity.",
    ),
}


def audit_netlist(model: NetlistModel, mcu_id: str = "esp32s3") -> List[AuditFinding]:
    """Run deterministic MCU silicon & hardware best-practice checks on a parsed .enet."""
    profile = MCU_PROFILES[mcu_id]
    findings: List[AuditFinding] = []
    mcu = model.find_mcu()
    if not mcu:
        return [AuditFinding("E000", "ERROR", "未找到主控 MCU", "网表中未检测到主控器件")]

    gpio_map = model.mcu_gpio_map(mcu)

    # 1. Octal PSRAM reserved pins check
    psram_conflicts = []
    for g in sorted(profile.psram_reserved_gpios):
        net, pname = gpio_map.get(g, ("", f"IO{g}"))
        if net:
            psram_conflicts.append(f"{pname} -> {net}")
    if psram_conflicts:
        findings.append(AuditFinding(
            "HW-PSRAM-01", "ERROR", "Octal PSRAM 保留引脚冲突",
            f"检测到外部网络占用了 {profile.display_name} 内部 PSRAM 专用引脚，将导致启动崩溃或 PSRAM 不可用。",
            psram_conflicts,
        ))
    else:
        findings.append(AuditFinding(
            "HW-PSRAM-01", "PASS", "Octal PSRAM 保留引脚安全",
            f"保留引脚 {sorted(profile.psram_reserved_gpios)} 均保持未连接 (NC)。",
            [f"NC: GPIO{g}" for g in sorted(profile.psram_reserved_gpios)],
        ))

    # 2. Strapping pins safety check
    strap_issues = []
    strap_ok = []
    for g in sorted(profile.strapping_gpios):
        net, pname = gpio_map.get(g, ("", f"IO{g}"))
        if not net:
            strap_ok.append(f"{pname}=NC")
        elif g == 0:
            # Verify GPIO0 (BOOT) has a pull-up resistor to 3V3 and only connects to button/pull-up
            peers = model.components_on_net(net)
            has_pullup = any(
                p.designator.startswith("R")
                and any(op.net in ("3V3", "VCC", "VDD") for op in model.components[p.designator].pins.values())
                for p in peers
            )
            if has_pullup:
                strap_ok.append(f"{pname}({net}, 带上拉电阻)")
            else:
                strap_issues.append(f"{pname}({net}) 缺少 3V3 上拉电阻，存在误入下载模式风险")
        else:
            strap_issues.append(f"Strapping 引脚 {pname} 连接到网络 {net}，需确认上电电平不会改变启动/VDD_SPI模式")
    if strap_issues:
        findings.append(AuditFinding("HW-STRAP-02", "WARN", "Strapping 引脚风险", "; ".join(strap_issues), strap_issues))
    else:
        findings.append(AuditFinding("HW-STRAP-02", "PASS", "Strapping 启动引脚全部合规", "启动配置脚均处于安全状态。", strap_ok))

    # 3. ADC2 + Wi-Fi conflict check
    adc_conflicts = []
    adc_ok = []
    for g, (net, pname) in sorted(gpio_map.items()):
        if not net:
            continue
        if any(k in net.upper() for k in ("ADC", "LIGHT", "NTC", "BATT", "VREF", "SENSE")):
            if g in profile.adc2_wifi_conflict_gpios:
                adc_conflicts.append(f"{pname}({net}) 位于 ADC2，Wi-Fi 开启时不可用")
            elif g in profile.adc1_gpios:
                adc_ok.append(f"{pname}({net}) 位于 Wi-Fi 安全的 ADC1")
    if adc_conflicts:
        findings.append(AuditFinding("HW-ADC-03", "ERROR", "ADC2 与 Wi-Fi 冲突", "; ".join(adc_conflicts), adc_conflicts))
    else:
        findings.append(AuditFinding("HW-ADC-03", "PASS", "模拟采样避开 Wi-Fi ADC2 冲突", "所有模拟检测通道均分配在 ADC1。", adc_ok))

    # 4. USB-C CC1/CC2 5.1k pull-downs & native USB D+/D- check
    cc_nets = [n for n in model.nets if "CC1" in n.upper() or "CC2" in n.upper()]
    cc_ok = []
    cc_missing = []
    for cc in sorted(cc_nets):
        peers = model.components_on_net(cc)
        has_gnd_r = any(
            p.designator.startswith("R")
            and any(op.net == "GND" for op in model.components[p.designator].pins.values())
            for p in peers
        )
        if has_gnd_r:
            cc_ok.append(f"{cc} -> 下拉电阻到 GND")
        else:
            cc_missing.append(cc)
    if len(cc_ok) >= 2 and not cc_missing:
        findings.append(AuditFinding("HW-USBC-04", "PASS", "USB-C CC1/CC2 Sink 下拉合规", "双路 CC 引脚均具备独立下拉电阻到 GND。", cc_ok))
    else:
        findings.append(AuditFinding("HW-USBC-04", "ERROR", "USB-C CC 下拉缺失", "缺少双路独立 5.1k CC1/CC2 下拉，C-to-C 线将无法供电。", cc_missing or ["CC1/CC2"]))

    # 5. I2C bus pull-up check
    i2c_missing = []
    i2c_ok = []
    for sig in ("I2C_SDA", "I2C_SCL"):
        peers = model.components_on_net(sig)
        pullups = [
            p.designator
            for p in peers
            if p.designator.startswith("R")
            and any(op.net in ("3V3", "VCC", "VDD") for op in model.components[p.designator].pins.values())
        ]
        if pullups:
            i2c_ok.append(f"{sig} 上拉: {','.join(pullups)}")
        else:
            i2c_missing.append(sig)
    if i2c_missing:
        findings.append(AuditFinding("HW-I2C-05", "ERROR", "I2C 总线缺少上拉电阻", f"缺失上拉: {', '.join(i2c_missing)}", i2c_missing))
    else:
        findings.append(AuditFinding("HW-I2C-05", "PASS", "I2C 总线上拉完整", "SDA/SCL 均配置外部上拉电阻。", i2c_ok))

    # 6. Inductive buzzer flyback diode check
    bz_comps = [c for c in model.components.values() if c.designator.startswith("BZ")]
    if bz_comps:
        bz = bz_comps[0]
        bz_nets = {p.net for p in bz.pins.values() if p.net}
        has_diode = any(
            c.designator.startswith("D")
            and len({p.net for p in c.pins.values() if p.net} & bz_nets) >= 2
            for c in model.components.values()
        )
        if has_diode:
            findings.append(AuditFinding("HW-BZ-06", "PASS", "无源蜂鸣器续流保护完整", "蜂鸣器两端已并联续流二极管，防止关断反电动势击穿驱动 MOS。", sorted(bz_nets)))
        else:
            findings.append(AuditFinding("HW-BZ-06", "WARN", "无源蜂鸣器缺少续流二极管", "建议在蜂鸣器两端并联 1N4148W 续流二极管。", sorted(bz_nets)))

    # 7. Single-pin floating nets check
    single_nets = [f"{n}({pins[0].designator}.{pins[0].pin_number})" for n, pins in sorted(model.nets.items()) if len(pins) < 2]
    if single_nets:
        findings.append(AuditFinding("HW-NET-07", "ERROR", "存在单端悬空网络", f"发现 {len(single_nets)} 个仅连接 1 个引脚的网络。", single_nets))
    else:
        findings.append(AuditFinding("HW-NET-07", "PASS", "全网表无单端悬空网络", f"共 {len(model.nets)} 个命名网络，全部至少具备 2 个有效电气连接点。", [f"nets={len(model.nets)}", f"components={len(model.components)}"]))

    # 8. Power rail decoupling coverage
    rails = [r for r in ("VBUS_5V", "3V3", "LCD_3V3", "LCD_1V8") if r in model.nets]
    rail_caps = []
    rail_missing = []
    for r in rails:
        caps = sorted({
            p.designator
            for p in model.components_on_net(r)
            if p.designator.startswith("C")
            and any(op.net == "GND" for op in model.components[p.designator].pins.values())
        })
        if caps:
            rail_caps.append(f"{r}: {len(caps)}颗 ({','.join(caps)})")
        else:
            rail_missing.append(r)
    if rail_missing:
        findings.append(AuditFinding("HW-PWR-08", "WARN", "电源轨缺少去耦电容", f"未检测到对地去耦电容: {', '.join(rail_missing)}", rail_missing))
    else:
        findings.append(AuditFinding("HW-PWR-08", "PASS", "全电源轨去耦电容完整", "所有主要电源轨均配有对地滤波/去耦电容。", rail_caps))

    return findings
