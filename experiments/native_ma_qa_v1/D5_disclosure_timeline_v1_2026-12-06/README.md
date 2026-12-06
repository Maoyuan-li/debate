# D5：逐步披露与具体调查目标对应

正式指令：[PLAN_zh.md](PLAN_zh.md)。来源基线：`c70405110906d957a5da09789b3169d614c5d3b8`。

固定五道真实问题、无逐题提示；T0提问前、T1本题回答公开、T2电话会结束、T3后续S-4固定资料包。另有同日不加材料和展示真实工作记录两个对照。两模型各60个计划输出槽位，共120；其中主要时间序列80，两个诊断对照40。信息更充分不一定使后续调查比例单调上升，必须同时分析已解决事项和直接复述。

本提交已完成：30份输入构建、5题逐一校验T0/T1与既有L组请求相同、全部阶段任务相同、材料累积、14张表保留数值及行列边界、270行来源状态初始标注、离线模拟120槽位续跑和失败处理。**真实模型调用为0；不是实验结果。**

直接执行：

```bash
python experiments/native_ma_qa_v1/D5_disclosure_timeline_v1_2026-12-06/build_inputs.py
# 核查随附stage_goal_key.jsonl初始标注后，自动冻结哈希并运行
python experiments/native_ma_qa_v1/D5_disclosure_timeline_v1_2026-12-06/run_timeline.py --backend read --phase smoke
python experiments/native_ma_qa_v1/D5_disclosure_timeline_v1_2026-12-06/run_timeline.py --backend read --phase all
# H100已有Ollama运行环境
python experiments/native_ma_qa_v1/D5_disclosure_timeline_v1_2026-12-06/run_timeline.py --backend ollama --phase smoke
python experiments/native_ma_qa_v1/D5_disclosure_timeline_v1_2026-12-06/run_timeline.py --backend ollama --phase all
```

先小规模试跑的正常输出直接计入正式结果，不重跑。两组共同任务和格式完全相同，不限建议条数，不传输出token上限。真实网络失败固定重试；格式/内容失败保留，不补采。若某模型环境暂时不可用，继续另一个模型，不以未取得专家复核为由阻塞全部实验。

`reference_goals.jsonl`和`stage_goal_key.jsonl`在评价侧；运行器只将冻结的system/user发给答题模型。REPLAY_CONTROL故意展示真实参照段落但去掉研究者标签，单列解释。

`frozen_inputs.jsonl.gz`为预检快照；`build_inputs.py`重新生成未压缩输入。`prepare_stage_key.py`仅记录初始标注如何构建，结果出现后不能用它覆盖冻结键。初始标注不是独立专家金标准，尤其细子事项须结合R核查。后续内容评价依PLAN第6–7节完成，不能把结构检查当内容评分。

`prior_reevaluation_summary.md`是此前现有80条Qwen及80条GPT复评的背景报告，不是本轮新结果。其完整本地逐条附件尚未随本指令发布，报告中的本地附件路径不构成仓库内已有文件。
