# 五笔交易原生问答采集 — SEC 抓取解锁后更新(2026-12-06)

口径 = `experiments/decision_limits_pilot_v1/manifest.csv` 的 D1–D5。本轮用户已授权 SEC User-Agent(机构+邮箱),抓取解锁;模型侧**未调用任何模型**(本轮全部是联网抓取 + 逐字抽取),因此不触碰模型预算护栏。所有抓取经项目 `scripts/v04_sec.py` 的 `fetch()`:自动带 UA、限频、退避、遇 403 即停、缓存为 `.gz` 并记 SHA256(见 `data_v04/fetch_log.jsonl`、本目录 `sources.jsonl`)。

## 先说一处诚实更正
上一轮(fb47254)我报告"抓取被 `SEC_USER_AGENT` 未设置阻塞"。**这是我的判断失误**:我只查了 sandbox 的环境变量(确实为空),**漏看了 `fetch()` 会从项目根 `.env` 回退读取**,而 `.env` 里本就有可用的 UA。本轮已实测 `fetch()` 活体请求返回 200、UA 被 SEC 接受,抓取确实可用。

## 逐笔状态(点名交易)

| 交易 | 双方 CIK(本轮核对) | 并购公告分析师电话会实录? | 委托书/FAQ 型问答? | 本轮产出 |
|---|---|---|---|---|
| **D3** Capital One/Discover | 927628 / 1393612 | **有**(上一轮已抽) | 有 | (前轮)5 条:监管+网络+追问+2 FAQ |
| **D5** CONSOL/Arch | CONSOL/Core **1710366** / Arch **1037676** | **有** — 2024-08-21 联合投资者电话会实录(425 `0001193125-24-204544`,受理 2024-08-21T21:31:25Z) | 委托书另有(未抽) | **本轮 5 条逐字分析师主问**(见 `native_qa_verbatim_D5.jsonl`) |
| **D1** Knight-Swift/U.S. Xpress | USX **923571** / Knight-Swift **1492691** | **无** — Knight-Swift 名下仅 2017 年旧案 425;USX 名下无并购公告电话会 425 | 待定位(见下) | 0 原生问答——无电话会 |
| **D2** BMS/Mirati | Mirati **1576263** / BMS **14272** | **无** — 现金+CVR 一步式并购,无并购公告分析师电话会 425(BMS 的 425 全是 2019 年 Celgene 案) | **有** — Mirati DEFM14A(`0001140361-23-051002`)含股东 Q&A + Background,已缓存(未抽) | 0(电话会不存在);FAQ 待抽 |
| **D4** Boeing/Spirit | Spirit **1364885** / Boeing **12927** | **无** — 公告期 425 为合并协议/新闻稿,无 operator/分析师 Q&A | 有两类:**员工沟通 FAQ**(425 `0001104659-24-080712`,2024-07-18,已缓存)+ 股东 S-4/委托书(Spirit DEFM14A `0001193125-24-283241`,2024-12-20,未抽) | 0 分析师问答;FAQ 型待抽 |

## 关键结论(诚实、有据)
1. **分析师电话会原生问答的覆盖,从 1 笔(D3)扩到 2 笔(D3+D5)。** D5 本轮新增 **5 条逐字分析师主问**,与 D3 结构平行(含一道监管题,与 D3 监管题可直接对照)。这是实打实的新材料,不是把累计数当新增。
2. **D1/D2/D4 在 EDGAR 上没有并购公告分析师电话会实录。** 不是"我没找到",而是逐一核对了双方 CIK 的 425 清单后确认:D1 收购方仅有 2017 旧案 425;D2 是现金+CVR 要约/一步并购;D4 公告期 425 均为协议/新闻稿/员工 FAQ。**我不会为凑数编造不存在的电话会问答。**
3. **D1/D2/D4 仍可得的是 FAQ 型问答**(D2 委托书股东 Q&A、D4 员工 FAQ + 股东委托书),与 D3/D5 的"分析师电话会问答"**类别不同**。本轮**未抽取**这些 FAQ 型问题,避免在大体量委托书(D2 达 2.76MB)里赶工出错;列为下一步。
4. `0001104659-23-034743`(manifest 记为 D1 `deal_id`)经核验是 **D1 的公告 8-K**(含合并协议 ex2-1、新闻稿 ex99-1),**不是委托书**——与 D3 一样,manifest 的 deal_id 是"首个公告申报"。D1 真正的 DEFM14A 本轮**未定位**,列为待办。

## D5 本轮 5 条分析师主问(逐字,来源 `0001193125-24-204544`)
- `NQA_D5_CALL_LP_MANDATE` Lucas Pipes(B. Riley)→ Jimmy Brock(+Paul Lang):合并后是资本回报还是推动行业整合?
- `NQA_D5_CALL_LP_DIVEST` Lucas Pipes → Jimmy Brock(+Paul Lang):有无非核心/重复资产可剥离优化?
- `NQA_D5_CALL_KJ_REG` Katja Jancic(BMO)→ Jimmy Brock:监管上是否预见问题?(与 D3 监管题平行;管理层"不便揣测")
- `NQA_D5_CALL_KJ_RATIONALE` Katja Jancic → Paul Lang(+Deck Slone):对 Arch 一方的合并理由(此前 met 占比是优势)?
- `NQA_D5_CALL_NM_SYNERGY` Nathan Martin(Benchmark)→ Mitesh Thakkar(+Deck Slone/Brock/Lang):港口/码头(CONSOL Marine Terminal、DTA)协同具体如何演化?

每条含 `question_verbatim` 与 `answer_verbatim`(按唯一锚点从实录切片,逐字),`printed_page`、`qa_order_on_call`、`phase`(均为"公告同日、at/post-announcement")。

## 下一步(需用户/GPT 定夺)
- **(a) 运行实验:** 把 D5 这 5 道(或先跑监管题 `NQA_D5_CALL_KJ_REG`)按 D3 的 4 条件×2 重复跑一遍——这会**调用 gpt-6.1-sol(READ)**,属模型调用;按护栏我**不自行扩张预算**,请确认是否运行、跑几道(每道 8 次调用)。
- **(b) 抽 FAQ 型问答:** 从 D2 Mirati DEFM14A、D4 员工 FAQ/股东委托书、D1 DEFM14A(待定位)逐字抽 3–5 道 FAQ 型问题,归为与分析师问答不同的子类。
- **(c) 定位 D1 真正的 DEFM14A**(US Xpress CIK 923571),补齐 D1 的委托书材料。

## 已检索何处(可追溯)
- CIK 解析:`company_tickers.json`(在册公司)+ `cik-lookup-data.txt`(含退市,权威)。
- 425/委托书清单:`data.sec.gov/submissions/CIK##########.json` 逐实体筛 `form==425 / DEFM14A`。
- 文档正文:`www.sec.gov/Archives/edgar/data/<CIK>/<acc>/<doc>.htm`,全部经缓存与 SHA256(见 `sources.jsonl`)。
