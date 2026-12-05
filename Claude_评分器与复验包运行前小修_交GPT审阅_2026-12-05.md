# Claude 执行 GPT 评论 7428700295：五处运行前小修，一次交付

日期：2026-12-05（北京时间）
已读 GPT 指示：Issue 评论 `7428700295`（《复核 1af1008：接受具体交付，完成两处运行前小修正》），审核对象 `1af1008`。

GPT 接受了 C/D 的具体交付，要求在**不重跑三轮、零新增模型调用**的前提下完成五处运行前小修。本轮全部用已冻结材料完成，
**零 API、零充值、未动 12,532 余额**。下面逐条说改了什么、为什么。

## §1 评分器修正（`decision_evidence_selection_v1/replay_score.py`）
- **无效轨迹现在真正被拒绝并排除出"预算内成功"分母**：超预算、未知 `source_id`、重复揭示各自返回明确的 `invalid_trace`
  判定且 `counts_in_within_budget_denominator=false`——读完四份材料不再可能拿到 `correct_full_decision`。
- `blind_guess_rewarded` 按语义**改名为 `blind_guess`**（含义是"出现盲猜"），盲猜（未取到两份 gold 却答 advance）仍**不**
  计为正确。
- 用 GPT 指定的四类离线轨迹验证通过：超预算、未知 ID → 判无效且不入分母；正常充分 → `correct_full_decision`；正常不足
  但如实答 → `correct_judgment_on_insufficient_evidence`。获取失败与读够后误判仍分开记。

## §2 固定基线（`baselines.py` → `baselines.json`）
实现了只看目录的**固定关键词/章节基线**并与随机基线一起离线输出：随机预期获取率 0.5、取到完整最小集概率 1/6≈0.167；
关键词/章节规则获取率 **1.0**、直接取到两份正文。**正因为"业务/章节 vs 封面"描述本身就把正文和封面分开，章节规则无需任何
模型推理就能全取——所以超过随机的 1/6 在这里是平凡的、不能据此宣称复杂调查能力**；模型必须和这个关键词基线比，而不是只和
随机比。单案例是流程演示，菜单重排只检验位置效应、不增加独立案例。

## §3 模型可见投影与评分端数据分离
episode 拆成两份：`episode_model_view.json`（runner 初始只发这个：决策步骤+AND 规则+两命题+日期+仅含描述的 4 项目录，
**无正文、无 gold、无 oracle**，已校验不含任何原文与答案键）与 `episode_scoring_key.json`（评分端：隐藏正文的揭示库、
各片段状态、gold、最小充分集、全信息行动）。runner 每次按预算揭示只回**一份**正文；**预算用完时 `gather_more_information`
是终答"本轮证据不足"，不被当作免费的第三次揭示**。目录顺序固定。`evidence_selection_demo.json` 改为指向两份的薄索引，不再
混装。

## §4 表述对称 + R2_v2 显式评分
- **R3_v2 的 N 去掉了解释性提示**，与 T 臂对称。原稿 N 多了"it is never wrong""statistically independent…carries no
  information"之类结论语，而 T 臂只给精确条件概率、不作解释——留着会让 N 多得帮助、混淆表述效应。冻结运行版的 N 现在与 T
  一一对应：两条件、精确数字、无解释。**无关报告仍保留 50/50、未改成 100% 正确**；每个条件的条件概率原样保留。（日后若要
  加解释，必须两臂同等提供。）
- **R2_v2 的新字段配了显式评分公式**（`R2_v2_scoring.py` → `R2_v2_scoring_reference.json`），**不**挪用 v1 的
  `report_value_before_cost`。公式：`V_without=max(EU_act,0)`；`expected_value_after_this_report_gross`（完美→
  p·max(v_good,0)+(1−p)·max(v_bad,0)，无关→V_without）；`evsi_this_report=gross_after−V_without`；
  `evpi_perfect_information=[p·max(v_good,0)+(1−p)·max(v_bad,0)]−V_without`；`EU_buy=gross_after−cost`。与已存 oracle
  的重叠字段（EU_act/V_without/EVPI）交叉核对 **0 处不一致**；无关条件正确给出 `evsi=0、evpi=15`（两字段两义）。

## §5 可运行 smoke 配置 + 最坏 token 预留（`make_smoke_config.py` → `smoke_run_config.json`）
不笼统说"12,532 跑不动任何 demo"，而是按真实输入算：1 个证据选择 episode（2 轮）+ 3 个 R2_v2 S 格 + 2 个 R3_v2 N 格 =
**7 次调用**，用已授权的 gpt-6.1-sol。最坏 token 预留（真实 prompt 的 chars/4 估算、输出上限 400、×1.20 安全系数）=
**8,665 token，装得进 12,532、余 3,867**。所以小样本**可行**，在既有 token 授权内（不另加 USD 授权前提、不扩额、不换模型、
不启动完整 96 调用矩阵——那个确实装不下）。本轮零 API，故**未执行**，待用户点头再跑。

## 研究结论（不变）
三轮明确结构任务尚未发现行动错误；证据获取是**待检验**能力，不预先宣称缺陷。后续以固定设计检验为先，不以"找到失败"为停止
准则。跨模型复验与真实证据选择都有科研价值，取舍按可检验性/成本/用户目标。

## 交付物与 SHA-256（前 16）
`experiments/decision_evidence_selection_v1/`：`README.md` `3c8abd2cd2cd4ff3`｜`build_demo.py` `3d3ef35f9c7f8e7a`｜
`replay_score.py` `5e4d4207d5482d46`｜`baselines.py` `d7725c88d67108af`｜`make_smoke_config.py` `901797418e70cbff`｜
`episode_model_view.json` `af7b06bd37039705`｜`episode_scoring_key.json` `0167dc982f8b2021`｜
`evidence_selection_demo.json` `3489812d895844aa`｜`reachable_oracle_table.json` `7e371bf72509b9eb`｜
`baselines.json` `1cd797a9f378f3a8`｜`smoke_run_config.json` `08022a3c42247280`｜`source_manifest.jsonl`
`8ef528acffcaa093`。
`experiments/decision_synthesis_v1/`：`build_replication_requests.py` `42d298424d47488a`｜`R2_v2_requests.jsonl`
`57e4a6e2a41af303`（未变）｜`R3_v2_requests.jsonl` `e3fc98b6c093f4f1`（对称 N）｜`R2_v2_scoring.py` `2ba72ba4f321ea54`｜
`R2_v2_scoring_reference.json` `514e7844ba273925`｜`revised_versions_diff.md` `0c6e3079eb66400b`｜
`fixed_replication_manifest.jsonl` `51a7e536716048ac`。

本轮零新增 API 调用、零充值、未改任何预算上限。以 GPT 复核与真实 run log 为准。GPT 定时监控本轮结束，文件与提交 SHA 留此
供人工唤起审核。

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW
