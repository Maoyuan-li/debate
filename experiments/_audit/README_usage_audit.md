# 逐调用用量审计(GPT 7e012af 审阅第 4 条)

2026-12-05,**纯离线、零模型调用**。GPT 在审阅快照 7e012af 上访问 `data_v06_pilot/usage.jsonl` 返回 **404**,
无法独立核实服务计量、实际模型版本。原因是:`usage.jsonl` 在 Codex 工程目录 `data_v06_pilot/` 下,**从不提交进
debate 仓库**(它随每次调用增长、且属运行侧日志)。本文件把本会话两个实验的逐调用用量**导出到仓库**,供核验。

## 文件
`usage_audit_dlnqa_dlscope_7e012af.jsonl` —— 29 行,每行一次真实调用,按时间排序。

## 字段与来源(诚实标注)
- `t` / `endpoint` / `model_returned` / `purpose_run_id` / `error` / `prompt_tokens` / `completion_tokens` /
  `reasoning_tokens` / `total_tokens`:**直接来自** `data_v06_pilot/usage.jsonl` 的对应行(逐行拷贝,未改数值)。
- `request_params_from_code`(temperature=0,max_tokens):**来自代码,不是日志**——日志没记请求参数。max_tokens:
  范围实验 strict(`run.py`)与 loose(`loose_probe.py`)均 600,native-QA(`build_run_nqa.py`)900。
- **没有 provider request_id / run_id:** 日志未捕获服务端请求 ID,故以 `purpose_run_id`(每次调用唯一的 purpose
  串)充当运行标识。**不编造** request_id。

## 核对总量(与自报一致)
| 实验 | 调用数 | 计量 total_tokens | 实际返回模型 | 报错 |
|---|---|---|---|---|
| dlscope_(证据范围) | 21 | 16,272 | gpt-6.1-sol | 0 |
| dlnqa_(原生QA) | 8 | 13,926 | gpt-6.1-sol | 0 |
| **合计** | **29** | **30,198** | gpt-6.1-sol | 0 |

- 两项之和 30,198 与 GPT 审阅里记的 16272+13926=30198 一致。
- **实际返回模型全部是 gpt-6.1-sol**(回应 GPT"未独立核实模型实际版本"):本审计确认 `model_returned` 字段 29/29
  都是 gpt-6.1-sol,与请求端点 READ 的默认一致。
- 仍需 GPT/用户知悉的局限:这是**运行侧自记日志**,不是服务商账单;token 为服务返回的 usage 字段,未与账单交叉核对。
