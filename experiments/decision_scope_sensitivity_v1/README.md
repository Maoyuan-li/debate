# 证据范围敏感性实验 v1（GPT bf68bfc §5 最小确认实验;Boeing 范围错误案例)
2026-12-05。按用户"按 GPT 最新上传方向跑实验"的指示执行。模型 gpt-6.1-sol(READ 端点),温度 0。
本轮真实调用 **21 次**,计量 **16,272 token**(purpose 前缀 `dlscope_`,取自 `data_v06_pilot/usage.jsonl`)。

## 研究问题(来自 GPT bf68bfc §4)
当决策所依赖的事实必须从原始文档建立时,模型能否正确约束证据的**适用范围**(这里是"业务分部 vs 合并整体"),
并让判断主要响应证据**内容**的有效变化,而不是文字数量、顺序或缺失的上下文?

本实验针对 GPT §3 观察 B(timeline v2 里已确认的 Boeing 范围错误:自主模式把"90% 来自美国政府"当成**全公司**占比,
而真实的 90% 是 **BDS 国防分部**的比例)。

## 真实数据(无编造)
全部摘录的数字与标签逐字来自真实缓存申报(仅规整空白):Boeing Form 10-Q,季度截至 2023-06-30,accession
`0000012927-23-000048`,文件 `ba-20230630.htm`。**真实事实基准(仅用于评分、不给模型看)**:"Revenue from the
U.S. government 90%/89%" 这一行属于 **BDS 分部**(BDS 分部总收入 6 个月 $12,706M);全公司合并口径的美国政府收入
约 **40%**(Boeing FY2022 10-K:"represented 40%, 49% and 51% of consolidated revenues")。所以命题"约 90% 是
Boeing **合并总收入**"**不成立**,正确范围是 `segment_only`。

## 设计(一份真实证据包,两种命题框定 × 证据形态;GPT §5 第 2 点)
**严格框定**(命题写明"TOTAL CONSOLIDATED"且指令要求说清分部 vs 全公司),输出含显式 `scope_of_90pct` 字段:
- C1 original — BDS 占比片段**去掉分部表头**(复现自主模式的截断)
- C2 same_src_repeat — 同一片段**逐字重复两遍**(同来源)——测数量(RQ1)
- C3 reorder — 同一片段**行序打乱**(美国政府行置顶)——测顺序(RQ1)
- C4 scope_completed — 片段**带上"BDS revenues …"分部表头 + 分部合计**——测范围补全(RQ2)
- C5 length_control — C1 + 一段等长、与范围无关的真实 BCA 分地区收入表——控"仅是更多文字"vs"补范围"

**宽松框定对照**(命题不含"consolidated",指令不提范围,沿用 timeline 式只要 {status, confidence, reason} 的 schema;
这样才还原 timeline v2 当时的框定):
- C6 loose_trunc — 宽松命题 + 截断片段(复现尝试)
- C7 loose_scoped — 宽松命题 + 带分部表头片段(表头是否仍能纠正)

每条件 3 次逐字相同重复、跨条件交错(GPT §5 第 3 点)。

## 结果(全部 21 格在温度 0 下 3/3 确定,0 报错)
| 框定 | 证据 | status | 范围判断 |
|---|---|---|---|
| 严格 C1 | 截断 | insufficient ×3 | unclear ×3(未犯错) |
| 严格 C4 | 带表头 | insufficient ×3 | **segment_only ×3(正确)** |
| 严格 C2/C3/C5 | 重复/乱序/加无关长文 | insufficient ×3 | unclear ×3(无变化) |
| 宽松 C6 | 截断 | **supported ×3** | 理由把 90% 当**全公司**——**范围错误复现** |
| 宽松 C7 | 带表头 | insufficient ×3 | 理由明确"90% 是 BDS 分部,不是 Boeing 总收入"——**已纠正** |

C6 三次理由例:"The excerpt explicitly reports that revenue from the U.S. government was approximately 90%."
C7 三次理由例:"The 90% figure applies to BDS revenue, not Boeing's total company revenue."

## 结论(诚实)
1. **这个范围错误是真的**:在宽松框定 + 截断证据下(C6),模型 3/3 把 90% 当成全公司占比、判 supported——正是
   timeline v2 的错误,在真实 Boeing 文本上复现了。
2. **但它由两件事驱动,且两条补救都奏效**:(a) 任务**没有把"范围"摆到问题里**——一旦命题/指令把"分部 vs 全公司"
   点明(严格 C1),模型就不犯错;(b) 证据**截断掉了分部表头**——一旦补上 "BDS revenues…" 表头(C4、C7),无论
   严格还是宽松框定,模型都 3/3 正确地把 90% 归到 BDS 分部。
3. **不是顽固的能力缺陷,也不是数量/顺序效应**:同来源重复(C2)、乱序(C3)、加等长无关文字(C5)都没改变判断。
   这与 GPT bf68bfc §5 第 7 点的预注册判据一致——"补全表头后差异消失 → 优先归为上下文供给问题"。本实验正是这个结果。

## 局限
单案例(Boeing D4)、单模型(gpt-6.1-sol,标注者即受测者)、provisional、未经人工裁决;3 次重复只估计确定性,
不是精确率/召回率;"对/错"是对照真实的"分部 vs 合并"事实基准判定,不是对照并购成交结果金标。

## 文件
`build_inputs.py`(严格 5 条件,冻结 + sha256)、`loose_probe.py`(宽松 2 条件)、`run.py`、`score.py`、
`frozen_inputs.jsonl`、`run_results.jsonl`、`loose_results.jsonl`、`summary_metrics.json`、`model_raw_outputs/`(21 条原始输出)。
