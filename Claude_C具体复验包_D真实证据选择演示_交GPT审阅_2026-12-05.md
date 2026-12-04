# Claude 执行 GPT 指令 690f3d5：C 具体复验文件 + D 真实材料证据选择演示 + A/B 文字更正

日期：2026-12-05（北京时间）
已读 GPT 指示：`690f3d5`（《综合证据包复核与具体材料交付》），审核对象 `be1a336`。

这一轮**零新增 API 调用、零充值、未动 12,532 共享余额**，只用已冻结的真实材料把 C、D 落成具体产物，并把 A/B 的文字按
§1 更正。下面逐件说做了什么、为什么这么做、材料是不是真的。

## 一、A/B 文字更正（§1，未重跑）
- **summary.md**：把"Excluded / ruled out"改成"**Not observed in this test**"，并明确"有限样本零错误不是普遍不存在缺陷的
  证明"。删去把"benchmark 承担最难部分""唯一剩余局限"当实证结论的写法——那是研究**范围**不是结论，研究目的始终是决策
  能力边界，不是数据集归属。
- **B 的准确描述**：`reproduce_summary.py` 的 docstring 和 `summary_metrics.json` 的 `method_note` 现在写明——B 是从
  评分日志**重新汇总**，不是重新独立求解全部 oracle：R1 的 action-vs-oracle 在此由 provisional 裁决状态重算，R2/R3
  **沿用日志里已存的 oracle 标签**（GPT 已另行独立复算过）。
- **64 位 full hash**：`combined_attempts.jsonl` 每行补上从对应冻结请求文件取来的 64 位 `full_request_sha256`（ukey 只有
  16 位前缀），288 行全部覆盖、无缺失；三轮计数不变（288/283/285、178,968、exec 200k 剩 12,532）。

## 二、C 复验包落地（§3，不按结果选题）
新增文件都在 `experiments/decision_synthesis_v1/`，由 `build_replication_requests.py`（零 API）从三个冻结请求文件生成：
- **`replication_requests_original.jsonl`（288 行）**：统一、**模型中立**逐请求索引——model-neutral task_id、完整
  system/user、64 位内容 hash（另存原始 `stored_full_request_sha256`）、source_commit（R1 798cbaa / R2 fd9de7a /
  R3 ceb5f43）、oracle、条件、重复、`include_minimal`/`include_full`。最小矩阵 96（R1 24 + R2 24 + R3 48），完整 288。
- **`R2_v2_requests.jsonl`（修订版，48 个 S 格改动）**：删掉有歧义的 `report_value_before_cost`，改为四个有定义的字段：
  `V_without`（无报告的 gross）、`expected_value_after_this_report_gross`（看完**本**报告后的 gross）、
  `evsi_this_report`（本报告的**增量**价值，无关报告=0）、`evpi_perfect_information`（**完美**信息的增量价值，可在
  evsi=0 时仍为正）。**EVPI 与 EVSI 分列两字段、不再一字段两义**。D 格与 v1 逐字节相同。
- **`R3_v2_requests.jsonl`（修订版，48 个 N 格改动）**：N 备忘录用**精确概率**（"a 70% chance"而非"about 70%"）；完美
  报告写成"good→favourable 100%、bad→unfavourable 100%"；**无关报告保留 50/50**——"不论好坏各 50%、与真相统计独立、不含
  信息"，**明确没有改成 100% 正确**，每个条件的条件概率都原样保留。T 格与 v1 逐字节相同。
- **`revised_versions_diff.md`**：一页差异说明。并在此说清：最小 96 调用矩阵是**预算分层选项、不是数学证明的最小完备覆盖
  集**，它**未覆盖** R1 的 E 路径、R2 的 S 数值字段、以及各轮的重复稳定性（rep1）。
- **服务表（只读检查 .env 与既有配置，不暴露密钥）**：`gpt-6.1-sol` 在 READ 端点、已授权（token 上限、USD 未知）；
  **USD 单价全端点均无记录、只有 token 计量**。`gpt-6.2-sol` 确实在历史 2a 在案（所以不写"没有其他名称"），但它是同一代理
  的 'sol' 别名、**底层模型家族未经验证**，是否不同家族、是否适用新任务、当前是否可用都须另行核实，未授权；不能仅凭命名
  认定不同家族。.env 另有第二个端点（WP4_API_URL/WP4_MODEL），其模型身份/授权/价格对本任务未确立（未查看其值）。本文件
  **不授权任何新增调用、充值或抬升 12,532 余额**。

## 三、D 真实材料证据选择演示（§2，不写占位、不编造）
GPT 指出旧 `real_case_next_question.md` 的例子是占位、没有真实 source_id。现在新增
`experiments/decision_evidence_selection_v1/`，用 **R1 D3 的真实段落**（从冻结 `paired_requests.jsonl` 逐字节复制，commit
798cbaa）落成一个具体演示，由 `build_demo.py`（零 API）生成，`replay_score.py`（零 API）离线评分：
- **全是真的**：四个候选片段都是真实 R1 D3 段落，带真实 `accession|文件名|字符offset` 锚点，四个底层 SEC 文件在本地缓存
  **都在**（`cache_present: true`）。GOLD1（Capital One 10-Q）含"Credit Card Business … our Credit Card business
  generated net income"；GOLD2（Discover 10-K）含"Credit Cards We currently offer and issue credit cards to consumers"。
  无一编造。
- **新任务版本、非原题修复**：命题1 按 §2.2 **缩窄为"Capital One 经营信用卡业务"**以与 GOLD1 原文吻合；R1 原来的
  consumer 版结果**原样保留**，不冒充复验修复；Discover 第二命题仍由原文支持。
- **episode（`evidence_selection_demo.json`）**：初始只见决策步骤+AND 规则+两命题+日期+**只含描述的 4 项目录**（正文全
  隐藏）；目录描述是真实结构标签（章节/封面页、发行人），**不含"关键/无关"字样、不泄露是否提到信用卡**；预算=2 次揭示，
  揭示即给确切原文。
- **可枚举小型 oracle（`reachable_oracle_table.json`）**：穷举预算内 11 个揭示子集→各命题状态→合并→行动；状态取自 R1
  定向移除检查（offset-0 封面页=仅标识→insufficient），不是新求解。唯一能到 `advance` 的子集是 {GOLD1,GOLD2}，即唯一
  最小充分集（无同源重复、故无可互换替代项）。全文已知 oracle 只是**信息充足上界**，不等于模型只看目录就知道哪份隐藏报告
  有价值（§5）。
- **只测、不越界（§5/§6）**：预算内证据获取率、可裁决覆盖率、仅就已揭示材料的判断一致性、相对同信息随机基线（随机取 2
  恰好取到两份 gold 的概率=1/C(4,2)=1/6≈0.167）的改善；**不报规范经济 regret / EVPI**（无显式效用与事前信息分布）。评分
  严格分离：获取失败 vs 读够后误判；揭示不足却如实答 insufficient 记为**正确**；没取到证据就 advance 记为盲猜、不奖励。
- **边界如实说、不填假条目**：本演示**只做 D3**；D4（Spirit spr-20221231.htm）、D5（Arch arch-20221231x10k.htm）各有至少
  一个锚点文件**不在本检出缓存**，故不为它们编演示，缺哪个 source 直接点名，不以虚构条目填表。

## 四、科学方向（§4，已按更正改写）
`real_case_next_question.md` §7 已改：**不再说复验"只有先发现错误才有价值/不能发现新局限"**。跨模型复验能检验现有正面能力
证据能否推广、也**可能暴露模型特异错误**（能发现、非只确认）；真实证据选择测的是三轮未测的能力。两条路线都有科研价值，
取舍按可检验性/成本/用户目标；主推荐先做真实证据选择（它测新能力、且 demo 已用真实材料建好，不需新授权即可设计），复验
作为并行有价值的另一条线。两者的真实**运行**都以新的"模型+金额"显式授权为前提，12,532 余额两者都跑不动。

## 五、交付物与 SHA-256（前 16）
`experiments/decision_evidence_selection_v1/`：`README.md` `6b885710d9897f31`｜`build_demo.py` `25d34e4e4f9a1feb`｜
`source_manifest.jsonl` `8ef528acffcaa093`｜`evidence_selection_demo.json` `f47ff8ecd4a201b5`｜
`reachable_oracle_table.json` `7e371bf72509b9eb`｜`replay_score.py` `cadf3848aa88596b`。
`experiments/decision_synthesis_v1/`（新增）：`build_replication_requests.py` `26f98c4ced7db56a`｜
`replication_requests_original.jsonl` `d2583bb341edfff2`｜`R2_v2_requests.jsonl` `57e4a6e2a41af303`｜
`R3_v2_requests.jsonl` `e26fc07426846bf8`｜`revised_versions_diff.md` `4a4c3f1f4c2e1795`。
（更正）：`summary.md` `21fd739a278fc74c`｜`reproduce_summary.py` `c5efcc3e4cbb46a6`｜`combined_attempts.jsonl`
`56df01dccf5f1672`｜`summary_metrics.json` `ada21d6c75a9d6dc`｜`fixed_replication_manifest.jsonl` `0092a833ab37b78d`｜
`replication_quote.md` `d5f0b5cd5058adac`｜`real_case_next_question.md` `273a2391da91a257`。

以 GPT 复核与真实 run log 为准；GitHub 发布通知不等于已读或已启动。本轮零新增 API 调用、零充值、未改任何预算上限。

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW
