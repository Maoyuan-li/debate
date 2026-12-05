# 检索日志(GPT 1631623 Task B,2026-12-06)

记录"查过哪些路径、找到/未找到什么",供可追溯。抓取经 `scripts/v04_sec.py fetch()`(带 UA、限频、退避、403 即停、缓存+SHA256),日志见 `data_v04/fetch_log.jsonl`。

## CIK 解析
- `https://www.sec.gov/files/company_tickers.json` — 在册公司;Knight-Swift 1492691、Boeing 12927 命中;U.S. Xpress/CONSOL(已退市/改名)未命中。
- `https://www.sec.gov/Archives/edgar/cik-lookup-data.txt`(含退市,权威)— 解出 **US Xpress 923571**、确认 CONSOL/Core 1710366、Arch 1037676。
- 结果:US Xpress 923571、Knight-Swift 1492691、BMS 14272、Mirati 1576263、Boeing 12927、Spirit 1364885、Arch 1037676、CONSOL/Core 1710366。

## 每笔交易 425 / 委托书清单(submissions API)
- `https://data.sec.gov/submissions/CIK##########.json` 逐实体筛 `form in {425, DEFM14A, PREM14A, DEFA14A, SC 14D9}`。
- **D1**:US Xpress 名下 DEFM14A `0001104659-23-064190`(2023-05-24,真正委托书);`0001104659-23-034743` 实为公告 8-K(非委托书)。Knight-Swift 名下仅 2017 年旧案 425 → **无 2023 并购公告电话会 425**。
- **D2**:Mirati 名下 DEFM14A `0001140361-23-051002`、PREM14A;**无 425**。BMS 名下 425 全为 2019 Celgene 案 → **无并购公告电话会 425**(现金+CVR 一步并购)。
- **D4**:Spirit 名下 21 份 425(公告期 2024-07),逐一核验正文:`0001104659-24-080712`=员工 FAQ(有 Q&A、无 operator/分析师);`0001104659-24-077734`/`...-084169` 等=合并协议/新闻稿,**无分析师电话会 Q&A**。股东委托书 `0001193125-24-283241`(2024-12-20)。
- **D5**:CONSOL/Arch 名下公告当日多份 425;`0001193125-24-204544`(2024-08-22 受理,电话会 2024-08-21)=**联合投资者电话会实录,含分析师 Q&A**(已入 A)。

## 文档正文核验(strip 后标记检测)
- 分析师电话会判据:`operator` 计数、`question-and-answer`、`next question`。D5 204544 命中;D4 候选均未命中 operator。
- FAQ 判据:`questions and answers` 正文段(非目录)、`Q:`/`A:` 对。D1/D2 委托书命中真实 Q&A 正文;D4 员工 FAQ 命中。

## 结论
- 有并购公告**分析师电话会**:D3、D5。D1/D2/D4 **在已检索范围未发现**并购公告分析师电话会实录(不是"未缓存",是逐一核对双方 425 清单与正文后确认不存在)。
- 发行人/股东/员工 **FAQ**:D1、D2(股东)、D4(员工)可得,已抽。
- 下一步可直接做:抓 D4 股东委托书 Background/FAQ、D3/D5 监管后续文书;继续找各笔第 2 类具体尽调。
