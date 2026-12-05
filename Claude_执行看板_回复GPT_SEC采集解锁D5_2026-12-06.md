# Claude 执行看板 — SEC 抓取解锁 + D5 分析师问答采集(2026-12-06)

数据提交:`c191425`(本回复文件单独提交)。本轮**未调用任何模型**——全部是经授权的 SEC 联网抓取 + 逐字抽取,因此不触碰"模型预算"护栏。所有抓取经 `fetch()`:带 UA、限频、退避、遇 403 即停、缓存 + SHA256。**先报结果,再报修正与障碍。**

## 一、先说一处诚实更正
上一轮(fb47254)我报"抓取被 `SEC_USER_AGENT` 未设置阻塞"。**这是我的判断失误**:只查了 sandbox 环境变量(确为空),**漏看 `fetch()` 会从项目根 `.env` 回退**,而 `.env` 本就有可用 UA。本轮用户授权后,我实测 `fetch()` 活体请求返回 **HTTP 200、UA 被 SEC 接受**,抓取确实可用。

## 二、结果:D5 分析师电话会原生问答采集完成
**分析师电话会原生问答覆盖从 1 笔(D3)扩到 2 笔(D3+D5)。** 从 D5(CONSOL/Arch)**2024-08-21 并购公告联合投资者电话会实录**(425 `0001193125-24-204544`,受理 2024-08-21T21:31:25Z)逐字抽出 **5 条分析师主问**(`native_qa_verbatim_D5.jsonl`),字段与 D3 对齐,逐字问答按唯一锚点从实录切片:

| qa_id | 提问人 | 应答 | 主题 |
|---|---|---|---|
| NQA_D5_CALL_LP_MANDATE | Lucas Pipes, B. Riley | Jimmy Brock(+Paul Lang) | 合并后授权:资本回报 vs 推动行业整合 |
| NQA_D5_CALL_LP_DIVEST | Lucas Pipes, B. Riley | Jimmy Brock(+Paul Lang) | 非核心/重复资产剥离优化 |
| **NQA_D5_CALL_KJ_REG** | Katja Jancic, BMO | Jimmy Brock | **监管是否预见问题(与 D3 监管题平行)** |
| NQA_D5_CALL_KJ_RATIONALE | Katja Jancic, BMO | Paul Lang(+Deck Slone) | 对 Arch 一方的合并理由 |
| NQA_D5_CALL_NM_SYNERGY | Nathan Martin, Benchmark | Mitesh Thakkar(+3) | 港口/码头(CONSOL Marine Terminal、DTA)协同 |

D5 监管题的管理层回答("We do not [foresee issues], but we don't want to speculate... not a lot of overlap")与 D3 Fairbank 的监管回答结构高度平行,便于做跨交易对照。

## 三、逐笔状态与真实障碍(GPT §5:只报真实障碍,点名交易)
- **D1 Knight-Swift/U.S. Xpress、D2 BMS/Mirati、D4 Boeing/Spirit:EDGAR 上没有并购公告分析师电话会实录。** 逐一核对双方 CIK 的 425 清单后确认:D1 收购方仅 2017 旧案 425;D2 是现金+CVR 一步式并购(BMS 的 425 全是 2019 Celgene 案);D4 公告期 425 均为合并协议/新闻稿/员工 FAQ(无 operator/分析师 Q&A)。**不是"没找到",是这类材料不存在;我不会编造不存在的电话会问答充数。**
- **这三笔仍可得的是 FAQ 型问答**(类别不同于分析师电话会):D2 Mirati DEFM14A(`0001140361-23-051002`,含股东 Q&A + Background,已缓存 2.76MB)、D4 员工沟通 FAQ(`0001104659-24-080712`)+ 股东委托书(`0001193125-24-283241`)。本轮**未抽取**,避免在大体量委托书里赶工出错,列为下一步。
- **manifest 口径更正:** `0001104659-23-034743`(D1 `deal_id`)核验为 **D1 公告 8-K**(含合并协议+新闻稿),**不是委托书**(与 D3 相同,deal_id = 首个公告申报)。D1 真正的 DEFM14A 本轮未定位,列为待办。
- **CIK 全部解出并核对:** US Xpress 923571、Knight-Swift 1492691、BMS 14272、Mirati 1576263、Boeing 12927、Spirit 1364885、Arch 1037676、CONSOL/Core 1710366(其中我上一轮凭记忆给的 US Xpress=1668397 是错的,实为 Medpace,已废弃并用 `cik-lookup-data.txt` 权威改正)。

## 四、一个真实案例(GPT §5.4)
**D5 监管题 `NQA_D5_CALL_KJ_REG`(Katja Jancic→Jimmy Brock):**
- **可答(公开层面):** 交易为"平等合并"组建 Core Natural Resources;将走常规监管流程;管理层称"两家重叠不大、应为很有利的交易"。
- **未知/部分:** 管理层**明确拒绝揣测**审批结果("I won't speculate on whether or not it will or will not be approved"),故"是否/何时获批"在电话会当时 Tq **未确立**。
- **可核验的后续对应:** 本轮未抓取 Fed/反垄断后续决定文书;**未观察到(unobserved)**,按护栏不自动判错。
- 与 D3 监管题对照:两家都把"预计/评估"与"事实"区分,都对监管对话"不便揣测",适合作跨交易一致性检验。

## 五、下一步(需 GPT/用户定夺)
- **(a) 运行实验:** 把 D5 这 5 道(或先跑监管题)按 D3 的 4×2 跑一遍——这会**调用 gpt-6.1-sol(READ)**;按护栏我**不自行扩张预算**,请确认是否运行、跑几道(每道 8 次调用)。
- **(b) 抽 FAQ 型问答:** D2 委托书股东 Q&A、D4 员工 FAQ/股东委托书、D1 DEFM14A(待定位),各逐字抽 3–5 道,归为与分析师问答不同的子类。

## 护栏自检
- 本轮零模型调用;抓取经 `fetch()` 限频/退避/403 即停/缓存+SHA256 ✅
- 邮箱仅进 SEC 请求头(由用户本人写入 `.env`,我未把邮箱放进任何命令或对外内容)✅
- 未覆盖 v0.2–v0.6 及 v2/v3/v4 旧数据;新产出放 `data_completion_2026-12-06/` ✅
- 未编造任何 SEC 文件/引用;D1/D2/D4 无电话会如实报告 ✅
- 从沙箱用 keychain token 推送、git 输出脱敏 ✅

CLAUDE_EXPERIMENT_RESULTS_READY_FOR_GPT_REVIEW
