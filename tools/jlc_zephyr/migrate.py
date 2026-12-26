"""Cross-Wi-Fi MCU migration planner and constraint-based pin remapping solver."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .netlist import NetlistModel
from .rules import MCU_PROFILES, McuProfile


@dataclass(frozen=True)
class SignalRequirement:
    net: str
    source_gpio: int
    domain: str  # USB | UART | I2C | FLASH_SPI | DISPLAY_QSPI | TOUCH | ADC | PWM | QDEC | GPIO
    requires_adc: bool = False
    optional_for_4wire_spi: bool = False


@dataclass(frozen=True)
class RemapEntry:
    net: str
    domain: str
    source_gpio: str
    target_pin: str
    status: str  # MAPPED | SHARED_BUS | DROPPED | DEDICATED
    note: str = ""


@dataclass
class MigrationPlan:
    source_mcu: str
    target_mcu: str
    target_display_name: str
    target_zephyr_board: str
    feasibility: str  # DROP_IN_COMPATIBLE | COMPATIBLE_WITH_BUS_SHARING | BLOCKED
    total_signals: int
    mapped_count: int
    remaps: List[RemapEntry] = field(default_factory=list)
    hardware_deltas: List[str] = field(default_factory=list)
    zephyr_deltas: List[str] = field(default_factory=list)


def _classify_signal(net: str, gpio: int) -> SignalRequirement:
    u = net.upper()
    if u in ("USB_DP", "USB_DM"):
        return SignalRequirement(net, gpio, "USB")
    if u in ("UART0_TX", "UART0_RX"):
        return SignalRequirement(net, gpio, "UART")
    if u in ("I2C_SDA", "I2C_SCL"):
        return SignalRequirement(net, gpio, "I2C")
    if u.startswith("FLASH_"):
        return SignalRequirement(net, gpio, "FLASH_SPI")
    if u in ("LCD_D2", "LCD_D3"):
        return SignalRequirement(net, gpio, "DISPLAY_QSPI", optional_for_4wire_spi=True)
    if u.startswith("LCD_"):
        return SignalRequirement(net, gpio, "DISPLAY_QSPI")
    if u.startswith("TP_"):
        return SignalRequirement(net, gpio, "TOUCH")
    if "ADC" in u or "LIGHT" in u:
        return SignalRequirement(net, gpio, "ADC", requires_adc=True)
    if "BUZZER" in u:
        return SignalRequirement(net, gpio, "PWM")
    if u.startswith("I2S_") or u == "AMP_CTRL":
        return SignalRequirement(net, gpio, "I2S_AUDIO")
    if "IOEXP" in u:
        return SignalRequirement(net, gpio, "IOEXP")
    if u.startswith("ENC_"):
        return SignalRequirement(net, gpio, "QDEC")
    return SignalRequirement(net, gpio, "GPIO")


def plan_migration(model: NetlistModel, target_mcu_id: str, source_mcu_id: str = "esp32s3") -> MigrationPlan:
    """Solve pin remapping & identify hardware/Zephyr deltas when migrating to another Wi-Fi MCU."""
    if target_mcu_id not in MCU_PROFILES:
        raise ValueError(f"Unknown target MCU: {target_mcu_id}. Available: {sorted(MCU_PROFILES)}")
    target: McuProfile = MCU_PROFILES[target_mcu_id]
    gpio_map = model.mcu_gpio_map()

    reqs: List[SignalRequirement] = []
    for g, (net, _pname) in sorted(gpio_map.items()):
        if not net or net in ("GND", "3V3", "VBUS_5V", "ESP_EN"):
            continue
        reqs.append(_classify_signal(net, g))

    used: set[int] = set(target.psram_reserved_gpios)
    # Keep strapping pins last (only allocate if no non-strapping GPIO remains)
    preferred_pool = [g for g in target.usable_gpios if g not in used and g not in target.strapping_gpios]
    fallback_pool = [g for g in target.usable_gpios if g not in used and g in target.strapping_gpios]

    def take_specific(g: Optional[int]) -> Optional[int]:
        if g is None or g in used:
            return None
        used.add(g)
        if g in preferred_pool:
            preferred_pool.remove(g)
        if g in fallback_pool:
            fallback_pool.remove(g)
        return g

    def take_any(adc_only: bool = False) -> Optional[int]:
        if adc_only:
            for pool in (preferred_pool, fallback_pool):
                for g in pool:
                    if g in target.adc1_gpios and g not in target.adc2_wifi_conflict_gpios:
                        pool.remove(g)
                        used.add(g)
                        return g
            return None
        for pool in (preferred_pool, fallback_pool):
            for g in pool:
                if g not in target.adc1_gpios:
                    pool.remove(g)
                    used.add(g)
                    return g
        for pool in (preferred_pool, fallback_pool):
            if pool:
                g = pool.pop(0)
                used.add(g)
                return g
        return None

    remaps: List[RemapEntry] = []
    hw_deltas: List[str] = []
    zephyr_deltas: List[str] = []
    spi_shared = target.gp_spi_controllers < 2
    qspi_dropped = not target.has_qspi_display

    if spi_shared:
        hw_deltas.append(
            f"目标芯片 {target.display_name} 仅提供 {target.gp_spi_controllers} 路通用 SPI：W25Q64 与屏幕需共用 SPI2（共享 SCK/MOSI/MISO + 独立双 CS）。"
        )
        zephyr_deltas.append("将 &spi3 合并至 &spi2，并在 &spi2 的 cs-gpios 中为 W25Q64 (@0) 与屏幕 (@1) 分配双片选。")
    if qspi_dropped:
        hw_deltas.append(
            f"目标芯片不支持硬件 QSPI 屏显：J2 的 LCD_D2 / LCD_D3 悬空，屏幕降级为 4 线 SPI 模式（兼容 ST7789 / ST77916 4-wire SPI）。"
        )
        zephyr_deltas.append("显示驱动切换为 4-wire MIPI-DBI SPI，刷新帧率较 QSPI 降低约 3-4 倍，建议开启 LVGL 局部刷新。")
    if target.psram_mb == 0:
        hw_deltas.append("目标芯片无 8MB Octal PSRAM，需依赖片内 512KB SRAM 分块渲染（Double Partial Buffer）。")
        zephyr_deltas.append("Kconfig 中关闭 CONFIG_ESP_SPIRAM，配置 CONFIG_LV_Z_VDB_SIZE=10（约 20-30KB 渲染缓冲）。")
    if target.vendor != "Espressif":
        zephyr_deltas.append(
            f"得益于 Zephyr 统一设备模型，上层应用代码（SHT30/SPI-NOR/EC11/LVGL/Wi-Fi Socket）零修改，仅切换 board={target.zephyr_board_base} 与对应 pinctrl/overlay。"
        )

    # First reserve fixed pins (USB, UART0, ADC)
    fixed_assignments: Dict[str, RemapEntry] = {}
    for r in reqs:
        if r.net == "USB_DM":
            if target.usb_dm_gpio is not None:
                g = take_specific(target.usb_dm_gpio)
                fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", f"GPIO{g}", "MAPPED", "Native USB D-")
            else:
                fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", "USB_DM (专用脚)", "DEDICATED", "独立原生 USB 物理引脚，节省 GPIO")
        elif r.net == "USB_DP":
            if target.usb_dp_gpio is not None:
                g = take_specific(target.usb_dp_gpio)
                fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", f"GPIO{g}", "MAPPED", "Native USB D+")
            else:
                fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", "USB_DP (专用脚)", "DEDICATED", "独立原生 USB 物理引脚，节省 GPIO")
        elif r.net == "UART0_TX":
            g = take_specific(target.uart0_tx_gpio)
            fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", f"GPIO{g}", "MAPPED", "UART0 TX")
        elif r.net == "UART0_RX":
            g = take_specific(target.uart0_rx_gpio)
            fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", f"GPIO{g}", "MAPPED", "UART0 RX")

    # Allocate ADC first so Wi-Fi-safe ADC pins aren't stolen by plain GPIOs
    for r in reqs:
        if r.requires_adc and r.net not in fixed_assignments:
            g = take_any(adc_only=True)
            if g is not None:
                fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", f"GPIO{g}", "MAPPED", "Wi-Fi 安全 ADC 通道")
            else:
                fixed_assignments[r.net] = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", "UNMAPPED", "DROPPED", "无可用安全 ADC 引脚")

    # Allocate remaining signals
    shared_spi_pins: Dict[str, str] = {}
    for r in reqs:
        if r.net in fixed_assignments:
            remaps.append(fixed_assignments[r.net])
            continue
        if qspi_dropped and r.optional_for_4wire_spi:
            remaps.append(RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", "NC (4-wire SPI 模式省略)", "DROPPED", "降级 4 线 SPI，释放引脚"))
            continue
        if spi_shared and r.net in ("LCD_SCK", "LCD_D0"):
            partner = "FLASH_SCK" if r.net == "LCD_SCK" else "FLASH_MOSI"
            partner_pin = shared_spi_pins.get(partner, "复用 SPI2 总线")
            remaps.append(RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", f"复用 {partner} ({partner_pin})", "SHARED_BUS", "单 SPI 控制器共用 SCK/MOSI"))
            continue
        g = take_any(adc_only=False)
        if g is not None:
            note = "复用 SPI2 时钟/数据" if (spi_shared and r.net in ("FLASH_SCK", "FLASH_MOSI")) else ""
            if g in target.strapping_gpios:
                note = (note + "; " if note else "") + "位于目标芯片 Strapping 脚（需核验上下拉）"
            entry = RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", f"GPIO{g}", "MAPPED", note)
            remaps.append(entry)
            if r.net in ("FLASH_SCK", "FLASH_MOSI"):
                shared_spi_pins[r.net] = f"GPIO{g}"
        else:
            remaps.append(RemapEntry(r.net, r.domain, f"GPIO{r.source_gpio}", "UNMAPPED", "DROPPED", "目标芯片 GPIO 总数不足"))

    mapped_ok = sum(1 for x in remaps if x.status in ("MAPPED", "SHARED_BUS", "DEDICATED"))
    hard_dropped = [x for x in remaps if x.status == "DROPPED" and not (qspi_dropped and x.net in ("LCD_D2", "LCD_D3"))]

    if hard_dropped:
        deficit = len(hard_dropped)
        if deficit <= 4 and any(r.domain == "I2C" for r in reqs):
            feasibility = "NEEDS_IO_MITIGATION"
            hw_deltas.append(
                f"引脚数量缺口 {deficit} 路（需 {len(reqs) - (2 if qspi_dropped else 0) - (2 if spi_shared else 0)} 路 GPIO，目标仅 {len(target.usable_gpios)} 路）："
                f"方案 A（零增量成本）利用原生 USB-Serial 替代 UART0 排针释放 2 路 GPIO 或将 LCD_PWR_EN 常通释放 1 路；"
                f"方案 B（全功能保留）在现有 I2C0 总线挂载 1 颗低成本 IO 扩展芯片（如 TCA9534 / XL9555）托管慢速控制脚。"
            )
            zephyr_deltas.append("若选方案 A：关闭 uart0 排针或移除 lcd-power-regulator；若选方案 B：在 &i2c0 下新增 ti,tca9534 节点即可无缝复用原 GPIO 语义。")
        else:
            feasibility = "BLOCKED"
    elif spi_shared or qspi_dropped or target.psram_mb == 0:
        feasibility = "COMPATIBLE_WITH_BUS_SHARING"
    else:
        feasibility = "DROP_IN_COMPATIBLE"

    return MigrationPlan(
        source_mcu=source_mcu_id,
        target_mcu=target_mcu_id,
        target_display_name=target.display_name,
        target_zephyr_board=target.zephyr_board_base,
        feasibility=feasibility,
        total_signals=len(reqs),
        mapped_count=mapped_ok,
        remaps=remaps,
        hardware_deltas=hw_deltas or [f"无需裁剪外设或合并总线，所有 {len(reqs)} 路信号与 QSPI/PSRAM 能力 1:1 平移。"],
        zephyr_deltas=zephyr_deltas or ["直接切换 Zephyr Board Overlay 即可编译运行。"],
    )


def render_migration_markdown(plans: List[MigrationPlan]) -> str:
    """Render a multi-MCU cross-migration comparison report in Markdown."""
    lines = [
        "# 跨 Wi-Fi MCU 硬件换芯迁移分析报告（自动生成）",
        "",
        "> 本文档由 `jlc-zephyr migrate` 直接解析实测原理图网表 `hardware/deskpulse-esp32s3/exports/deskpulse.enet` 自动生成，评估将 DeskPulse ESP32-S3 迁移至其他 Zephyr 主线 Wi-Fi 平台的引脚映射、总线调整与软件改动。",
        "",
        "## 1. 跨平台可行性总览",
        "",
        "| 目标平台 | 架构 / 无线规格 | Zephyr 基准板 | 信号覆盖 | 迁移结论 | 核心改动摘要 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    label_map = {
        "DROP_IN_COMPATIBLE": "✅ 1:1 完整平移",
        "COMPATIBLE_WITH_BUS_SHARING": "⚠️ 轻微裁剪/复用可迁移",
        "NEEDS_IO_MITIGATION": "🟡 需 1-2 脚裁剪或 I2C 扩展",
        "BLOCKED": "❌ 存在硬阻断",
    }
    for p in plans:
        prof = MCU_PROFILES[p.target_mcu]
        lines.append(
            f"| **{prof.display_name}** | {prof.arch} / {prof.wifi_standard} | `{p.target_zephyr_board}` | "
            f"`{p.mapped_count}/{p.total_signals}` | {label_map[p.feasibility]} | {p.hardware_deltas[0]} |"
        )

    for p in plans:
        prof = MCU_PROFILES[p.target_mcu]
        lines.extend([
            "",
            f"## 2.{plans.index(p) + 1} 迁移方案：ESP32-S3 → {prof.display_name}",
            "",
            f"- **目标芯片**：{prof.display_name}（{prof.vendor}，{prof.arch}）",
            f"- **无线与存储**：{prof.wifi_standard} + {prof.ble_standard}，Flash {prof.flash_mb}MB / RAM {prof.ram_kb}KB / PSRAM {prof.psram_mb}MB",
            f"- **迁移评级**：{label_map[p.feasibility]}（映射 `{p.mapped_count}/{p.total_signals}` 路信号）",
            "",
            "### 硬件与原理图改动清单",
        ])
        for d in p.hardware_deltas:
            lines.append(f"- {d}")
        lines.append("")
        lines.append("### Zephyr RTOS 软件与设备树改动清单")
        for d in p.zephyr_deltas:
            lines.append(f"- {d}")
        lines.extend([
            "",
            "### 自动求解引脚重映射表",
            "",
            "| 原理图网络 | 功能域 | 原 ESP32-S3 引脚 | 目标映射引脚 | 状态 | 说明 |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for r in p.remaps:
            lines.append(f"| `{r.net}` | `{r.domain}` | `{r.source_gpio}` | `{r.target_pin}` | `{r.status}` | {r.note} |")

    return "\n".join(lines) + "\n"


def _gpio_num_from_label(pin_str: str) -> Optional[int]:
    if pin_str.startswith("GPIO") and pin_str[4:].isdigit():
        return int(pin_str[4:])
    return None


def render_target_overlay(plan: MigrationPlan) -> str:
    """Programmatically synthesize a Zephyr .overlay directly from solved MigrationPlan remaps."""
    pin_by_net: Dict[str, Optional[int]] = {
        r.net: _gpio_num_from_label(r.target_pin) for r in plan.remaps
    }
    prof = MCU_PROFILES[plan.target_mcu]

    def g(net: str, fallback: int = 0) -> int:
        val = pin_by_net.get(net)
        return val if val is not None else fallback

    if plan.target_mcu == "rw612":
        gpio_ctrl, i2c_node, spi_node = "hsgpio0", "flexcomm2", "flexcomm1"
    elif plan.target_mcu == "nrf5340_nrf7002":
        gpio_ctrl, i2c_node, spi_node = "gpio0", "i2c1", "spi4"
    else:
        gpio_ctrl, i2c_node, spi_node = "gpio0", "i2c0", "spi2"

    def bank_pin(num: int) -> str:
        if plan.target_mcu == "nrf5340_nrf7002" and num >= 32:
            return f"&gpio1 {num - 32}"
        return f"&{gpio_ctrl} {num}"

    cs_lines = f"\tcs-gpios = <{bank_pin(g('FLASH_CS'))} GPIO_ACTIVE_LOW>;"
    if prof.gp_spi_controllers < 2:
        cs_lines = (
            f"\tcs-gpios = <{bank_pin(g('FLASH_CS'))} GPIO_ACTIVE_LOW>,\n"
            f"\t\t   <{bank_pin(g('LCD_CS'))} GPIO_ACTIVE_LOW>;"
        )

    deltas_comment = "\n".join(f" *   - {d}" for d in plan.hardware_deltas)
    return f"""/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * AUTO-SYNTHESIZED BY jlc-zephyr migrate FROM REAL SCHEMATIC NETLIST
 * Migration: {plan.source_mcu} -> {prof.display_name} ({plan.target_zephyr_board})
 * Feasibility: {plan.feasibility} ({plan.mapped_count}/{plan.total_signals} signals)
 * Key Deltas:
{deltas_comment}
 */

#include <zephyr/dt-bindings/input/input-event-codes.h>

/ {{
\taliases {{
\t\tambient-temp0 = &sht30;
\t\tqdec0 = &ec11_encoder;
\t\tspi-flash0 = &w25q64;
\t}};

\tlcd_power_reg: lcd-power-regulator {{
\t\tcompatible = "regulator-fixed";
\t\tregulator-name = "lcd_3v3_1v8_rail";
\t\tenable-gpios = <{bank_pin(g("LCD_PWR_EN"))} GPIO_ACTIVE_LOW>;
\t\tstartup-delay-us = <5000>;
\t\tregulator-boot-on;
\t}};

\tec11_encoder: qdec {{
\t\tcompatible = "gpio-qdec";
\t\tgpios = <{bank_pin(g("ENC_A"))} (GPIO_PULL_UP | GPIO_ACTIVE_LOW)>,
\t\t\t<{bank_pin(g("ENC_B"))} (GPIO_PULL_UP | GPIO_ACTIVE_LOW)>;
\t\tsteps-per-period = <4>;
\t\tzephyr,axis = <INPUT_REL_WHEEL>;
\t\tsample-time-us = <2000>;
\t\tidle-timeout-ms = <200>;
\t}};
}};

&{i2c_node} {{
\tstatus = "okay";

\tsht30: sht3xd@44 {{
\t\tcompatible = "sensirion,sht3xd";
\t\treg = <0x44>;
\t}};

\ttouch_cst816: cst816s@15 {{
\t\tcompatible = "hynitron,cst816s";
\t\treg = <0x15>;
\t\tirq-gpios = <{bank_pin(g("TP_INT"))} (GPIO_PULL_UP | GPIO_ACTIVE_LOW)>;
\t\trst-gpios = <{bank_pin(g("TP_RST"))} GPIO_ACTIVE_LOW>;
\t}};
}};

&{spi_node} {{
\tstatus = "okay";
{cs_lines}

\tw25q64: w25q64jv@0 {{
\t\tcompatible = "jedec,spi-nor";
\t\treg = <0>;
\t\tspi-max-frequency = <40000000>;
\t\tsize = <0x4000000>;
\t\tjedec-id = [ef 40 17];
\t}};
}};
"""

