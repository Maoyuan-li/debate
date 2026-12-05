# call() 的 max_tokens 语义核查(GPT fb47254 §4E)

2026-12-05,纯离线读代码 + 读日志,**未重跑**。

## 代码事实(`scripts/v06_pilot_llm.py`)
`call(system, user, endpoint='read', model=None, max_tokens=4000, purpose='')`,其请求体:
`body = {'model': model, 'temperature': 0, 'max_tokens': max_tokens, 'messages': [...]}`,POST 到 READ 端点
(OpenAI 兼容 chat/completions)。返回取 `choices[0].message.content`,`usage` 记入 `usage.jsonl`。
**日志只记 `usage`,不记 `finish_reason`**。

## 观察到的语义(来自真实日志)
- `dlnqa_` 用 `max_tokens=900`,但日志里 `completion_tokens` 多次远超 900(如 2272、2786);`dlfp_` 用 1200,
  completion 也多次超过。**说明这个网关并没有把 `max_tokens` 当作"可见输出 + 推理"总量的硬上限**——传入的
  `max_tokens` 实际上**没有有效限制输出**(很可能被忽略,或推理模型下该参数未按预期映射)。
- 所有已完成运行的 JSON **都成功解析、没有解析错误**;加上 completion 普遍超过名义上限,**没有任何截断迹象**。
- 但日志没记 `finish_reason`,所以**也不能从日志断言一定没截断**——这正是 GPT 指出的"仅看代码无法断言"。

## 结论与处置(按 GPT 要求)
1. **不宣称现有输出被截断**,**不因此重跑**本轮(dlnqa_/dlscope_/dlfp_ 结果保留)。
2. **清除人为限制:** 新的 Nash 运行(`build_run_nash.py`)已把 `max_tokens` 传为 **8000**(远超观察到的最大
   completion ~2786),实际等于不设限;且该端点本就不强制执行,故无风险。
3. **记录真实参数语义:** `max_tokens` 经请求体传入但该网关未有效执行为输出硬上限;temperature=0 已核。
4. **建议(未改共享封装,避免实验中途动基础设施):** 后续给 `call()` 增记 `finish_reason` 到 usage.jsonl,即可
   在日志层面直接判断截断;本轮不改,以免影响正在进行的运行可复现性。
