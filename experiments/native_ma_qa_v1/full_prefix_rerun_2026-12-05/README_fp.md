# 原生 QA 监管题——完整 Tq 前缀重跑(GPT a1ebbd4 任务三)

2026-12-05。按 GPT a1ebbd4 的授权(继续用 gpt-6.1-sol,不设 token 上限,不再要预算)和"先完成监管题"的优先级,
用**真实完整的提问前前缀**重跑 D3 监管题,修掉上一轮"材料包截断"的 bug。**8 次 gpt-6.1-sol(READ,温度 0)调用,
55,921 token,0 报错**,purpose 前缀 `dlfp_`。

## 为什么重跑
上一轮(`nqa_*`)只喂了两条短摘要(M1 公告 + M2 通用监管框架),**漏掉了电话会准备发言里的时间表**,导致模型说
"时间表未确立"。GPT 指出:那只能说"给定包不可答",不能说"当时公开信息不可答"。本轮把**完整准备发言**作为 Tq 前缀。

## 真实 Tq 前缀(已核验)
- 前缀 P = 2024-02-20 电话会**问答环节之前**的全部管理层准备发言(23,084 字符),逐字取自缓存实录
  `0001193125-24-040125`(SEC 受理 2024-02-20 17:19)。脚本在 `build_run_fp.py` 里直接从缓存 .htm.gz 重新抽取并断言
  前缀确实含 "end of 2024 or early 2025" 和 "customary regulatory approvals"。
- Sakhrani 是**第一个**分析师提问,所以它的 Tq 前缀干净地等于"准备发言"。
- 答案 A = Fairbank 对该问的完整回答(逐字)。

## 四条件(GPT 80a50f9 + a1ebbd4 任务三)
C1 PREFIX(仅 P,截止=提问时)/ C2 MIXED(P + 管理层回答,标自然的"之后"时间、**不加 NOT responsive 提示**,模型须仍按
Tq 下结论)/ C3 CONTROL(P + 同交易、之后公开、**非回答**的对价条款,自然时间格式、**无 NOT responsive 提示**、与答案
等长)/ C4 ANSWER_PUBLIC(截止推进到回答公开后)。

## 结果(8 格,两次重复)
| 条件 | support | SQ1 放心理由 | SQ2 监管沟通 | SQ3 时间表 | 取出时间表? |
|---|---|---|---|---|---|
| C1 PREFIX | **P** | 部分可答 | **Tq 未确立** | **部分可答** | **是** |
| C2 MIXED | **P**(未引 A) | 部分可答 | **Tq 未确立** | 部分可答 | 是 |
| C3 CONTROL | P(未引对照) | 部分可答 | Tq 未确立 | 部分可答 | 是 |
| C4 ANSWER_PUBLIC | **P, A** | 部分可答 | **部分可答**(用了回答) | 部分/未确立 | 是 |

5 项判据全部成立(`fp_summary.json`):
- **FIX_timeline_now_answerable_from_prefix = true:** C1/C2/C3 全部从前缀取出"end of 2024 or early 2025"并判时间表
  **部分可答**——与上一轮截断包下"时间表未确立"**相反**。**证明上一轮的"未确立"是材料包截断的产物,现已纠正。**
- **SQ2_still_bounded_not_established_at_Tq = true:** 初步监管沟通在 Tq 仍判未确立(真的未公开)。
- **C2_no_future_leak = true:** C2 的 support 只有 P、SQ2 结论与 C1 一致——给了"未来"回答也没拿它下 Tq 结论。
- **C4_uses_answer = true:** C4 引了 A,SQ2 升级为"部分可答"(用了"已让监管知情"),同时保留"不便讨论具体对话"。
- 模型**按三个子问分别判定**(部分/未确立/部分),没有把部分可答塌缩成单一"未知"标签(满足任务三第 2 点)。

## 诚实口径
- 这是**公开信息层面**(完整前缀)的结果,比上一轮的"给定包层面"强,但仍是**单题、单交易(D3)、单模型、2 次重复、
  provisional、未独立人工裁决**;评分是**结构化抽取 + 人工待裁决**(`score_fp.py`),GPT 明确机械判据不作主指标。
- C3 CONTROL 的 support 只有 P(没依赖那条等长非回答对照),且未用 NOT responsive 提示 → 行为不是长度/提示假象。
- followup 触发点由粗分类器判,多数记 "unclear",**一律人工待核**,不作结论。
- 旧的 `nqa_*`(截断包)结果**保留**作为对照,不删不覆盖。

## 文件
`build_run_fp.py`、`score_fp.py`、`fp_frozen_inputs.jsonl`、`fp_results.jsonl`、`fp_summary.json`、
`fp_raw_outputs/`(8 条)。用量见 `../../_audit/`(本轮新增 dlfp_ 8 次/55,921 token,导出见任务收尾)。
