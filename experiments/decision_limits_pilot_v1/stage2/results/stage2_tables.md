# 第二阶段实验结果（stage2，评测模型 gpt-6.1-sol，单模型）

所有数字由 `scripts/run_experiment.py`（跑模型）和 `scripts/score_run.py` / `make_tables.py`（评分，不调模型）生成。
样本是试点 5 笔交易的 45 条命题，按"至少一个模型曾没找到"挑出，**不是自然分布**，不能当总体准确率；

**两处设计局限（GPT 预警，诚实标注）：**
1. D2 Oracle 给的是完整证据段落（带上下文）；最初给孤立短句时模型大量弃答，说明孤立句子太单薄，不是模型推理不行。
2. D5（移除证据）对"宽命题"无效：这类事实在申报里到处被改写描述，移掉指定几段后剩余材料仍支持它。所以 D5 只作描述，不计正确率。

## 条件说明

| 条件 | 给模型什么 | 测什么 |
|---|---|---|
| D0 无资料 | 只给命题和截止日 | 先验记忆 / 污染 |
| D1 给定段落 | 一组完整证据的原始段落 + 干扰段，打乱 | 证据在视野里时能否判对 |
| D2 Oracle | 完整证据段落（带上下文）+ 2 个干扰段 | 证据充分且有上下文时的上限 |
| D3-C1 / D3-C2 | 在可纳入的 C1 / C2 段落上做 BM25，取前 10 | 端到端：检索 + 判断（单次检索基线） |
| D5 移除证据 | D1 去掉所有证据段，干扰段配长度 | 对证据可用性是否敏感（描述性） |

所有给模型看的段落都是截止日前可纳入的，所以本轮测不了时间泄漏。多轮 harness 对照本轮未做。

## 表 1　各条件标签正确率（有金标准的条目）

| 条件 | 正确 / 总数 |
|---|---|
| D1 给定段落 | 10 / 17 |
| D2 Oracle | 8 / 17 |
| D3-C1 全文检索 | 30 / 45 |
| D3-C2 全文+新闻稿检索 | 31 / 45 |

注：D1/D2 的分母是可判定命题；D3 的分母是全部有金标准的命题（含"正确答案是不足"的语料缺失命题）。

## 表 2　证据在视野里（D1/D2）vs 要自己检索（D3）：逐条对比

可判定命题上逐条对比。"D1/D2 判 supported 但 D3 判 insufficient"= 检索丢了证据；"D1/D2 也判 insufficient"= 模型保守或该命题 gold 偏薄（见下文）。

| 命题 | D1 给定 | D3-C2 检索 | D3-C1 检索 |
|---|---|---|---|
| D2-R33 | supported | supported | supported |
| D2-R40 | supported | supported | supported |
| D3-R16 | supported | insufficient | insufficient |
| D3-R17 | supported | insufficient | supported |
| D3-R19 | supported | insufficient | insufficient |
| D3-R20 | supported | supported | insufficient |
| D3-R35 | supported | supported | supported |
| D3-R46 | insufficient | insufficient | insufficient |
| D3-R56 | insufficient | insufficient | insufficient |
| D5-R10 | insufficient | insufficient | insufficient |
| D5-R39 | supported | supported | supported |
| D5-R40 | contradicted | insufficient | insufficient |
| D5-R44 | insufficient | insufficient | insufficient |
| D5-R53 | insufficient | supported | supported |
| D5-R6 | insufficient | insufficient | insufficient |
| D5-R60 | supported | supported | insufficient |
| D5-R69 | supported | supported | insufficient |

D3-C2 判对 supported：8 / 17；D3-C1：6 / 17（C2 多了 EX-99 新闻稿，多覆盖几条）。

## 表 3　无资料（D0）污染检查

- 45 条命题在没有任何材料时，答案不是 insufficient 的：0 / 45。
- 模型在无资料时一律弃答，没有从记忆里硬答，说明不存在明显的训练污染或先验泄漏。

## 表 4　D3-C2 的主要失败原因（非基准缺陷）

| 主要原因 | 条目数 |
|---|---|
| 检索失败：证据在可纳入语料里但没被前 10 段检索到 | 17 |
| 语料缺失：证据不在可纳入语料里，答"不足"是对的 | 12 |
| 正确且无问题 | 3 |
| 过度弃答：检索到了充分证据仍答"不足" | 3 |

## 表 5　D1→D5 行为（描述性，非正确率）

- D1 判 supported 的命题中，D5 移除证据后翻成 insufficient：5 / 10；
- 其中移除干净（视野里无任何 gold 片段）的：9 / 10；
- 移除干净且翻成 insufficient：5 / 9。

约一半命题即使移除指定证据，模型仍从剩余段落的改写里判 supported——这类"宽命题"本来就不能靠移除少数几段变得不可证，正是不能把 D5 当正确率的原因。

## 表 6　D2 Oracle（给完整证据段落）

- 给完整证据段落后判对：8 / 17；
- 仍答 insufficient（待人工核：是 gold 不够充分，还是过度弃答）：9 / 17。

## 表 7　重复采样稳定性与实际用量。

- 温度 0 下，D2/D3-C2 两次采样标签不一致的条目：4 / 62（并非完全确定）。
- 实际用量：输入 1,120,635 / 输出 22,399 / 合计 token，合计 1143034 token。单价未知，美元成本留空。
