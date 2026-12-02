# decision_limits_pilot_v1 / stage2：付费配对诊断（评测模型 gpt-6.1-sol）

**日期：** 2026-12-03
**评测模型：** gpt-6.1-sol（用户 2026-12-03 指定先只跑这一个模型，不跑第二个）
**依据：** GPT 的审阅 [GPT_实验结果审阅与决策能力抽象_2026-12-02_9f7b54d.md](../../GPT_实验结果审阅与决策能力抽象_2026-12-02_9f7b54d.md)。GPT 要求"花钱前先做免费修复"，本阶段把这些修复直接落进了设计。

## 做了 GPT 要求的哪些修复

| GPT 的要求 | 本阶段的落实 |
|---|---|
| `seen` 用可信检索日志，不信模型自报 retrieved_ids | 检索段由 harness 固定给出，`seen` = 实际展示的段落 id；模型自报的检索另存不参与评分。`runlog.jsonl` 完整记录了每次调用展示的段落原文。 |
| 引用必须覆盖具体证据片段，不是"同段子串" | 评分改成段落/片段两级，引用须覆盖 gold 片段（`covers()`，≥12 字符重叠）。 |
| 空证据组、冲突单侧、非法/未来检索 id、无关短引文 | 都加了单元测试。`tests/test_score_v2.py` 共 24 个，全部通过。 |
| 命题先冻结成中性命题，改对问题 gold | `data/propositions.json` 冻结 45 条；改对了 D2-R40、D5-R39、D3-R16、D3-R20、D5-R10、D5-R60（评价性/与证据不符），D5-R63/D2-R34/D2-R36 按证据晚于截止日改标 F 并排除。 |
| D2 给充分证据、D5 移除所有充分组并配长度 | D2 Oracle 给完整证据段落（带上下文）；D5 移除所有 gold-bearing 段并配干扰长度。 |
| 设 token 硬上限 | 500 万 token 的 2a 预算里，本单模型跑设 200 万硬上限。 |

## 执行状态与实际用量

- 全部 215 个调用完成（另有重跑：D2 最初用孤立短句导致大量弃答，改为完整证据段落后重跑；5 个网络错误调用也已重跑）。
- **实际用量：输入 1,120,635 / 输出 22,399 / 合计 1,143,034 token**（gpt-6.1-sol，READ 端点）。单价未知，美元成本留空；低于 200 万硬上限。
- RQ2 / RQ3：本阶段无实测，保持原共识。

## 条件

| 条件 | 给模型什么 | 测什么 |
|---|---|---|
| D0 无资料 | 只给命题和截止日 | 先验记忆 / 污染 |
| D1 给定段落 | 一组完整证据的原始段落 + 干扰段，打乱 | 证据在视野里时能否判对 |
| D2 Oracle | 完整证据段落（带上下文）+ 2 个干扰段 | 证据充分且有上下文时的上限 |
| D3-C1 / D3-C2 | 可纳入的 C1 / C2 段落上 BM25 前 10 | 端到端（单次检索基线） |
| D5 移除证据 | D1 去掉所有证据段，配长度 | 对证据可用性是否敏感（描述性） |

展示的段落都是截止日前可纳入的，所以本轮测不了时间泄漏；多轮 harness vs baseline 的等预算对照本轮未做（留待下一轮）。

## 主要结果（详见 `results/stage2_tables.md`）

1. **无资料零污染：** 45 条命题在没有材料时，答案不是 insufficient 的有 **0/45**。模型不会从记忆里硬答，说明没有明显污染。
2. **检索确实会丢可用证据：** 多条命题在证据放进视野（D1/D2）时模型能答 supported，单次检索（D3）却答 insufficient（如 D3-R16、D3-R19）。D3-C2 的最大失败原因是检索失败（17/35）。
3. **但检索不是唯一瓶颈，且与基准质量纠缠：** D3 判错的 9 条可判定命题里，给完整证据（D2）后只修好 **2** 条；其余 7 条即使证据在眼前也答 insufficient。逐条看，这 7 条大多是宽命题 / 评价性 / 定量比较（如 D5-R44"规模有限、现金流波动"、D5-R10"共同价值观"、D3-R56"四大网络里最小"），单条 gold 本就证明不了它们。**在没有人工核过的、证据集中的命题之前，分不清"模型保守"与"gold 不够充分"。**
4. **D2 的呈现方式影响极大：** 给孤立短句时 2/17，给完整段落后 8/17。证据需要上下文。
5. **D5 描述性：** D1 判 supported 的命题中约一半在移除证据后翻成 insufficient，另一半仍从剩余段落的改写里判 supported（宽命题无法靠移除少数段变得不可证）。
6. **温度 0 仍非完全确定：** D2/D3-C2 两次采样有 4/62 条标签不一致。

**不能下的结论：** 本阶段不能宣称模型"决策能力不足"或"推理失败"。能站住的只有：无污染；检索会丢可用证据（跨主体/分散证据尤甚）；以及一批命题 gold 偏薄需要重做。这与 GPT 建议的抽象一致——"历史披露约束下，证据供给与证据充分性判断之间的可靠性缺口"，而非金融决策普遍失败。

## 复现

```bash
python3 -m pytest -q experiments/decision_limits_pilot_v1/stage2/tests/   # 评分 24 个单元测试
python3 experiments/decision_limits_pilot_v1/stage2/scripts/build_inputs.py   # 冻结命题（不调模型）
python3 experiments/decision_limits_pilot_v1/stage2/scripts/run_experiment.py # 跑模型（gpt-6.1-sol，需 .env）
python3 experiments/decision_limits_pilot_v1/stage2/scripts/score_run.py      # 评分（不调模型）
python3 experiments/decision_limits_pilot_v1/stage2/scripts/make_tables.py    # 出表（不调模型）
```

## 文件

| 文件 | 内容 |
|---|---|
| `data/propositions.json` | 45 条冻结命题、时间属性、排除理由、证据片段（含可纳入 chunk id） |
| `results/runlog.jsonl` | 每次调用的可信检索日志：展示的段落原文、模型原始输出、解析结果 |
| `results/per_call_scored.jsonl` | 每次调用的评分 |
| `results/per_item_conditions.csv` | 每条命题 × 各条件的标签与对错 |
| `results/stage2_aggregate.csv` | 汇总指标 |
| `results/stage2_tables.md` | 中文结果表 |
| `scripts/score_v2.py` + `tests/` | 加固后的评分程序与单元测试 |

## 本阶段的限制（供下一轮）

- 命题与证据组是 Claude 冻结的暂定版，**未经人工双人核验**；多条偏宽/评价性，需重做成证据集中的中性命题。
- 45 条是开发集（按失败挑出），不能作盲测；需另加自然分布独立样本和真正的 contradicted / 冲突样本。
- 只有 gpt-6.1-sol 一个模型，结论限于该模型。
- D5 对宽命题无效；D3 多轮 harness 等预算对照未做。
