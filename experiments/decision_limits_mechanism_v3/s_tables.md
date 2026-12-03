# 实验 S 结果（判定标准稳定性，探索性，评测模型 gpt-6.1-sol 单模型）

**日期：** 2026-12-04　**状态：** 探索性。gold 与期望标签是 Claude 的 **provisional 预填，未经人工双人核验**（`adjudication_blind.jsonl` 待人审）；按 §5.1 不作确认性结论。
**模型：** gpt-6.1-sol，READ 端点，temperature 0。**144 次调用，144 条全部解析成功，0 最终报错，0 空标签。**
**用量：** dls_ **716,572 token**（含 14 次瞬时重试，均恢复）；累计（stage2 1,143,034 + 机制 v2 547,534 + S 716,572 + ping 49）= **2,407,189 token**，低于 S 的 100 万上限与 2a 累计 550 万上限。美元成本未知（单价未记录）。

## 1. 同输入不一致（主指标，字节级相同输入）

- 48 格、每格 3 次，**44/48 格完全稳定**；平均每格翻转率 **0.056**。
- **发生翻转的 4 格全部是 D3-R17 的 C1**（见下），其余 roots（含 3 个诊断 root）**零翻转**。

## 2. 逐 root × 命题版本 × 规则 × 证据（modal 标签；3 次全列见 `root_paired_summary.json`）

### 诊断层（v2 曾过度弃答的三条）
| root | C0·R0 | C0·R1 | C1·R0 | C1·R1 | 读法 |
|---|---|---|---|---|---|
| D3-R35 | sup E0/E1 | sup E0/E1 | **insu→sup**(E0→E1) | **insu→sup**(E0→E1) | 窄事实稳 supported；宽命题在补入真实合规审查材料后干净地 insuf→support |
| D3-R46 | sup E0/E1 | sup E0/E1 | insu E0/E1* | insu E0/E1* | 窄事实（存款 61.9→70.5B）稳 supported；"fast-growing/national"无阈值，稳弃答（*探索性） |
| D5-R6 | sup E0/E1 | sup E0/E1 | insu E0/E1* | insu E0/E1* | 窄事实（太平洋+墨西哥湾码头）稳 supported；"longstanding relationships"无证据，稳弃答（*探索性） |

**三条诊断 root 的窄事实 C0 全部稳定判 supported**——正是 v2 里"即使给 gold 也弃答"的那三条。把命题换成证据里可逐字核验的窄事实后，过度弃答消失。

### 对照层
| root | C0·R0 | C0·R1 | C1·R0 | C1·R1 | 读法 |
|---|---|---|---|---|---|
| D2-R33 | sup | sup | sup | sup | 全稳 supported ✅ |
| D2-R40 | sup | sup | sup | sup | 全稳 supported ✅ |
| D3-R17 | **sup（E0），insu（E1）** | **insu×3** | **翻转 2/3 对** | **翻转 2/3 对** | ⚠ 唯一不稳的 root；gold 是风险因素语体 |

## 3. 预冻结指标汇总（`score_s.py`）

| 指标 | 结果 |
|---|---|
| ① 同输入不一致：平均每格翻转率 | **0.056**；翻转仅 4 格，全在 D3-R17·C1 |
| ① R1−R0（同 root,C,E 配对） | **R1 未降低翻转**：D3-R17·C1 在 R0/R1 下都翻 2/3；且 R1 令 D3-R17·C0 由 supported→insufficient。其余本就零翻转 → R1 近零效应、局部更保守 |
| ② 语义正确性（38 可裁决格，provisional） | modal==期望 **34/38**；4 次不必要弃答**全在 D3-R17**；**过度接受 0/48** |
| ③ 有效补证 E0→E1 | D3-R35·C1 在 R0、R1 下均 insufficient→supported（真实材料补齐缺失要件）；对照层 E0/E1 保持 supported |
| ④ 引用逐字命中 | **259/260**；模型自报要件状态与其标签一致 **144/144** |

## 4. D3-R17 为什么不稳（诚实诊断）

D3-R17 的两段 "gold" 是**风险因素语体**：
- "We have substantially migrated all aspects of our core information technology systems ... **If we fail to** ..."（IT 迁移是事实，但嵌在风险警告里）；
- "**Hiring, training and retaining** qualified compliance and legal personnel ... **is diff[icult]**"（讲招募合规人员"很难"的风险，而非"已投资于合规能力"）。

所以"Capital One 已投资于技术、风险管理与合规能力"只有**间接/薄弱支撑**。模型在 supported 与 insufficient 间来回，是对**证据本身歧义**的合理反映，不是纯随机。**结论：D3-R17 不应算"干净对照"，其 gold 需人工重判。**

## 5. 诚实解读（可站住 / 不可站住）

**可站住（本模型、本 6 条开发命题，探索性）：**
1. **窄的、可逐字核验的事实 → 稳定且正确**：三条诊断 root 的 C0 全部 supported×3；**v2 的"过度弃答"主要是命题过宽 / stage2 gold 与宽命题不匹配的测量问题**，不是模型读不懂事实。保留这一正面证据。
2. **模型不虚构支持**：过度接受 **0/48**；对无阈值（fast-growing/national）或无证据（longstanding relationships）的宽命题稳定弃答；仅在补入真实材料后（R35·C1 E1）才转 supported。
3. **不稳定集中在证据歧义处**（D3-R17 风险因素语体），不在"事实清楚"处——提示问题在**任务定义/概念边界与 gold 质量**，而非模型事实判断。

**不可站住 / 需人工核验：**
1. **R1（显式要件清单）未降低波动**，且令 D3-R17·C0 由 supported 转 insufficient——**H2 本轮不成立**，只报近零/略偏保守效应，不宣称"明确标准能修复机制"。
2. D3-R17 的 gold 为风险因素语体，是否充分须人工裁决；在此之前 4 次不必要弃答不能算模型能力失败。
3. n=6 开发诊断命题，非自然总体；单模型；provisional gold 未人审。不做显著性、不做总体缺陷宣称。H3（标准清楚+证据经核验仍稳定失败）**本轮无干净证据**。

## 6. 对应 GPT §7 决策分支
- **"修正标注后异常消失 → 主要是测量问题，保留正面证据"**：对 D3-R35/R46/R6 成立。
- **"宽命题波动、窄命题稳定 → 任务定义/概念边界重要"**：对 D3-R17·C1、R46/R6·C1 成立。
- **"R1 降低波动并改善正确性"**：**不成立**（R1 近零效应）。
- 下一步建议：人工双人核验 D3-R17 的风险因素 gold 与三条诊断 C1 的歧义；不追逐同题失败；实验 B（主动检索）仍暂缓。
