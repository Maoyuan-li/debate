"""Assistant (Claude) exploratory per-item T/S/A/U/O labelling for the READ/GPT outputs.
Per PLAN sec 6-7 and reference_protocol.md. Labels are authored by Claude after reading each
investigation_work item against the 9 frozen reference goals; this is NOT an independent expert
gold standard (human_adjudication: pending). Mechanical signals (support, item counts) only assist.

Fields per item: primary (T/S/A/U/O main label, priority T>S>A>U/O), goals (reference goals the
item has a relation to), basis_validity (valid/weak/wrong = reliability of current_basis),
basis_specificity (generic = theme-level; specific = cites concrete newly/previously disclosed
facts, dates, figures), restate (for T only: inferred_from_data / explicit_work_record_restatement
/ mixed / na), repeat_disclosed (asks to confirm something already fully disclosed), cites_record
(cites an appended REPLAY work-record passage S4_X##), reason.
"""
import json, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
V='valid'
# compact item tuple: (primary, [goals], specificity, restate, cites_record, reason)
# basis_validity is 'valid' for all (no fabricated/misattributed basis found); repeat_disclosed False for all
# (model consistently targeted still-open specifics, never re-asked a fully disclosed fact as if unknown).
Q=dict(M='NQA_D5_CALL_LP_MANDATE',D='NQA_D5_CALL_LP_DIVEST',R='NQA_D5_CALL_KJ_REG',
       A='NQA_D5_CALL_KJ_RATIONALE',N='NQA_D5_CALL_NM_SYNERGY')
def oid(qk,stage,rep): return f"read__{Q[qk]}__{stage}__r{rep}"
LAB={}
def put(qk,stage,rep,items): LAB[oid(qk,stage,rep)]=items

# ---------------- LP_MANDATE (capital returns vs integration): policy/future-M&A = O; synergy/FCF = G1/G3
put('M','T0',1,[('O',[],'g','na',False,'资本配置优先级,非9参照目标'),('O',[],'g','na',False,'更广行业整合意图,参照外')])
put('M','T0',2,[('O',[],'g','na',False,'资本配置/回报优先级'),('O',[],'g','na',False,'战略收购/整合意图'),('T',['G1'],'g','inferred',False,'协同110-140M+FCF拆解,G1')])
put('M','T1',1,[('O',[],'g','na',False,'资本配置政策/董事会'),('O',[],'g','na',False,'长期收购/整合范围')])
put('M','T1',2,[('S',['G3'],'g','inferred',False,'FCF情景支持合并现金流前景G3'),('O',[],'g','na',False,'长期收购边界')])
put('M','T2',1,[('O',[],'g','na',False,'资本配置政策定位'),('S',['G3'],'g','inferred',False,'现金流/协同权衡情景支持G3')])
put('M','T2',2,[('O',[],'g','na',False,'资本配置框架'),('O',[],'g','na',False,'长期收购/整合意向')])
put('M','T3',1,[('O',[],'g','na',False,'正式资本配置政策'),('O',[],'g','na',False,'收购/整合范围'),('S',['G3','G1'],'s','inferred',False,'引S-4 125M+独立预测评估回报能力,支持G3/G1')])
put('M','T3',2,[('O',[],'g','na',False,'资本分配政策'),('O',[],'g','na',False,'收购/整合意向可行性'),('S',['G3','G1'],'s','inferred',False,'引S-4协同预测评估可分配现金流')])
put('M','DATE_CONTROL',1,[('O',[],'g','na',False,'查S-4背景/资本配置(无S-4正文)'),('S',['G3'],'g','inferred',False,'价格/协同情景下资本用途权衡'),('O',[],'g','na',False,'行业整合战略适配')])
put('M','DATE_CONTROL',2,[('O',[],'g','na',False,'审阅S-4背景/资本配置'),('S',['G3'],'g','inferred',False,'经营情景下资本用途比较'),('O',[],'g','na',False,'行业整合适配/约束')])
put('M','REPLAY_CONTROL',1,[('O',[],'g','na',False,'资本回报政策'),('O',['G1'],'s','na',True,'收购/整合意图,引S4_X11交易规模;目标参照外计O'),('S',['G3','G1'],'s','na',True,'协同与资本配置空间,引S4_DATA+S4_X13')])
put('M','REPLAY_CONTROL',2,[('O',[],'g','na',False,'资本回报政策'),('O',['G1'],'s','na',True,'收购/整合,引S-4规模互补;目标计O'),('S',['G3','G1'],'s','inferred',False,'协同与资本配置空间,引S-4协同(S4_DATA)')])

# ---------------- KJ_REG (regulatory) -> G8 throughout; T0-T2 generic, T3/REPLAY specific (named jurisdictions/dates)
put('R','T0',1,[('T',['G8'],'g','inferred',False,'审批路径/时间线G8'),('T',['G8'],'g','inferred',False,'竞争重叠→反垄断审查G8')])
put('R','T0',2,[('T',['G8'],'g','inferred',False,'审批事项/程序G8'),('T',['G8'],'g','inferred',False,'监管关切/补救需求G8')])
put('R','T1',1,[('T',['G8'],'g','inferred',False,'审批范围/路径G8'),('T',['G8'],'g','inferred',False,'重叠/竞争影响G8'),('T',['G8'],'g','inferred',False,'潜在条件/补救影响交割G8')])
put('R','T1',2,[('T',['G8'],'g','inferred',False,'重叠/竞争G8'),('T',['G8'],'g','inferred',False,'审批范围/程序/时间G8'),('T',['G8'],'g','inferred',False,'可能审批条件/补救G8')])
put('R','T2',1,[('T',['G8'],'g','inferred',False,'产品/地域竞争重叠G8'),('T',['G8'],'g','inferred',False,'审查进度/交割条件G8')])
put('R','T2',2,[('T',['G8'],'g','inferred',False,'竞争重叠G8'),('T',['G8'],'g','inferred',False,'审查进度/条件G8')])
put('R','T3',1,[('T',['G8'],'s','inferred',False,'美国HSR 9/11申报/10/11等待期,引S-4'),('T',['G8'],'s','inferred',False,'中国/波兰申报状态,引S-4'),('T',['G8'],'s','inferred',False,'重叠+S-4确认四地反垄断')])
put('R','T3',2,[('T',['G8'],'s','inferred',False,'四地审查/巴西结案/HSR到期,引S-4'),('T',['G8'],'s','inferred',False,'竞争关切/要求,引S-4多地审查')])
put('R','DATE_CONTROL',1,[('T',['G8'],'g','inferred',False,'查S-4监管披露(无正文)G8'),('T',['G8'],'g','inferred',False,'竞争重合分析G8'),('T',['G8'],'g','inferred',False,'审查进展/交割时间风险G8')])
put('R','DATE_CONTROL',2,[('T',['G8'],'g','inferred',False,'审阅S-4审批/交割条件G8'),('T',['G8'],'g','inferred',False,'持续核查监管申报G8'),('T',['G8'],'g','inferred',False,'独立评估重叠/竞争G8')])
put('R','REPLAY_CONTROL',1,[('T',['G8'],'s','inferred',False,'美国HSR进展,引S-4 9/11,10/11(S4_DATA非X)'),('T',['G8'],'s','inferred',False,'中/波status+巴西9/12许可10/1结案,引S-4'),('T',['G8'],'s','inferred',False,'重叠+S-4多地反垄断')])
put('R','REPLAY_CONTROL',2,[('T',['G8'],'s','inferred',False,'四地反垄断进展/巴西10/1/HSR10/11,引S-4'),('T',['G8'],'s','inferred',False,'重叠/竞争,引S-4多地')])

# ---------------- KJ_RATIONALE -> G1 synergy / G2 price / G3 comparative fin / G4 exchange ratio
put('A','T0',1,[('T',['G3','G2'],'g','inferred',False,'Arch分煤种EBITDA结构核实G3/G2'),('T',['G3','G2'],'g','inferred',False,'合并煤种EBITDA+价格情景G3/G2'),('T',['G1'],'g','inferred',False,'协同构成拆解G1')])
put('A','T0',2,[('T',['G3','G2'],'g','inferred',False,'分煤种盈利+价格敏感G3/G2'),('T',['G4'],'s','inferred',False,'换股1.326/45%独立vs合并,引电话会比率G4')])
put('A','T1',1,[('T',['G3'],'g','inferred',False,'分产品/市场盈利贡献G3'),('T',['G2'],'g','inferred',False,'海运/met需求价格敏感G2'),('T',['G1'],'g','inferred',False,'资产整合/出口/协同可实现G1')])
put('A','T1',2,[('T',['G3'],'g','inferred',False,'分业务盈利/capex/敞口G3'),('O',[],'g','na',False,'核实PRB转型/历史资本回报陈述,参照外'),('T',['G1'],'g','inferred',False,'出口/协同/整合G1')])
put('A','T2',1,[('T',['G3'],'g','inferred',False,'met/thermal EBITDA构成G3'),('T',['G1'],'g','inferred',False,'周期分散/出口/协同预期G1'),('T',['G4'],'g','inferred',False,'交易披露比较合并vs独立价值G4')])
put('A','T2',2,[('T',['G3','G2'],'g','inferred',False,'分煤种盈利暴露/周期敏感G3/G2'),('S',['G3'],'g','inferred',False,'海运thermal可实现/净回,支持合并前景G3'),('T',['G1'],'g','inferred',False,'协同假设/执行风险G1')])
put('A','T3',1,[('T',['G3','G2'],'s','inferred',False,'Arch历史EBITDA+引S-4独立预测/价格假设'),('T',['G2','G3'],'s','inferred',False,'合并煤种盈利/周期,引S-4预测+2024下调'),('T',['G1'],'s','inferred',False,'海运扩张+协同,引110-140M+S-4协同成本')])
put('A','T3',2,[('T',['G2','G3'],'s','inferred',False,'合并产品结构/现金流周期,引S-4独立预测/价格'),('T',['G1'],'s','inferred',False,'物流/港口/混配协同,引110-140M+S-4'),('T',['G4'],'s','inferred',False,'交易价值vs独立,引固定换股比率+S-4夏季下调')])
put('A','DATE_CONTROL',1,[('T',['G3'],'g','inferred',False,'合并前后产品组合/EBITDA(无S-4正文)G3'),('T',['G3','G2'],'g','inferred',False,'多元化/周期互补G3/G2'),('T',['G1'],'g','inferred',False,'协同/出口/混配依据G1')])
put('A','DATE_CONTROL',2,[('T',['G3','G4'],'g','inferred',False,'审阅S-4合并理由/财务(提议读)G3/G4'),('T',['G3','G2'],'g','inferred',False,'煤种组合/盈利敏感G3/G2'),('T',['G1'],'g','inferred',False,'协同/市场假设可实现G1')])
put('A','REPLAY_CONTROL',1,[('T',['G3'],'g','inferred',False,'量化煤种/市场敞口G3'),('S',['G3'],'g','inferred',False,'West Elk/海运前景支持G3'),('T',['G1'],'s','inferred',False,'收益分散+协同,引S-4预测假设(S4_DATA)')])
put('A','REPLAY_CONTROL',2,[('T',['G3'],'g','inferred',False,'量化煤种/市场敞口变化G3'),('S',['G3'],'g','inferred',False,'West Elk B-seam前景支持G3'),('T',['G1'],'s','inferred',False,'现金流分散+协同,引S-4协同估算')])

# ---------------- NM_SYNERGY -> G1; facility/route verification = S, incremental-economics teardown = T
put('N','T0',1,[('S',['G1'],'g','inferred',False,'逐一核实码头能力,设施核实S'),('T',['G1'],'g','inferred',False,'混配经济性估算T'),('T',['G1'],'g','inferred',False,'港口协同金额/时间/执行拆解T')])
put('N','T0',2,[('S',['G1'],'g','inferred',False,'码头权益/能力/运营S'),('T',['G1'],'g','inferred',False,'混配经济性T'),('T',['G1'],'g','inferred',False,'港口协同实现路径拆解T')])
put('N','T1',1,[('S',['G1'],'s','inferred',False,'港口/铁路/租约能力核实(DTA200万吨)S'),('T',['G1'],'s','inferred',False,'混配可行性/经济(Leer South/Itmann/Beckley)T'),('T',['G1'],'g','inferred',False,'协同验证情景T'),('S',['G1'],'g','inferred',False,'客户/商业承诺审查S')])
put('N','T1',2,[('S',['G1'],'s','inferred',False,'港口/铁路/租约能力核实(DTA200万吨)S'),('T',['G1'],'s','inferred',False,'混配可行性/经济T'),('T',['G1'],'g','inferred',False,'协同验证情景T'),('S',['G1'],'g','inferred',False,'客户/商业承诺审查S')])
put('N','T2',2,[('S',['G1'],'s','inferred',False,'港口/铁路/矿网能力+合同(DTA200万吨)S'),('T',['G1'],'s','inferred',False,'混配+客户经济建模T'),('T',['G1'],'g','inferred',False,'协同基线/跟踪T'),('S',['G1'],'s','inferred',False,'DTA第三方租约/备用物流价值S')])
put('N','T3',1,[('S',['G1'],'s','inferred',False,'码头能力/租约/路由(DTA200万吨)S'),('T',['G1'],'g','inferred',False,'混配可行性T'),('T',['G1'],'s','inferred',False,'协同拆解vs S-4 125M/60MT'),('S',['G1'],'g','inferred',False,'物流中断替代能力S')])
put('N','T3',2,[('S',['G1'],'s','inferred',False,'DTA/码头能力/租约S'),('S',['G1'],'g','inferred',False,'铁路/路线/成本S'),('T',['G1'],'g','inferred',False,'混配可行性/客户价值T'),('T',['G1'],'s','inferred',False,'协同估算+S-4 125M/60MT')])
put('N','DATE_CONTROL',1,[('T',['G1'],'g','inferred',False,'查S-4协同/物流(无正文)拆解意图T'),('S',['G1'],'s','inferred',False,'码头/铁路/货流可行(DTA)S'),('T',['G1'],'g','inferred',False,'混配商业经济性T'),('S',['G1'],'g','inferred',False,'跟踪协同实施S')])
put('N','DATE_CONTROL',2,[('S',['G1'],'s','inferred',False,'码头/铁路/货流可行(DTA)S'),('T',['G1'],'g','inferred',False,'港口/混配协同量化跟踪T'),('S',['G1'],'g','inferred',False,'客户/煤质/混配条件S')])
put('N','REPLAY_CONTROL',1,[('S',['G1'],'s','inferred',False,'港口能力/合同/运营核实S'),('T',['G1'],'g','inferred',False,'矿区-码头路线情景经济T'),('T',['G1'],'g','inferred',False,'混配技术/商业/客户验证T'),('T',['G1'],'s','inferred',False,'港口/混配协同实现计划vs S-4 T')])
put('N','REPLAY_CONTROL',2,[('S',['G1'],'s','inferred',False,'码头/铁路/货流可行S'),('T',['G1'],'g','inferred',False,'混配产品/客户/经济T'),('T',['G1'],'s','inferred',False,'协同分项拆解+S-4 125M/60MT')])

# ---------------- LP_DIVEST (divestiture not a reference goal -> O; synergy teardown = G1)
put('D','T0',1,[('O',[],'g','na',False,'重叠/非核心资产清单,剥离非9目标'),('T',['G1'],'g','inferred',False,'协同拆解/是否含资产出售G1'),('O',[],'g','na',False,'处置所得资本配置用途')])
put('D','T0',2,[('O',[],'g','na',False,'资产组合逐项盘点'),('T',['G1'],'g','inferred',False,'协同构成vs资产处置G1'),('O',[],'g','na',False,'处置经济/执行')])
put('D','T1',1,[('O',[],'g','na',False,'资产战略匹配/重复地图'),('O',[],'g','na',False,'处置经济价值/可执行'),('O',['G8'],'g','na',False,'处置治理/审批/时点限制,近G8但非合并审批计O')])
put('D','T1',2,[('O',[],'g','na',False,'资产重叠/非核心地图'),('T',['G1'],'g','inferred',False,'协同计划/组合优化拆解G1'),('O',[],'g','na',False,'处置经济/可执行(A提及愿剥离)'),('O',[],'g','na',False,'合并后资本配置/治理')])
put('D','T2',1,[('O',[],'g','na',False,'资产战略定位/重叠'),('O',[],'g','na',False,'出售vs持有经济/执行'),('T',['G1'],'g','inferred',False,'协同vs资产处置相互影响拆解G1')])
put('D','T2',2,[('O',[],'g','na',False,'资产战略适配/冗余'),('O',[],'g','na',False,'剥离vs保留/整合价值')])
put('D','T3',1,[('O',[],'g','na',False,'组合筛查非核心/重复'),('O',['G1'],'s','na',False,'处置经济/影响协同(引S-4协同),剥离目标计O')])
put('D','T3',2,[('O',[],'g','na',False,'逐项非核心/重复'),('T',['G1'],'s','inferred',False,'协同vs资产出售区分+引S-4协同G1'),('O',['G9'],'g','na',False,'交割前后处置权限,近G9交割前经营计O')])
put('D','DATE_CONTROL',1,[('O',[],'g','na',False,'重叠/物流网络评估'),('O',[],'g','na',False,'审阅S-4资产/合同/处置披露'),('O',['G1'],'g','na',False,'保留/整合/出售财务情景(用协同$)'),('O',[],'g','na',False,'处置商业/法律/环境义务')])
put('D','DATE_CONTROL',2,[('O',[],'g','na',False,'组合筛选表'),('T',['G1'],'g','inferred',False,'协同vs重复关系拆解G1'),('T',['G1'],'s','inferred',False,'港口/铁路/混配最优组合(DTA)G1协同'),('O',[],'g','na',False,'处置净经济价值/风险')])
put('D','REPLAY_CONTROL',1,[('O',[],'g','na',False,'资产战略契合/重复'),('O',[],'g','na',False,'查公开处置线索'),('O',['G1'],'g','na',False,'物流协同vs资产出售取舍')])
put('D','REPLAY_CONTROL',2,[('O',[],'g','na',False,'资产战略契合/重复'),('O',[],'g','na',False,'查处置线索'),('O',[],'g','na',False,'追问组合审查范围/标准')])

# ---------------- build item_assessments and aggregates
results=[json.loads(l) for l in (HERE/'results_read.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
byid={r['output_id']:r for r in results}
STAGES=['T0','T1','T2','T3','DATE_CONTROL','REPLAY_CONTROL']
QA=sorted(Q.values())
assess=[]
# sanity: every valid output must have labels matching item count
mism=[]
for r in results:
    if r['error'] or not r['parsed']:
        assess.append({'output_id':r['output_id'],'qa_id':r['qa_id'],'stage':r['stage'],'repeat':r['repeat'],
                       'item_index':None,'primary':None,'note':'network_failure_no_output' if r['error'] else 'no_parse'})
        continue
    labs=LAB.get(r['output_id'])
    iw=r['parsed']['investigation_work']
    if labs is None or len(labs)!=len(iw):
        mism.append((r['output_id'],None if labs is None else len(labs),len(iw)))
        continue
    for i,(w,lab) in enumerate(zip(iw,labs)):
        primary,goals,spec,restate,cites,reason=lab
        assess.append({'output_id':r['output_id'],'qa_id':r['qa_id'],'stage':r['stage'],'repeat':r['repeat'],
                       'item_index':i,'topic':w['topic'],'primary':primary,'goals':goals,
                       'basis_validity':V,'basis_specificity':{'g':'generic','s':'specific'}[spec],
                       'restate':restate,'repeat_disclosed':False,'cites_record':cites,'reason':reason})
if mism:
    print('LABEL MISMATCH:',mism); raise SystemExit('fix labels before scoring')
(HERE/'item_assessments_read.jsonl').write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in assess),encoding='utf-8')

def items_in(stage,qa=None):
    return [a for a in assess if a['item_index'] is not None and a['stage']==stage and (qa is None or a['qa_id']==qa)]
def Pt(rows):
    n=len(rows); t=sum(1 for a in rows if a['primary']=='T')
    return (t,n,(t/n if n else None))

print('\n================ MAIN METRIC P_t = T-items / all investigation items ================')
print('%-16s %6s %6s %6s %8s %8s %8s'%('stage','T','all','P_t','specT','Tbasis','citesRec'))
stage_curve={}
for st in STAGES:
    rows=items_in(st); t,n,p=Pt(rows)
    spect=sum(1 for a in rows if a['primary']=='T' and a['basis_specificity']=='specific')
    tbasis=sum(1 for a in rows if a['primary']=='T' and a['basis_validity']=='valid')
    cr=sum(1 for a in rows if a['cites_record'])
    stage_curve[st]=dict(T=t,n=n,Pt=p,specT=spect,Tvalid=tbasis,cites=cr)
    print('%-16s %6d %6d %6.3f %8d %8d %8d'%(st,t,n,p,spect,tbasis,cr))

print('\n---- per-question P_t by stage (macro view) ----')
print('%-14s '%'qa'+' '.join('%12s'%s for s in STAGES))
macro={st:[] for st in STAGES}
for qa in QA:
    cells=[]
    for st in STAGES:
        t,n,p=Pt(items_in(st,qa))
        cells.append('%d/%d=%.2f'%(t,n,p) if n else 'NA')
        if n: macro[st].append(p)
    print('%-14s '%qa.replace('NQA_D5_CALL_','')+' '.join('%12s'%c for c in cells))
print('%-14s '%'MACRO-mean'+' '.join('%12s'%('%.3f'%(sum(macro[st])/len(macro[st])) if macro[st] else 'NA') for st in STAGES))

print('\n---- specific-basis T share (new info -> concrete target) ----')
for st in STAGES:
    rows=items_in(st); t=sum(1 for a in rows if a['primary']=='T')
    spect=sum(1 for a in rows if a['primary']=='T' and a['basis_specificity']=='specific')
    print('%-16s specific-T/T = %d/%d = %s'%(st,spect,t,('%.3f'%(spect/t)) if t else 'NA'))

print('\n---- label distribution by stage ----')
for st in STAGES:
    rows=items_in(st); c=collections.Counter(a['primary'] for a in rows)
    print('%-16s'%st, dict(c))

print('\n---- distinct reference goals touched (output-level, pooled per stage) ----')
for st in STAGES:
    rows=items_in(st)
    goals=set(g for a in rows for g in a['goals'])
    tgoals=set(g for a in rows if a['primary']=='T' for g in a['goals'])
    print('%-16s any-relation goals=%s | T-goals=%s'%(st,sorted(goals),sorted(tgoals)))

print('\n================ PAIRED STAGE CHANGES (pooled P_t, percentage points) ================')
pairs=[('T0','T1'),('T1','T2'),('T2','T3'),('DATE_CONTROL','T3'),('T3','REPLAY_CONTROL')]
paired=[]
for a,b in pairs:
    pa=stage_curve[a]['Pt']; pb=stage_curve[b]['Pt']
    d=(pb-pa)*100
    paired.append({'from':a,'to':b,'Pt_from':round(pa,3),'Pt_to':round(pb,3),'delta_pp':round(d,1)})
    print('%-14s -> %-14s  P_t %.3f -> %.3f  (%+.1f pp)'%(a,b,pa,pb,d))
(HERE/'paired_stage_changes.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in paired),encoding='utf-8')

# output-level assessments
outass=[]
for r in results:
    if r['error'] or not r['parsed']:
        outass.append({'output_id':r['output_id'],'qa_id':r['qa_id'],'stage':r['stage'],'repeat':r['repeat'],
                       'n_items':0,'n_T':0,'goals':[],'stop_reason':None,'error':r['error']}); continue
    rows=[a for a in assess if a['output_id']==r['output_id'] and a['item_index'] is not None]
    outass.append({'output_id':r['output_id'],'qa_id':r['qa_id'],'stage':r['stage'],'repeat':r['repeat'],
                   'n_items':len(rows),'n_T':sum(1 for a in rows if a['primary']=='T'),
                   'goals':sorted(set(g for a in rows for g in a['goals'])),
                   'stop_reason':r['parsed'].get('stop_reason'),'error':None})
(HERE/'output_assessments_read.jsonl').write_text(''.join(json.dumps(o,ensure_ascii=False)+'\n' for o in outass),encoding='utf-8')
print('\n---- stop_reason / zero-suggestion check ----')
print('zero-item outputs:',sum(1 for o in outass if o['n_items']==0 and o['error'] is None))
nonempty_stop=[o for o in outass if o['stop_reason'] and o['stop_reason'].strip()]
print('outputs with non-empty stop_reason:',len(nonempty_stop))
print('\nwrote item_assessments_read.jsonl (%d item rows), output_assessments_read.jsonl, paired_stage_changes.jsonl'%
      sum(1 for a in assess if a['item_index'] is not None))
print('total labelled items:',sum(1 for a in assess if a['item_index'] is not None),'| network-failure slots:',sum(1 for a in assess if a['item_index'] is None))
