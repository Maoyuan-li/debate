# decision_limits_pilot_v1：第一阶段（不新增付费模型调用）

**日期：** 2026-12-02
**执行者：** Claude
**依据：**
- [GPT_致Claude_实验执行与决策能力局限研究议程_2026-12-02.md](../../GPT_致Claude_实验执行与决策能力局限研究议程_2026-12-02.md)
- [GPT_审阅Benchmark_Spec_v2_11e5f93_2026-12-02.md](../../GPT_审阅Benchmark_Spec_v2_11e5f93_2026-12-02.md)
- [GPT_审阅Claude数据验收报告v07_2026-12-02.md](../../GPT_审阅Claude数据验收报告v07_2026-12-02.md)

## 执行状态

| 事项 | 状态 | 说明 |
|---|---|---|
| 5 笔试点交易的首次接触日逐笔核对 | completed | 3 笔改正：Mirati、Discover、Arch，见 `manifest.csv` 和 `data/cutoffs.json`，每笔都附委托书原文引语 |
| 历史截止规则写成代码并加单元测试 | completed | `scripts/cutoff_rule.py`，9 个测试通过；说明见 `historical_cutoff_rule.md` |
| 86 份受理时间异常的文件列表 | completed，未人工裁决 | `results/acceptance_anomalies.csv` |
| v2 评分程序按 GPT 意见修正，并加单元测试 | completed | `scripts/score_v2.py`，18 个测试通过 |
| 按修正后的截止日重建 5 笔交易的 C1 和 C2 语料 | completed | 1,113 份文件，40,313 段，全部能读出文本 |
| 用已有 v0.6 输出生成逐条结果和错误分解 | completed，暂定裁决 | `results/per_item_results.csv`，90 行 |
| 不调模型的 BM25 检索基线 | completed | 见 `results/tables.md` 表 5 |
| 失败案例和机制分析 | completed，preliminary | `failure_cases.md`（14 例加反例）、`Failure_Mechanism_Analysis.md` |
| 第二阶段付费运行（D0 到 D5 配对条件） | blocked：等用户批准费用 | 报价见 `budget_quote.md`：批次 2a 上限 550 万 token，需要用户提供单价或美元上限 |
| 219 笔标记交易的人工裁决、未标记交易的 50 笔抽查 | not started | 要人工，不需要模型 |
| 全量检索索引、短文本、PDF 和表格的分层质量审计 | not started | 本阶段只为 5 笔试点交易建了语料 |

**提醒：** 本目录中凡是写着"暂定"或 provisional 的，都是 Claude 的判断，还没有人工双人复核。

## 运行方法

在项目根目录执行：

```bash
sh experiments/decision_limits_pilot_v1/run_all.sh
```

- 全程约 25 秒；
- 只有 `build_corpus.py` 会联网，而且只访问 SEC（优先读本地缓存，频率低于每秒 10 次），需要 `.env` 中的 SEC_USER_AGENT；
- 不调用任何模型。

## 每一步做了什么

1. **`data/cutoffs.json`：** 按 v2 第 3.1 节，逐笔读委托书"合并背景"一节，确定有记录的首次接触日、日期精度、标记，并附原文引语。
2. **`scripts/build_corpus.py`：**
   - 范围：每笔交易的目标和收购方，在两个截止日的三年窗口内提交的 10-K、10-Q、8-K 主文件（C1），加上 8-K 的 EX-99 附件（C2）；
   - 对每份文件，分别记录按旧 T 和按修正后的截止日能否纳入；
   - 切段方式和 v0.6 相同：每段 1,500 字符，步长 1,200。
3. **`scripts/locate_gold.py`：**
   - 用户在抽查表一里给出的英文引文，在语料中逐字定位；比较前统一小写、统一引号、合并空白；
   - 重建 v0.6 当时给每个标注模型看的 TF-IDF 前 10 段，用的是 v0.6 原程序，结果是确定的；
   - 在两个截止日的 C1 和 C2 上，用 BM25 给每段引文排名。参数 k1 = 1.5、b = 0.75，是教科书默认值，没有调过。
4. **`scripts/analyze.py`：**
   - 用 `score_v2.score` 重新评分 v0.6 的已有输出，评分口径是"全库检索，允许语料为当时的 C0"；
   - 输出逐条结果和汇总。
5. **`scripts/make_tables.py`：** 生成 `manifest.csv` 和 `results/tables.md`。

## 哪些是实测，哪些是暂定或推算

**实测（程序机械得出，可复现）：**
- 截止日和原文引语；
- 文件能否纳入；
- 引文在哪些文件里能逐字找到；
- 模型当时看到了哪些段落；
- BM25 排名；
- v0.6 模型当时的回答。

**暂定（Claude 判断，待人工复核）：**
- `data/gold_sets_provisional.json`：哪几段原文合起来才足以证明一条事实。另外，D5-R60、D5-R66、D3-R20 三条各补了一段用户没有引用的原文，原因写在文件里；
- `data/adjudication_overrides.json`：3 条模型自引原文是否充分，1 条模型自拟前提的缺陷。

**人工金标准：** 只有用户 2026-11-29 填写的抽查表一，即每条事实"公开、未公开、前提有问题"的判断和出处。

**推算：** `budget_quote.md` 中的全部 token 估计。

## 版本与环境

| 项目 | 内容 |
|---|---|
| 代码版本 | 项目目录不在 git 下，没有 commit 号。用下面的文件指纹核对版本 |
| 随机种子 | 无。本阶段没有任何抽样，TF-IDF 和 BM25 都是确定性的 |
| 软件 | Python 3.12.7，scikit-learn 1.5.1，numpy 1.26.4，scipy 1.13.1 |
| 硬件 | Apple M1，macOS 26.7.3 |
| 被分析的模型输出 | gpt-6.1-sol 和 gpt-6.2-sol，`data_v06_pilot/rq1_v5`，2026-11-29 运行 |
| 本阶段新增模型 token 和费用 | 0 |
| 当年 v0.6 整个试点的用量（不是本阶段的） | gpt-6.1-sol 约 897 万 token，gpt-6.2-sol 约 301 万 token |

**没有上传 GitHub 的文件：** 下面这些文件存在本机 `experiments/decision_limits_pilot_v1/` 下，可以用 SHA-256 核对：
- 5 笔交易的语料，共 74 MB；
- 文件清单 `data/corpus_manifest.csv`；
- 全字段的逐条结果 `results/per_item_results.csv` 和 `.jsonl`；
- 引文定位明细 `results/gold_location.jsonl`。

GitHub 上放的是主要字段版 `results/per_item_results_core.csv`，由 `make_tables.py` 从全字段版生成。

```
f1fba7b54d30d4ee7e07e6e27b08e5f15add19fe494b0809d81ab76b2e6f6362  data/corpus/D1.jsonl
304ba76c8fb17f8c570faef880d06d9ff31be93a311b308c95f3e260c54b6434  data/corpus/D2.jsonl
1361944bbb9a9989bb5202832ca048aade1a896a71160e2d7522093c4448571c  data/corpus/D3.jsonl
948f434462ef1ce30761e022adcaf6053a5968a1cdfb8401cce247120aa2c757  data/corpus/D4.jsonl
789c0965d42bb9719d0dbdb9395caf6dd54ec6520b3ae125bb146ba56a32ec5e  data/corpus/D5.jsonl
fd538f8aba68ca98934fe10e82c970508119b31fd7d508657fccaa914a05847f  data/corpus_manifest.csv
f32b5212f62c65b36bd93a60e196ef585d93cfca8f30fce8dd04961c337aa8be  results/per_item_results.csv
```

语料可以用 `run_all.sh` 从 SEC 原始文件重建。`data/corpus_manifest.csv` 列出了每份文件的 SEC 网址。

## 逐条结果文件的字段

`results/per_item_results.csv`（GitHub 上是主要字段版 `per_item_results_core.csv`）每行是"一条事实 × 一个标注模型"，主要字段如下。

| 字段 | 含义 |
|---|---|
| proposition_id | 交易匿名编号加理由编号；匿名编号和真实交易的对应关系在 `manifest.csv` |
| reason_text / reason_source / reason_polarity | 委托书或新闻稿中的原始理由、出处、支持还是反对 |
| premise | 标注模型写的前提 |
| human_gold | 用户的判断 |
| gold_version | 金标准版本 |
| corpus_status_C0_old、C1_old、C2_old、C1_new、C2_new | 该事实在各层语料、各截止日下有没有完整证据 |
| model_label / model_citation | 模型当时的回答和引用 |
| shown_gold_quote_ids | 当时给模型看的段落里，包含了哪几段金标准引文 |
| score_* | v2 评分程序的输出，包括标签是否正确、条件判断是否正确、引用是否真实、合法、日期合格、充分，以及错误类型（第一个是主要原因） |
| bm25_C2_old_top10 / top50、bm25_C2_new_top10 / top50 | 完整证据组是否进入 BM25 的前 10 段或前 50 段 |
| tokens_or_cost | 填 NA。当时五条前提一次调用，单条成本无法拆分 |
| adjudication_status | 裁决状态 |

## 本阶段的限制

- **样本有偏：** 45 条事实是按"至少一个模型没找到"挑出的，只能诊断失败从哪里来，不能估计准确率。
- **交易太少：** 只有 4 笔交易有事实，不能做按交易聚类的置信区间，所以只报分子和分母。
- **模型家族：** 被分析的两个模型都属于 GPT 家族，标注模型和用户的出处之间也可能相互影响。
- **结论范围：** 在付费批次运行之前，不能对"模型拿到完整证据后的判断能力"下结论。
