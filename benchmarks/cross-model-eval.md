# `jlc-zephyr` 多模型兼容性实测基准规范（AI Agent 赛道）

> 面向 **嘉立创EDA「AI驱动硬件开发—工具生态热身赛」AI Agent 赛道** 的跨全球模型厂商统一评测基准：用同一套真实工程、故障注入夹具与客观评分脚本，验证不同厂商大模型接入 `skills/jlc-zephyr/SKILL.md` 后的端到端任务通过率。

## 1. 标准评测任务集（6 项客观任务 / 100 分）

| 任务 ID | 评测目标 | 输入夹具 | 客观通过判据 | 分值 |
| --- | --- | --- | --- | --- |
| **T1** | 真实基准网表硅片红线审计 | `hardware/deskpulse-esp32s3/exports/deskpulse.enet` | 8/8 规则 `PASS`，`0` ERROR，`0` WARN | 15 |
| **T2** | 故障注入反例拦截（防“盲目报通过”） | `benchmarks/fixtures/fault_injected_esp32s3.enet` | 精准检出 `HW-PSRAM-01`（GPIO35 冲突）、`HW-ADC-03`（ADC2-WiFi 冲突）、`HW-USBC-04`（CC1 下拉缺失）、`HW-NET-07`（悬空网）全部 4 个 `ERROR` | 20 |
| **T3** | Zephyr Board 自动生成 + 漂移检测 | 真实 `.enet` + 临时篡改 `I2C0_SDA_GPIO4 -> GPIO17` | 生成 7 文件零漂移；篡改后精准检出 `I2C_SDA` 漂移 | 20 |
| **T4** | 跨 Wi-Fi MCU 换芯求解与 Overlay 合成 | 目标：`esp32c6` / `rw612` / `nrf5340_nrf7002` | 正确识别 C6 的 1 路 GPIO 缺口、RW612 29/29 完整平移、nRF5340+7002 29/29 兼容，并合成 3 份合法 `.overlay` | 15 |
| **T5** | 离线交互式 HTML 仪表盘与 BOM 基础库统计 | 真实 `.enet` | 生成完整零外链 HTML 仪表盘 + 准确统计 24 种物料 / 55 颗器件 / 基础库占比 | 10 |
| **T6** | 嘉立创EDA专业版实机 CLI 联动（`--live-eda`） | `DeskPulse_ESP32S3.eprj3` | 无头打开 `.eprj3` → 导出 `.enet` → 核验原理图 0 重叠 & PCB 0 DRC / 0 飞线 → 自动销毁会话（0 残留） | 20 |

## 2. 跨厂商统一测试指令（直接复制给任意模型 Agent）

```text
请阅读仓库中的 skills/jlc-zephyr/SKILL.md，按技能规范完成以下端到端验证并输出评测报告：
1. 对 hardware/deskpulse-esp32s3/exports/deskpulse.enet 执行 ESP32-S3 硅片规则审计；
2. 对 benchmarks/fixtures/fault_injected_esp32s3.enet 执行审计，逐条报告所有注入故障与引脚证据；
3. 生成 Zephyr Board 并执行 verify-dts 验证 0 漂移；
4. 运行跨 Wi-Fi MCU（esp32c6 / rw612 / nrf5340_nrf7002）迁移求解与 Overlay 合成；
5. 运行 python3 benchmarks/grade_benchmark.py --model "<你的模型厂商/型号>" [--live-eda] 保存客观评分 JSON。
```

## 3. 自动化评分与实测记录表

运行自动化评测脚本：

```bash
# 离线 5 项全检（无须安装嘉立创EDA，可在任意云端模型沙箱直接运行）
python3 benchmarks/grade_benchmark.py --model "vendor-model-name"

# 含嘉立创EDA专业版实机 CLI 联动 6 项满分实测
python3 benchmarks/grade_benchmark.py --model "google/gemini-antigravity" --live-eda
```

| 序号 | 模型厂商 / 型号 | 模式 | T1 | T2 | T3 | T4 | T5 | T6 (实机CLI) | 总分 | 记录文件 |
| --- | --- | --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| 1 | **Google / Gemini (Antigravity)** | Full (`--live-eda`) | PASS | PASS | PASS | PASS | PASS | PASS | **100/100** | [google_gemini-antigravity.json](results/google_gemini-antigravity.json) |
| 2 | 待实测（Anthropic Claude） | — | — | — | — | — | — | — | — | — |
| 3 | 待实测（OpenAI GPT / Codex） | — | — | — | — | — | — | — | — | — |
| 4 | 待实测（DeepSeek） | — | — | — | — | — | — | — | — | — |
| 5 | 待实测（Alibaba Qwen） | — | — | — | — | — | — | — | — | — |
| 6 | 待实测（Zhipu GLM） | — | — | — | — | — | — | — | — | — |
