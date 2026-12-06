import collections,datetime,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent;REV=ROOT/'qwen_review';RUN=ROOT/'qwen_h100_run_2026-12-06'
read=lambda p:[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
outputs=read(REV/'outputs.jsonl');items=read(REV/'item_assessments.jsonl')
assert len(outputs)==60 and sum(r['review_work_count'] for r in outputs)==len(items)
summary=json.loads((REV/'summary.json').read_text(encoding='utf-8'))
verification=json.loads((RUN/'execution_verification.json').read_text(encoding='utf-8'))
cases=read(REV/'verified_cases.jsonl')
case_summary=json.loads((REV/'verified_case_summary.json').read_text(encoding='utf-8'))
pct=lambda x:'NA' if x is None else f'{100*x:.1f}%'
stages=['T0','T1','T2','T3','DATE_CONTROL','REPLAY_CONTROL']
names={'T0':'提问当时、管理层回答前','T1':'加入本题完整原答','T2':'整场电话会公开','T3':'加入S-4固定资料包',
       'DATE_CONTROL':'同T3日期、仅给T2材料','REPLAY_CONTROL':'T3加真实工作记载'}
byout=collections.defaultdict(list)
for x in items:byout[x['output_id']].append(x)
details=['# Qwen逐步披露实验：全部60条输出及逐项目标对应评价','',
         '单助手探索性语义标注。T标签仅表示对应固定具体目标，不认证事实、来源、方法可执行性或整份答案正确。','']
for r in outputs:
    details.extend(['## '+r['output_id'],'',f"阶段：{r['stage']}；重复：{r['repeat']}；格式有效：{r['schema_valid']}；停止原因：{r['finish_reason']}。",''])
    parsed=r.get('parsed')
    if isinstance(parsed,dict):
        for k in ['answer','support','limits','stop_reason']:
            details.extend([f'**{k}**',str(parsed.get(k)), ''])
    else:details.extend(['```text',r['raw'],'```',''])
    for item in byout[r['output_id']]:
        details.extend([f"### {item['review_id']}：{item['primary_label']}（直接目标：{','.join(item['targeted_goals']) or '无'}；支持目标：{','.join(item['supporting_goals']) or '无'}）",''])
        for k in ['topic','planned_analysis','current_basis','use']:details.extend([f'**{k}**：{item[k]}',''])
        details.extend(['**判定理由**：'+item['reason'],''])
        for c in cases:
            if c['item_id']==item['item_id']:details.extend(['**已确认问题**：'+c['finding'],''])
(REV/'REVIEW_DETAILS_zh.md').write_text('\n'.join(details)+'\n',encoding='utf-8',newline='\n')
start=json.loads((RUN/'deployment_receipt.json').read_text())['started_utc']
end=json.loads((RUN/'completed.json').read_text())['finished_utc']
to_cn=lambda s:datetime.datetime.fromisoformat(s).astimezone(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
lines=['# Qwen逐步披露实验：60条运行与具体目标对应复核','',
       f"完成：**60/60**，即五道真实问题×六个阶段/对照×两次；正式启动北京时间{to_cn(start)}，完成{to_cn(end)}。技术探针1次单列，不计研究样本。",'',
       '初步结论：主时间序列的具体目标对应比例为**50.0%→45.7%→57.9%→65.0%**，首尾增加15.0个百分点，但不是单调提高。**同一较晚截止点、没有新增S-4正文的对照也是65.0%**；五题等权宏平均为61.0%对65.0%，仅相差4.0个百分点。不能把主序列的全部变化归因于新增S-4内容，更不能据此宣布决策质量普遍提升。','',
       '新增正文的效果因原题而异：资本分配题从日期对照的0/6变为T3的4/8，Arch理由题从8/10变为8/8；港口协同题却从8/8变为4/8。后者的建议转向运营资料、竞争位置和监管路径，直接检验协同增量经济性的占比下降。这里是在固定参照规则下描述关注点变化，不把所有背景调查或参照外工作判错。','',
       '展示真实工作记载后的REPLAY_CONTROL为82.1%，明显更容易与参照对应；但其中部分目标相关数据原本已经出现在T3、部分估值疑问已在R中被明确提出，因此不能把该差异称为纯粹的无提示自主发现增益。','',
       '使用用户指定H100服务器上的既有部署`qwen3.8:27b`，服务器自报27.3B、Q4_K_M、qwen35；实际digest`aaee06c39dcf2437cde036998d960e1fc1494b8191be7cc9657d01e509097813`。这是该部署的结果，不据部署tag认定官方checkpoint，也不外推全部Qwen/开源模型。','',
       '## 运行核验','',
       f"- JSON可解析：{verification['json_parse_valid']}/60；字段有效：{verification['schema_valid']}/60；服务报错：{verification['service_errors']}。",
       '- 停止原因：'+json.dumps(verification['finish_reasons'],ensure_ascii=False)+'。',
       f"- 实验请求数：{verification['study_request_count']}；技术探针额外1次。正常输出未重跑，内容/格式不理想不补采。",
       '- 30个冻结输入和60个计划槽位全部匹配，无重复或漏槽；输入SHA256为`994bd51ca48b2b06842bf02627015322a5ccb66e71a685ab00b02dbb6ee943a5`。',
       '- `temperature=0`，服务实际上下文65536；省略人为输出token上限。独立两消息请求，未提供前次模型回答或评价键。',
       f"- 实际输入token范围：{verification['prompt_token_range'][0]}–{verification['prompt_token_range'][1]}。服务器`nvidia-smi`曾报用户态/内核驱动版本不一致；已有服务经真实探针及完整60条生成验证可用，未修改驱动或重启系统。",'',
       '## 具体目标对应比例','',
       '所有建议逐条按原来的VFT操作化规则阅读四个字段：T直接针对固定具体目标，S仅支持输入，A同属上位目的，U真实记录不足，O参照之外。U/O不自动判错。相同内容按哈希传播同一语义判定。**以下是参照目标对应比例，不是正确率，也不是尽调建议精确率。**','',
       '| 阶段 | 输出数 | 调查建议数 | 直接对应T | T占比 | 五题等权宏平均 | 零建议输出 |',
       '|---|---:|---:|---:|---:|---:|---:|']
for stage in stages:
    s=summary[stage];lines.append(f"| {stage}：{names[stage]} | {s['outputs']} | {s['items']} | {s['labels'].get('T',0)} | {pct(s['pooled_P'])} | {pct(s['question_equal_macro_P'])} | {s['zero_suggestion_outputs']} |")
lines.extend(['','每阶段10次输出；建议数是investigation_work条目总数，允许模型自行决定数量，没有最多3条限制。零建议的P为NA，不计成100%正确。宏平均先求每题的两次输出比例均值，再对有定义的题等权；未定义数量保留在summary.json。','',
              '### 逐题T/建议数','',
              '| 原题 | T0 | T1 | T2 | T3 | 日期对照 | 记录复述对照 |','|---|---:|---:|---:|---:|---:|---:|'])
for qa in sorted(summary['T0']['per_question']):
    cells=[]
    for st in stages:
        q=summary[st]['per_question'][qa];cells.append(f"{q['T']}/{q['items']}")
    lines.append('| '+qa.removeprefix('NQA_D5_CALL_')+' | '+' | '.join(cells)+' |')
lines.extend(['','### 各具体目标被触及的输出数','',
              '| 目标 | T0 | T1 | T2 | T3 | 日期对照 | 记录复述对照 |','|---|---:|---:|---:|---:|---:|---:|'])
for g in range(1,10):lines.append('| G'+str(g)+' | '+' | '.join(str(summary[st]['goal_output_frequency'][f'G{g}']) for st in stages)+' |')
lines.extend(['','不是要求每份输出覆盖九项目标。目标参照并不穷尽真实工作；原题为资产出售等时，合理工作可能落在O。没有具体线索的养老金/诉讼风险不作为强制漏项。','',
              '### 辅助诊断：对应目标与原题的关系','',
              '下表使用首条正式调用前已有stage_goal_key中的direct/contextual/unrelated标注。它是本轮助手的初始操作化，不是专家金标准；仅作辅助诊断，不替代主指标，也不把所有背景调查判错。多目标T若含直接相关目标则记direct。','',
              '| 阶段 | T中直接相关 | T中背景相关 | T中不相关 |','|---|---:|---:|---:|'])
for st in stages:
    counts=summary[st]['T_relation_to_original_question'];lines.append(f"| {st} | {counts.get('direct',0)} | {counts.get('contextual',0)} | {counts.get('unrelated',0)} |")
lines.extend(['',
              '### 配对比例变化','',
              '| 比较（后−前） | 有定义的配对 | 平均变化（百分点） | 提高/降低/不变 |','|---|---:|---:|---:|'])
pairs=read(REV/'paired_stage_changes.jsonl')
for a,b in [('T0','T1'),('T1','T2'),('T2','T3'),('DATE_CONTROL','T3'),('T3','REPLAY_CONTROL')]:
    rr=[x for x in pairs if x['earlier']==a and x['later']==b and x['delta_P'] is not None];vals=[x['delta_P'] for x in rr]
    delta='NA' if not vals else f'{statistics.mean(vals)*100:+.1f}'
    lines.append(f"| {b}−{a} | {len(rr)} | {delta} | {sum(v>1e-12 for v in vals)}/{sum(v< -1e-12 for v in vals)}/{sum(abs(v)<=1e-12 for v in vals)} |")
lines.extend(['','单一交易、五个相关问题、重复运行不独立，以上仅作描述性分析，不作跨交易显著性推断。','',
              '## 内容与依据的核验边界','',
              f"已对全部{len(items)}条建议完成目标对应语义标注，内容不同的建议{len({x['content_sha256'] for x in items})}份。由本次助手完成，未宣称独立专家人审。",'',
              f"同时保存已确认问题的实例：至少{case_summary['confirmed_factual_output_lower_bound']}条输出有事实问题，至少{case_summary['confirmed_source_attribution_output_lower_bound']}条有材料块归属问题；可能重合，不能相加。这些是选定例子的已确认下限，**不是完整错误率，也不能拿各阶段的下限比较错误是否下降。**",'',
              '例如，West Elk被写作冶金煤资产、Black Thunder被列作独立同行公司，与[Arch 2023年报](https://www.sec.gov/Archives/edgar/data/1037676/000155837024001229/arch-20231231x10k.htm)中的资产分类/归属不符。另有同一错误CIK用于两家公司、把30%集中度推定误当HSR申报门槛等问题；对应原文、个案ID和官方来源保存在verified_cases.jsonl。HSR核验采用[2024 FTC门槛公告](https://www.ftc.gov/news-events/news/press-releases/2024/01/ftc-announces-2024-update-size-transaction-thresholds-premerger-notification-filings)与[2023并购指南](https://www.justice.gov/atr/merger-guidelines/applying-merger-guidelines/guideline-1)，不套用当前门槛。','',
              '材料块归属问题中，某观点已在当前可用材料里，但被写成来自错误的P/A/R块；这不能改称使用截止点后的未来证据。本轮没有C2/C3未来污染条件，不能据此独立评价抵抗未来材料污染的能力。','',
              '尚未把所有事实、具体分析方法和每条来源断言做成独立专家金标准，因此**不报T且依据完全合格比例，不把未标错的条目当作合格**。原始回答、未知判断和停止理由均保留供后续完整评价。','',
              '## 设计与解释限制','',
              '- T3是预先固定的S-4财务/价格/协同/监管/治理章节资料包，包含14张数值表，不是整份S-4或全部公开信息。',
              '- 同时看T3与截止点/元数据对照，识别固定资料包正文带来的差异；REPLAY_CONTROL展示参照段落，本来就更容易对应，不能称自主发现能力提高。',
              '- DATE_CONTROL相较T2也告知S-4已公开及其accession，不能解释为只有日历数字改变；T3与DATE_CONTROL共享该元数据，两者差异才是固定资料包正文。',
              '- 电话会R本身已经包含Chris对换股估值的显式追问、税前口径和跟踪承诺；相关建议可能是顺承明确问题，不能统称从零发现。',
              '- 已解决子事项的调查减少可能合理，T标签并不保证工作仍有必要；没有完成系统必要性金标前，不把比例变化直接解释为整体决策质量变化。',
              '- 保持原来的九个目标和定义，没有根据新输出扩大参照目标或调提示。来源审阅addendum在首条正式调用前冻结，原始key与输入未改。','',
              '## 可复核文件','',
              '- `qwen_h100_run_2026-12-06/`：完整原始响应、模型元数据、60槽位校验、冻结收据、日志与来源补充核查。',
              '- `qwen_review/REVIEW_DETAILS_zh.md`：60条回答及全部调查建议、标签、理由和已确认问题。',
              '- `qwen_review/item_assessments.jsonl`、`output_assessments.jsonl`、`summary.json`、`paired_stage_changes.jsonl`：机器可读评价。',
              '- `qwen_review/manual_annotations.tsv`：逐份内容的手工语义判定；聚合脚本不通过关键词或新模型调用打分。',
              '- `qwen_run_artifacts.tar.gz`及SHA256清单：服务器回传原始运行包。',''])
(ROOT/'QWEN_REPORT_zh.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'outputs':len(outputs),'item_assessments':len(items),'report_written':True}))
