# DeskPulse ESP32-S3 v1.0 硬件工程与打板资料

本目录包含 **嘉立创EDA专业版（v4.1.140）** 完整源工程、一键打板/SMT 生产资料、官方网表审查报告与 Gerber 逐层渲染验收图。

## 目录说明

- `project/` — 嘉立创EDA专业版文件夹工程（打开 `DeskPulse_ESP32S3.eprj3` 即可直接查看原理图与双层 PCB）
- `manufacturing/` — 嘉立创一键打板与 SMT 生产包：
  - `DeskPulse_ESP32S3_Gerber.zip` — 公制 4:6 精度 Gerber + 钻孔文件（可直接上传嘉立创打板）
  - `DeskPulse_ESP32S3_BOM.csv` / `.xlsx` — 贴片 BOM（24 种物料 / 55 颗器件，全部立创商城实测料号）
  - `DeskPulse_ESP32S3_CPL.csv` / `.xlsx` — 毫米制 SMT 坐标文件（Pick & Place）
  - `DeskPulse_ESP32S3_PCB.pdf` — 多页 2D PCB 工程图纸
  - `DeskPulse_ESP32S3_3D.step.zip` — 3D 装配体模型（可用于外壳结构设计）
- `exports/` — 原理图网表 `deskpulse.enet`（供 `jlc-zephyr` CLI 自动解析）与原理图 BOM
- `previews/` — 高清原理图（PNG/SVG）、PCB 布局/布线图与 Gerber 逐层渲染图（`GTL`/`GBL`/`GTO`/`GBO`/`GKO`）
- `review/` — `easyeda-schematic-review` 官方 55 条规则离线审查报告 HTML

## 嘉立创打板建议参数

| 参数 | 推荐设置 |
| --- | --- |
| 层数 / 尺寸 | 2 层，`60.0 × 45.0 mm`（四角 R2.0mm 圆角） |
| 板材 / 板厚 | FR-4 TG155，`1.6 mm` |
| 铜厚 | 外层 `1 oz` |
| 表面工艺 | 沉金（ENIG，推荐用于 `SHT30` DFN-8 与 `TYPE-C-31-M-12` 密脚）或无铅喷锡 |
| 阻焊颜色 | 亚光黑 / 嘉立创绿 / 哑光蓝均可（丝印白色） |
| 过孔处理 | 过孔盖油（标准 `0.3/0.6 mm` = `12/24 mil` 过孔，全板无盘中孔/树脂塞孔需求） |
| 特殊注意 | `U1` 顶部区域为 PCB 天线净空区，已设双面禁铺与 45° 倒角铜皮退让，打板无需额外开槽 |

## 质量验收记录

- **原理图审查**：`55` 颗器件、`43` 个网络、`0` 重叠、`0` 单端悬空网、`0` 格式校验错误、`easyeda-schematic-review` **0 P0 / 0 P1**。
- **PCB DRC 与飞线**：嘉立创EDA原生 `PCB_Drc.checkDetailed()` **8 大类全 0 错误（`state: passed`, `totalCount: 0`）**，`getRatlines()` **0 飞线**。
- **硬件电气规则审计（`jlc-zephyr audit`）**：8/8 项全通过（Octal PSRAM 保留脚 NC、Strapping 安全、ADC1 避开 Wi-Fi ADC2、USB-C 双 5.1k CC、I2C 上拉、蜂鸣器续流、全轨去耦）。
