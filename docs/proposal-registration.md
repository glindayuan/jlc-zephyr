# 嘉立创EDA「AI驱动硬件开发—工具生态热身赛」报名立项资料

> 适用范围：仅纳入 **48 天内（截止 2027-02-12）高把握度、可 100% 确定性验收** 的核心能力；进阶功能（如 Renode 虚拟运行仿真、更多国产芯片）留作开发过程中的超额加分项，避免立项过承诺导致评审扣分。

---

## 一、报名弹窗逐项填写内容（可直接复制）

### 1. 赛道选择
- **AI Agent 赛道（Agent / Skill / Workflow）**

### 2. 项目名称（3 个备选，推荐第 1 个）
1. **推荐**：`ChipShift：面向嘉立创EDA与Zephyr的MCU换芯全链路闭环Agent`
2. 备选：`Pin2Code-MCU：嘉立创EDA与Zephyr软硬联动换芯改版Agent`
3. 备选：`MCU-Shift：基于嘉立创EDA CLI与Zephyr的跨芯片软硬迁移Agent`

### 3. 项目目标简述（严格对齐官方 4 段框架，约 1900 字符，留足 2000 字上限及换行余量）

```text
1. 场景与痛点：
面向嵌入式研发中的芯片停产替换、国产化替代及跨架构升级等 MCU 换芯环节，解决四类高发痛点：
（1）评估盲区：易遗漏外设数量不足、供电电流缺口（如低电流 LDO 换装 Wi-Fi 模组掉电）、最小系统差异（VCAP 电容、Strapping 启动脚、晶振与下载口变化）及 5V 容忍电平隐患；
（2）大偏移配脚难：跨系列或跨封装（如 LQFP48 换 QFN48 或模组）时引脚排布全变，人工配脚易引发复用（AF）冲突、误占调试/Flash 脚，并在 PCB 上造成大量飞线交叉；
（3）软硬割裂：原理图改脚或换主控后，固件引脚与驱动配置依赖人工对齐，换厂商更需重写大量私有 HAL 胶水代码；
（4）缺乏闭环验证：现有工具多停留在建议或不可编译代码，未实质读写 .eprj3，缺少 EDA 校验与真编译闭环。

2. 核心功能：
采用“确定性约束内核 + Zephyr RTOS 统一软件抽象 + AI Agent 编排”架构，交付集 Skill、CLI 与多模型评测于一体的换芯工具（核心差异：以官方引脚库与真编译器兜底，消灭引脚幻觉并打通软硬双向闭环）：
（1）旧板建模与可行性审计：解析原 .eprj3 网表、立创料号与 PCB 外设坐标，分离旧最小系统与业务外设生成需求 IR；结合目标 MCU 能力库与供电核查，输出可行性报告与电源/外围差异清单；
（2）PCB 方位感知约束配脚：解析 Zephyr 官方 pinctrl/SoC 数据构建引脚复用库，在 0 复用冲突、0 启动/Flash 禁区误占、0 电压域违规硬约束下，结合 PCB 外设坐标极小化飞线交叉数与总线长，求解最优新 PinMap；
（3）最小系统适配与原理图/PCB 改版：用参数化最小系统模板与立创基础库替换 MCU、补齐供电/去耦/复位/启动/下载外围并以 NetLabel 重连，同步 PCB 并量化对比飞线交叉、封装碰撞与原生 DRC；
（4）Zephyr 零改业务迁移与真编译：自动生成 app.overlay 与 prj.conf，保持业务代码（main.c）0 改动，调用 dtc 与 west build 交叉编译并迭代修错至 0 Error，输出 ROM/RAM 对比与 ECO 报告。

3. EDA 接入方案：
深度接入嘉立创 EDA 专业版内置 CLI（lceda-pro）及本地 .eprj3：
（1）读与查：经 lceda-pro open/invoke 读取工程树、网表、立创器件属性（lib_Device）及 PCB 焊盘/外框坐标，运行时通过 doc api / doc format 校准接口；
（2）改与存：改版前自动快照备份，经 SCH_SourcePrimitiveComponent / Wire / Pin 等 Source API 写入器件替换与重连，严格等待 waitForPersistReady 与 waitForAllDocsConsistent 双屏障落盘；
（3）验与出：执行 format validate、网表等价 Diff、PCB importChanges、PCB_Drc.checkDetailed 及 BOM/Gerber 导出；通过统一适配层横向实测多家全球模型厂商。

4. 预期交付与验证：
（1）交付形态：赛事期间新建并持续 Commit 的 GitHub 公开仓库（含 #嘉立创EDA AI生态热身赛 话题），含标准 SKILL.md、Python/CLI 内核、Zephyr 引脚库提取脚本、多模型评测脚本、精简 Docker 编译环境、中文文档、验收表与演示视频；
（2）3 个可复现真实 .eprj3 案例（同一套传感与控制板，含 UART、I2C 传感、SPI Flash、PWM 及 LED/按键）：
  - 案例一（同厂跨封装）：STM32F103C8T6（LQFP48）→ STM32F401CCU6（QFN48），验证大偏移配脚、VCAP 自动补齐、PCB 飞线交叉下降与 Zephyr 编译 0 Error；
  - 案例二（国产 RISC-V 替代）：STM32F103C8T6（ARM）→ 沁恒 CH32V203C8T6（国产 RISC-V），验证国产替代差异审计、增量 ECO 与业务代码 0 改动跨架构编译；
  - 案例三（无线模组升级）：STM32F103C8T6（ARM）→ 乐鑫 ESP32-C3 模组（RISC-V），验证 LDO 电流预警与电源升级、最小系统重构、GPIO Matrix 避让禁区最优配脚及跨架构编译通过。
```

### 4. 计划接入的全球模型厂商（10 家）
1. `OpenAI`
2. `Anthropic`
3. `Google`
4. `DeepSeek`
5. `阿里云通义千问（Qwen）`
6. `智谱 AI（GLM）`
7. `月之暗面（Kimi）`
8. `MiniMax`
9. `字节跳动（Doubao）`
10. `xAI`

---

## 二、立项边界与风险自检（为什么这份立项把握极高）

| 检查维度 | 我们的设计 | 把握度 |
| --- | --- | --- |
| **硬件复杂度边界** | 不碰射频微带/高速 DDR/复杂模拟仿真；ESP32-C3 采用立创现成集成天线模组；PCB 侧聚焦封装避让、飞线交叉量化对比与原生 DRC，不虚标“全自动完美多层布线” | ★★★★★（极稳） |
| **EDA CLI 接入** | 已在本机实测跑通 `lceda-pro` v4.1.140（国内版）全链路：立创系统库检索、Source API 绘图、双屏障等待、`importChanges`、`PCB_Drc.checkDetailed`、`format validate`、Gerber/BOM 导出 | ★★★★★（已验证） |
| **软件编译闭环** | 全部目标芯片（STM32F103/F401、沁恒 CH32V203、乐鑫 ESP32-C3）均为 Zephyr 主线原生支持（已核实 GPIO/UART/I2C/SPI/PWM 与 pinctrl 驱动齐全）；提供轻量 `dtc` 快速验证 + 精简 Docker `west build` 真编译 | ★★★★★（可控） |
| **不予立项 6 条红线** | 真实新建仓库 + 连续 Commit + 实质读写 `.eprj3` + 独创“方位感知 CSP + 最小系统供电审计 + Zephyr 零改业务真编译”闭环，零雷同、零换壳 | ★★★★★（全避开） |
| **超额加分储备** | 若主线提前完成，可无缝追加 **Renode 虚拟上电行为仿真** 或 **第 4 颗国产芯片** 作为惊喜加分项，只超预期不欠账 | 加分预留 |

---

## 三、48 天极简稳健推进节奏（2026-12-26 → 2027-02-12，兼顾上班 WLB）

- **第 1 周（12/26–01/02）**：提交立项 + 新建 GitHub 公开仓库 + 跑通「`lceda-pro` 读取 `.eprj3` → 生成 `Hardware IR`」+ 搭建最小 Zephyr Docker 编译环境。
- **第 2 周（01/03–01/09）**：完成 Zephyr 官方 `pinctrl/soc` 解析器（STM32F103/F401、CH32V203、ESP32-C3）+ 供电/最小系统审计规则 + PCB 方位感知 CSP 求解器。
- **第 3 周（01/10–01/16）**：完成 `.eprj3` 原理图自动重构引擎（备份/Source API 改件重连/双屏障/`format validate`/网表 Diff）+ PCB 同步与飞线交叉量化脚本。
- **第 4 周（01/17–01/23）**：完成 Zephyr `app.overlay` + `prj.conf` 确定性生成器 + `west build` 自动编译修复闭环 + ROM/RAM/ECO 报告生成。
- **第 5 周（01/24–01/30）**：构造并跑通全部 **3 个标杆 `.eprj3` 工程案例** + 封装为标准 `SKILL.md` / CLI 工作流。
- **第 6 周（01/31–02/06）**：用同一套自动化评测脚本横向跑通 **8–10 家全球模型厂商**，留存完整可复现日志与评分对比表。
- **第 7 周（02/07–02/12）**：录制清晰的操作演示视频、打磨中文 README + 目标验收表（含 `#嘉立创EDA AI生态热身赛`），在干净环境复测全部命令并正式提交。
