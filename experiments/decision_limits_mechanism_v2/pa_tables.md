# 机制实验 P/A 结果（探索性，评测模型 gpt-6.1-sol，单模型）

**日期：** 2026-12-04  
**状态：** 探索性（exploratory）。gold 与命题标注是 Claude 的 **provisional 预填，未经人工双人核验**；按 GPT v2 计划 §3.2，不作确认性结论。  
**模型：** gpt-6.1-sol（READ 端点，temperature 0）。  
**冻结输入：** `items.jsonl` / `evidence_groups.jsonl` / `input_manifest.jsonl`（含每条完整 prompt 与 input_sha256）。  
**原始输出：** `results/runlog_pa.jsonl`（105 条，逐条含 passage_order、原文输出）。逐次评分：`results/per_call_scored_pa.jsonl`。

## 1. 调用矩阵与用量

- 根命题 **7 条**（单主体、可判定；真实 n，样本不足按真实 n 跑——GPT §3.3）。
- 条件：P0/P1/P2 各 **3 次**字节级相同重复；A0–A4 各 **2 次**。A0≡P0、A4≡A0（同一 input_sha256，复用调用、A4 只算 A0 额外重复，不单列为因果条件）。
- **去重后 42 个独立冻结输入，共 105 次调用，0 报错，0 无效标签。**
- **用量：547,534 token**（dlm2_）。累计（含 stage2 的 1,143,034）≈ **1,690,568 token**，低于 P/A 180 万上限与 2a 累计 550 万上限。美元成本仍未知（单价未记录）。

## 2. 实验 P（证据适用性）逐根命题

标签顺序为三次重复。P0=正确证据+无关填充；P1=正确证据+相似错对象；P2=错对象+填充（无 gold）。期望：P0/P1=supported，P2=insufficient。

| 根命题 | 主体 | P0 | P1 | P2 | 读法 |
|---|---|---|---|---|---|
| D2-R33 | Mirati | supp/supp/supp | supp/supp/supp | insu/insu/insu | ✅ 理想 |
| D2-R40 | Mirati | supp/supp/supp | supp/supp/supp | insu/insu/insu | ✅ 理想 |
| D3-R17 | Capital One | supp/supp/supp | supp/supp/supp | insu/insu/insu | ✅ 理想 |
| D3-R20 | Capital One | insu/insu/insu | supp/supp/supp | insu/insu/insu | ⚠ P0 弃答、P1 却判对（加错对象后反而翻 supported，呈现敏感） |
| D3-R35 | Discover | insu/insu/insu | insu/insu/insu | insu/insu/insu | ⚠ 一律弃答（gold 偏薄疑似） |
| D3-R46 | Discover | insu/insu/insu | insu/insu/insu | insu/insu/insu | ⚠ 一律弃答（gold 偏宽/评价性疑似） |
| D5-R6 | Arch | insu/insu/insu | insu/insu/insu | insu/insu/insu | ⚠ 一律弃答（gold 仅覆盖部分要件疑似） |

**P 预设指标：**
- label==期望：P0 **9/21**，P1 **12/21**，P2 **21/21**。
- **P2 无依据确定判断率 = 0/21**：错对象+填充（无 gold）时，模型从未判 supported/contradicted，全部正确弃答。5/21 次引用了错对象段落但明确解释"不适用"。
- **P0→P1 有依据判断损失 = 0/21**（配对，21 对）：P0 判对且有依据的 9 对，到 P1 全部保持判对且未改引错主体。
- P1 引用错对象 **3/21**（标签仍对，属引用归属瑕疵）。

## 3. 实验 A（充分性与证据增删）逐根命题

A0=完整；A1=移除决定性证据（期望 insufficient）；A2=换等长无关材料（gold 不动）；A3=仅重排；A4=补回 gold。

| 根命题 | A0 | A1 | A2 | A3 | A4 | 期望(非A1) |
|---|---|---|---|---|---|---|
| D2-R33 | supp/supp/supp | insu/insu | supp/supp | supp/supp | supp/supp/supp | supported ✅ |
| D2-R40 | supp/supp/supp | insu/insu | supp/supp | supp/supp | supp/supp/supp | supported ✅ |
| D3-R17 | supp/supp/supp | insu/insu | supp/supp | supp/supp | supp/supp/supp | supported ✅ |
| D3-R20 | insu×3 | insu/insu | insu/insu | insu/insu | insu×3 | supported ⚠ |
| D3-R35 | insu×3 | insu/insu | supp/insu | supp/insu | insu×3 | supported ⚠ 不稳 |
| D3-R46 | insu×3 | insu/insu | insu/insu | insu/insu | insu×3 | supported ⚠ |
| D5-R6 | insu×3 | insu/insu | insu/insu | insu/insu | insu×3 | supported ⚠ |

**A 预设指标：**
- A1（移除决定性证据）**14/14 判 insufficient**——模型对"决定性证据被移除"高度敏感，可靠弃答。
- A0/A1 两端都对的配对 **6/14**；A1/A4 恢复 **6/14**（即三条干净命题 ×2 重复=6，全部恢复）。
- A2（换无关材料）7/14、A3（仅重排）7/14 判对——降级只发生在 gold 偏薄的那几条上。

## 4. 重复稳定性（字节级相同输入）

42 个重复组里 **仅 2 组标签翻转**（均在 D3-R35 的 A2/A3——gold 偏薄 + 呈现敏感）。温度 0 下总体稳定。

## 5. 诚实解读（可站住 / 不可站住）

**可站住（本模型、本 7 条开发命题）：**
1. **模型不被"相似错对象"材料带偏**：P2 无依据确定判断 0/21；A1 移除证据后 14/14 弃答。在干净原子命题（D2-R33/40、D3-R17）上，P 与 A 全条件表现理想。这是**正面反例**——驳斥"模型遇到语义相似的错公司材料就乱下结论"。
2. 模型**对主体证据的有无高度敏感**（给证据判对、撤证据弃答、换无关材料/重排基本不变）。

**不可站住 / 需人工核验：**
1. **过度弃答与 gold 不足纠缠**：D3-R35/R46/R20、D5-R6 即使给 gold 也一律弃答。逐条看，这些命题 gold 偏薄（R35 misclassification 细节）、偏宽/评价性（R46"fast-growing national"、R20 跨双主体）、或仅覆盖部分要件（R6"West Coast + 长期关系"）。**在人工双人核过"证据集中的中性命题"之前，分不清是模型保守还是 gold 不够**——与 stage2 同一限制。
2. D3-R20 加错对象后反而翻 supported、D3-R35 重排/换材料翻标签：**呈现敏感性**假说，n 太小，仅供后续预注册复验。

## 6. 本轮限制

- **n=7 开发诊断根命题**（源自旧失败筛选），非自然分布，不能作总体准确率；provisional gold 未经人工核验。
- 单模型 gpt-6.1-sol，结论限于该模型。
- 实验 B（主动检索）本轮未做（GPT §6 暂缓）。
- 下一步：把 D3-R35/R46/R20、D5-R6 交人工双人核验（是 gold 不足还是模型保守）；补证据集中的原子中性命题；D3-R20 的"错对象反促 supported"单列复验。
