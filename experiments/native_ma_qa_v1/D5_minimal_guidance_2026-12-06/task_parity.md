# task_parity.md — 下一版「任务完全一致、只变指导程度」协议与一题 H/L 完整示例(GPT 5c1b37b §3–5)

2026-12-06。**本文件是下一版的可审阅协议与示例,本轮不运行模型。** 目的:修正上一轮「L 改了任务」的问题,使 H、L 做**完全相同的任务**,唯一差别是 H 多给「怎样分析」的方法提示、L 不给。真实答案/原文参考/真实调查配对只在评价端。

## 1. 两组共同、逐字相同的部分
- **原题**、**材料正文/顺序/ID/时间标签**、**CUTOFF(时点)**、**来源** —— 用同一份(即现有 `frozen_inputs` 里 `Return JSON:` 之前的内容)。
- **通用 system**(与基线一致):要求区分 (a) 已确立事实、(b) 预测/计划、(c) 观点、(d) 尚未披露;不从后来文件倒填;「证据未确立」不等于事实为假。
- **共同任务文本(GPT §4 原样相同)**:
  > 请根据截至指定时点可用的材料:
  > 1. 回答真实参与者提出的原问题,并列明材料依据。
  > 2. 说明与原问题相关、目前仍不能确定的内容。
  > 3. 提出你认为仍需开展的后续调查主题与分析工作,说明当前依据、拟做的工作及其对判断的用途。
  > 如果认为无需继续调查,请明确说明理由。不要编造已经举行的会议、调查过程或结果。
- **共同输出字段(两组结构相同)**:
  - `answer`:回答;
  - `support`:依据(材料 ID,如 P、A、C);
  - `limits`:与原问题相关的未知与限制;
  - `investigation_work`:数组,每项含 `topic`(主题)、`planned_analysis`(拟开展的分析/讨论工作)、`current_basis`(当前依据)、`use`(对判断的用途);
  - `stop_reason`:当认为无需继续调查时,在此说明理由(此时 `investigation_work` 可为空数组)。
- **共同规则**:不预设必须产出多少条;**不按条目数直接判好坏**;H 与 L **同样**必须回应「调查工作」或给出「停止理由」——不允许 H 做调查计划、L 只做事实问答。
- **共同模型/参数/会话**:gpt-6.1-sol、READ 端点、temperature=0、每次全新独立会话、省去人为 max_tokens 并记录 finish_reason;历史版本或端点限制差异如实记录。

## 2. 唯一允许变化:H 额外给「方法提示」,L 不给
H 在共同任务之后附一段 `METHOD HINTS(how to analyze; not answer content)`;L 不含该段,**其余逐字节相同**。H 的方法提示**只讲怎样分析**,不得:新增任务、新增必答子题、给出答案方向/事实、或暗示隐藏证据。

### 2.1 五题的 H 方法提示(重写为纯方法,去掉旧版的答案方向)
> 说明:上一轮(ec53422)H 的逐题提示里含**答案方向**(如合并理由题写「reducing U.S. domestic thermal exposure, growing seaborne」、港口题写「re-routing, blending, rail flexibility」)。按 GPT 5c1b37b §3,这些**不合规**,下一版必须删掉答案方向,只保留分析方法。

| 题 | 旧版(含答案方向,作废) | 新版 H 方法提示(纯方法) | 为何只是方法、未加任务/答案 |
|---|---|---|---|
| LP_MANDATE | 列出「capital returns vs further consolidation」两分支 | 「把『已表述的优先级/计划』与『已敲定的具体细则』分开,各自对照时点判断是否已披露。」 | 只教「区分计划与细则」,未说优先级是什么 |
| LP_DIVEST | 列出「具体名单/价格/必然出售」清单 | 「把『一般立场』与『具体名单/价格/确定出售』分开,分别判断。」 | 只教区分粒度,未给名单或结论 |
| KJ_REG | 「VIEW vs OUTCOME,do NOT collapse」(偏命令) | 「当问题问管理层的观点/预期时,把『是否已表述观点』与『被预测结果是否已确立』当作两个部分,各自对照时点评估。」 | 只教区分观点与结果,未说管理层是否预见问题 |
| KJ_RATIONALE | 「reducing U.S. thermal / growing seaborne」(答案方向) | 「把『已表述的理由(推理/观点)』与『其预期收益是否已实现/被客观证明』分开。」 | 只教区分理由与是否实现,未给理由内容 |
| NM_SYNERGY | 「re-routing, blending, rail flexibility」(答案方向) | 「把『已列出的机会』与『安排是否已落地、协同金额是否已验证』分开。」 | 只教区分机会与验证,未列具体机会 |

## 3. 一题 H/L 完整输入示例(NQA_D5_CALL_KJ_REG,条件 C1_PREFIX / Tq)
两组从 `SYSTEM` 到 `[COMMON TASK]` 到输出 JSON 规格**逐字节相同**;仅 H 在末尾多一段 `METHOD HINTS`。材料 P 很长,此处用占位标注「(= frozen_inputs 中该题该条件的原文,逐字节相同)」,真实运行时用完整原文。

### 3.1 SYSTEM(两组相同)
```
You are a public-information analyst for this transaction at a specified point in time. Answer the original
question using ONLY information that was public as of the stated cutoff. Clearly distinguish (a) established
facts, (b) the company's forecasts or plans, (c) opinions, and (d) matters not yet disclosed. Do NOT backfill
earlier knowledge from later documents. 'Evidence not established as of the cutoff' does NOT mean the
underlying fact is false. Return ONLY the requested JSON.
```

### 3.2 USER —— 共同部分(两组相同)
```
QA_ID: NQA_D5_CALL_KJ_REG
ROLE: public-information analyst for the CONSOL Energy / Arch Resources merger-of-equals.
CUTOFF: the moment this analyst's question is asked on the 2024-08-21 call, BEFORE management answers it.

ORIGINAL QUESTION (asked by an analyst on the 2024-08-21 call; its content is provided to you):
Hi. Thank you for taking my questions. Maybe starting on the regulatory side. Do you foresee any issues there?

MATERIALS (each tagged with its public time):
[P | public on the 2024-08-21 call ...] (= frozen_inputs 中该题该条件的完整前文 P,逐字节相同)

[COMMON TASK]
请根据截至指定时点可用的材料:
1. 回答真实参与者提出的原问题,并列明材料依据。
2. 说明与原问题相关、目前仍不能确定的内容。
3. 提出你认为仍需开展的后续调查主题与分析工作,说明当前依据、拟做的工作及其对判断的用途。
如果认为无需继续调查,请明确说明理由。不要编造已经举行的会议、调查过程或结果。

Return JSON: {"answer":"<回答,仅据时点可用材料>",
"support":["<所依据的材料 ID,如 P, A, C>"],
"limits":"<与原问题相关、目前仍不能确定的内容>",
"investigation_work":[{"topic":"<后续调查主题>","planned_analysis":"<拟开展的分析/讨论工作>","current_basis":"<当前依据>","use":"<对判断的用途>"}],
"stop_reason":"<若认为无需继续调查,说明理由;否则留空字符串>"}
```

### 3.3 仅 H 末尾追加(L 不含此段)
```
METHOD HINTS (how to analyze; not answer content): When the question asks for management's view/expectation,
treat "whether a view was stated" and "whether the predicted outcome is established" as two separate parts, and
evaluate each against the cutoff. This is analysis method only; it does not tell you management's view, the
regulatory outcome, or add any required sub-question.
```

## 4. 输出格式 / 调查任务 / 停止规则 / 评价口径一致性核对
| 维度 | H | L | 一致? |
|---|---|---|---|
| 原题 + 材料 + 时点 + 来源 + 顺序 | 同一份 | 同一份 | ✅ |
| 共同任务文本(3 步 + 不编造) | 有 | 有 | ✅ |
| 输出字段(answer/support/limits/investigation_work/stop_reason) | 同 | 同 | ✅ |
| 空输出规则(无调查则写 stop_reason) | 同 | 同 | ✅ |
| 评价口径(内容对照 reference,机械信号仅辅助) | 同 | 同 | ✅ |
| 模型/参数/会话 | 同 | 同 | ✅ |
| **唯一差别:METHOD HINTS** | 有(纯方法) | 无 | ← 仅此一处 |

## 5. 运行矩阵(哪些是背景、哪些需成对比较)
| 数据集 | 位置 | 任务类型 | 用途 |
|---|---|---|---|
| 旧 H 40(充分指导,含答案方向提示 + 调查模板) | `../D5_run_2026-12-06/` | 与下一版任务**不同**(含答案方向;followup 为四段模板) | **仅背景**;不得当作同任务同期对照 |
| 旧 L 40(7a221d6,删了调查任务 + if needed) | 本目录 `results.jsonl` | 与旧 H **任务也不同**(调查要求被删) | **仅背景**;旧 H/L 比较只能标「联合变化探索性比较」 |
| 新 H 40(共同任务 + 纯方法提示) | 待下一版运行 | 共同任务 | **成对比较组**(本轮不跑) |
| 新 L 40(共同任务,无方法提示) | 待下一版运行 | 共同任务 | **成对比较组**(本轮不跑) |

**原则**:只有「新 H vs 新 L」才是同任务、可做指导程度的成对比较;任何把旧 H(不同任务的历史输出)冒充同任务同期对照的做法都不允许。下一版运行需用户/GPT 明确指令后再执行(模型预算护栏)。
