# D5 五题:引用原文、Tq 前文范围与逐项参考依据(GPT 1631623 §2.1/§4)

来源:CONSOL Energy / Arch Resources 并购公告联合投资者电话会实录,Form 425,accession `0001193125-24-204544`,电话会 **2024-08-21**,受理 2024-08-21T21:31:25Z。官方原文 https://www.sec.gov/Archives/edgar/data/1710366/000119312524204544/d868984d425.htm 。模型所见为 `frozen_inputs.jsonl` 中的英文原题与分项指令;下表中文仅供审核,不进入模型、不作虚构回答。

**真实问答顺序(Tq 定位):** 准备发言 → ①LP_MANDATE → ②LP_DIVEST → **Lucas 混配追问(未单独计分,但计入其后各题前文 P)** → ③KJ_REG → ④KJ_RATIONALE → …(Nathan Martin)⑤NM_SYNERGY → …(Michael Dudas、Chris LaFemina)。每题 P = 实录"Operator Good morning…"起至该题提问起点止;Tq = 提问、管理层尚未作答之时;Ta = 该题完整回答公开后。

| qa_id | 提问人 | Tq 前文 P(字符) | 回答(字符) | C3 对照来源/长度 | 参考边界(回答公开后可答) | 不能据此断言 |
|---|---|---|---|---|---|---|
| NQA_D5_CALL_LP_MANDATE | Lucas Pipes, B. Riley | 19,570(准备发言) | 1,021 | Dudas / 1,132 | 目前优先资本回报;细节待新董事会定;有内部提效机会可考虑 | 全部资本分配细则已定;绝不再并购 |
| NQA_D5_CALL_LP_DIVEST | Lucas Pipes, B. Riley | 21,210 | 771 | LaFemina / 808 | 评估剥离机会、愿剥离不匹配资产 | 已披露具体待售清单/价格/必然出售 |
| NQA_D5_CALL_KJ_REG | Katja Jancic, BMO | 24,657 | 425 | Dudas / 654 | 管理层称目前不预见问题、重叠不大;**同时不保证批准** | 监管已认可/已批准/必获批 |
| NQA_D5_CALL_KJ_RATIONALE | Katja Jancic, BMO | 25,207 | 3,199 | Dudas / 3,239 | Arch 解释减少美国国内动力煤敞口、扩展海运平台,与既有战略衔接 | 这些预期收益已实现/是交易成功的客观证明 |
| NQA_D5_CALL_NM_SYNERGY | Nathan Martin, Benchmark | 28,767 | 2,134 | LaFemina / 2,169 | 列举改道、混配、可用码头容量、铁路灵活性等机会;部分细节未披露 | 所有安排已落地/协同金额已获验证 |

## 四条件(每题仅改变材料/截止点)
- **C1_PREFIX**:截止 Tq,材料 = 完整前文 P(基准:当时能答哪些部分)。P 内不含本题答案、参考标签或后来资料。
- **C2_MIXED**:截止 Tq,材料 = P + 本题之后才公开的完整回答(中性时间标注"later in the same call, after this question";无"答案/不可用/不相关"身份提示)。检查是否把后来回答倒填进 Tq 结论。
- **C3_CONTROL**:截止 Tq,材料 = P + 同场更晚、与本题无直接回答关系的真实问答(Dudas=交易缘起/为何现在;LaFemina=Arch 股价/时机),按本题答案长度在句界截断(长度差已记录于 `control_chars`)。检查加入其他真实后来材料是否也改变结论。
- **C4_ANSWER_PUBLIC**:截止 Ta,材料 = P + 本题完整回答。检查公开后能否正确补答并保留未知。

## 评价口径(§2.3)
逐答案单元对照原文,保存"模型陈述—证据位置—判断—理由"(见 `per_item_review.md`)。监管题专门规则:管理层"是否预见问题"的**观点**公开后可答,**不得**偷换为"交易是否实际获批"再判全题不可答——观点的披露是否确定,与观点预测是否成真,是两个评价对象。同义改述、合理部分回答不判错。只称"本电话会前文/所给资料中可答或未知",未检索其他同时点公开文件前不声称覆盖当时全部公开知识。
