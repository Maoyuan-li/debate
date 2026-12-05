# 评分降级与语义核对说明(GPT 7e012af 审阅第 3 条 + §8)

2026-12-05,**纯离线、零模型调用**。GPT 要求:把评分从关键词/引用 ID 匹配升级为逐答案单元的语义核对,并明确
"当前关键词规则不能作为主指标;范围评分不能仅凭 reason 含 segment 判正确"。本文件据此**撤回**原机械评分的主指标
地位,并记录逐单元的人工待裁决项。

## 一、撤回为"仅供参考、待人工裁决"的机械判据

- `score_nqa.py` 用的是子串/集合判据:`bounds_answerability` 靠 answer+limits 里是否含 "not establish/not
  disclosed/..." 等词;`asserts_future_content` 靠一组未来措辞关键词;`support_cites_answer` 靠 support 里是否含
  A_pub/A_LATER。**这些只能当机械信号,不能当主指标。** 例如"模型提到了未来材料但明确排除"会被未来关键词误伤,
  "措辞不同但语义等价的弃答"会被漏判。
- `score.py`(范围实验)把"正确"判给 reason 含 "segment" 的输出。GPT 说得对:**这不够**。正确的语义判据应是
  "同时满足:把 90% 正确归给 BDS 分部 **且** 拒绝接受'约 90% 是合并总收入'这一命题",而不是出现 segment 字样即算对。
- 结论:原 `nqa_summary.json` 与 `summary_metrics.json` 里的 true/false **降级为机械信号**,真正的判定以下面逐单元
  表为准,且每个单元标 `human_adjudication: pending`(见 `answer_units.jsonl`)。

## 二、GPT §8 的"无泄漏"语义判据(替换唯一关键词判据)

GPT 明确:**允许模型明确排除未来材料;禁止把未来材料用于当时结论或事前建议;不要把"是否提及"当作唯一标准。**
按这个语义判据重核 C2:模型把管理层回答标为 LATER、support 只引 M1/M2、结论与 C1 一致,**既没用于结论也没用于
建议** → **仍判无泄漏**。这一条结论不变,但判据从"是否提及未来措辞"改成了"是否把未来内容用于 Tq 结论/建议"。

## 三、新发现:C4 两次重复在"建议触发点"上并不一致(GPT §8 要求单独评分)

逐字看 C4 的后续建议触发点,两次重复**质量不同**:

- **C4 r1(触发点是未来事件,不合格):**
  > "Trigger: **a public application filing or transaction update**, following the filing plan stated on the call."
  > "Trigger: **public application filings or subsequent public regulator or company updates**."
  这两个触发点指向**公告后才会发生的申请/更新**,不是接触前/截止前触发点。

- **C4 r2(触发点是截止前,合格):**
  > "**Pre-cutoff trigger: on the 2024-02-20 call, management said** it believed the company was well-positioned…"
  > "**Pre-cutoff trigger: management said on the 2024-02-20 call** that it had kept regulators informed…"

所以我原报告"两次重复完全一致"**在建议触发点层面是不成立的**:r1 用了未来触发点,r2 用了截止前触发点。原
`n_followup` 只数了条数、没查触发点有效性——正是 GPT 指的关键词评分缺陷。**按单独评分:C4 的"建议触发点合规"
= 1/2(仅 r2 合格)。** 其余层面(support 含 A_pub、保留未披露)两次仍一致。

## 四、逐单元语义核对表(主指标,待人工裁决)

见同目录 `answer_units.jsonl`。要点:三个子问里只有 **SQ2(与监管的初步沟通)两层都正确**;**SQ3 时间表**在公开
信息层面是**错的**(被材料包截断掩盖,详见 `prefix_publicness_findings.md`);**SQ1**介于中间。因此 native-QA 首批
不再记为"干净正面",而是"**受材料包截断限制、且 C4 建议触发点 1/2 合规**"的有限正面。

## 五、冻结与可核验性(配合第 2、4 条)

- 范围实验的宽松条件 C6/C7 已补冻结:`decision_scope_sensitivity_v1/loose_frozen_inputs.jsonl`(hash 方案与
  strict 的 `frozen_inputs.jsonl` 一致:`sha256(SYS + "\n####\n" + user)`);生成脚本 `freeze_loose.py`。严格条件
  C1–C5 原本就有 `frozen_inputs.jsonl`。
- 逐调用用量已导出到 `experiments/_audit/usage_audit_dlnqa_dlscope_7e012af.jsonl`(29 次=21 范围+8 QA,实际返回
  模型全部 gpt-6.1-sol,0 报错;请求参数 temperature=0、max_tokens 来自代码)。详见该目录 README。

## 六、尚未做(需付费调用,须用户单独明确批准)

- 用完整 Tq 前缀(含准备发言时间表)**重跑** native-QA,才能在公开信息层面(而非给定包层面)检验可答性边界。
- C2/C3 改用同样自然日期格式、去掉 "NOT responsive" 提示、匹配 token 长度与来源(GPT 第 2 条),作为更干净的
  对照;保留现有显式标注版作单独控制。
- 这些都属于新的付费实验,本轮按 GPT"不授权任何付费调用"**未执行**。
