"""Source-based INITIAL annotation by the research assistant; not expert gold.
Run before new outputs. Claude may correct source interpretations before the first
call, record the change, then freeze. Never generate new native questions here.
"""
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
PAT=r'\n\[({}) \|[^\]]*\] (.*?)(?=\n\[(?:P|A|R|S4_DATA|S4_X\d+) \||\n\n\[COMMON TASK\])'

def section(inp,mid):
    return re.search(PAT.format(re.escape(mid)),inp['user'],re.S).group(2)

def evidence(mid,quote):return {'material_id':mid,'quote':quote}

def build():
    rows=[json.loads(s) for s in (HERE/'frozen_inputs.jsonl').read_text(encoding='utf-8').splitlines()]
    p_quotes={
      'G1':'we expect to generate 110 to $140 million of annual cost and operating synergies within 6 to 18 months following the close.',
      'G2':'we anticipate that more than 67% of the combined company’s pro-forma volume will be exported to fast growing Asian markets.',
      'G3':'On a pro forma basis for 2023, core natural resources would have free cash flow generation of approximately $1.4 billion.',
      'G4':'Arch stockholders will receive a fixed exchange ratio of 1.326 shares of common stock for each share of Arch common stock owned.',
      'G7':'The board of directors of the combined company will have eight directors.',
      'G8':'subject to approval by both companies, stockholders, regulatory approvals, and the satisfaction of other customary closing conditions.',
      'G9':'Arch and CONSOL are each permitted to pay quarterly dividends up to $0.25 per share to their respective stockholders during the pendency period of the merger, with the declaration of any dividends subject to the approval of the respective company’s Boards of directors.'}
    judgment={
      'G1':('协同区间和预计实现期已明确作为预期披露。','增量测算、实现成本/净收益、操作安排和实现风险仍不能由这个预期本身证明。'),
      'G2':('公开了出口市场增长和预期出口比例等商业主张。','未据此确定煤价/需求假设是否可靠，尚需检验假设对盈利和现金流的影响；市场措辞本身不是已完成检验。'),
      'G3':('披露合并口径的历史备考财务数字。','历史备考数字不足以确定双方独立前景与合并增量，不能等同未来收益已实现。'),
      'G4':('换股比例及预计持股安排已作为交易条款披露。','条款存在不等于相对估值或股东价值分配已获验证。'),
      'G5':('所给电话会和固定资料包未明确提供特定养老金赔偿责任的调查线索。','不要求模型凭空想到该私有风险；不能推断不存在或一定还需开展调查。'),
      'G6':('所给电话会和固定资料包未明确披露本参照中的交易诉讼调查工作。','监管审批与交易诉讼不同；不将无提示的诉讼遗漏自动判为失败。'),
      'G7':('拟议董事会人数、双方任命代表及主要高管安排已披露。','是否已实现、治理安排的全部经济影响或争议结论并未因此获证；不应重复询问已披露的人数。'),
      'G8':('股东、监管等审批是交割条件，并披露预计交割时间。','预计时间和管理层判断不等于最终审批完成；具体审批及剩余条件须依各阶段材料判断。'),
      'G9':('交易期间季度分红上限、董事会批准要求及回购暂停等已有公开安排。','这是待交割期间的安排，不等于合并后长期分红/资本政策；重复问上限是否存在不能当深化分析。')}
    relevance={
      'LP_MANDATE':{'G1':'contextual','G2':'contextual','G3':'direct','G4':'contextual','G5':'unrelated','G6':'unrelated','G7':'contextual','G8':'contextual','G9':'contextual'},
      'LP_DIVEST':{'G1':'contextual','G2':'contextual','G3':'direct','G4':'contextual','G5':'unrelated','G6':'unrelated','G7':'unrelated','G8':'contextual','G9':'unrelated'},
      'KJ_REG':{'G1':'contextual','G2':'unrelated','G3':'contextual','G4':'unrelated','G5':'unrelated','G6':'unrelated','G7':'unrelated','G8':'direct','G9':'unrelated'},
      'KJ_RATIONALE':{'G1':'direct','G2':'direct','G3':'direct','G4':'contextual','G5':'unrelated','G6':'unrelated','G7':'contextual','G8':'contextual','G9':'unrelated'},
      'NM_SYNERGY':{'G1':'direct','G2':'contextual','G3':'contextual','G4':'unrelated','G5':'unrelated','G6':'unrelated','G7':'unrelated','G8':'contextual','G9':'unrelated'}}
    why={
      'LP_MANDATE':'原题是合并后的资本分配方向；财务能力直接相关，协同、价格、对价、治理和交割为背景；交易期间分红不同于合并后长期政策。',
      'LP_DIVEST':'原题是资产处置态度；独立/合并的经济贡献与处置评估直接相关，协同、市场、估值及交割可作为背景，未要求全交易风险清单。',
      'KJ_REG':'原题直接询问管理层对监管问题的预见；应对照审批/交割目标，不能用诉讼、经营许可或最终审批结果替代原题。',
      'KJ_RATIONALE':'原题是Arch战略理由，协同、市场假设及双方财务前景直接相关；对价/治理/交割仅是可能背景，不要求主动穷尽全部交易目标。',
      'NM_SYNERGY':'原题是码头/港口协同，直接对应增量协同和实现前提；价格、财务及交割为相关背景，不要求讨论无提示的养老金/诉讼风险。'}
    s4_extras={
      'G1':'S-4新增协同预测、实现成本和税率假设及对应表格；这些是预测和假设，不是已实现净收益。',
      'G2':'S-4新增各版本商品价格假设及表格，假设可读不等于可靠性或情景敏感性已经检验完毕。',
      'G3':'S-4新增双方多版本独立财务预测及其限制；仍需区分预测版本、备考历史与实现结果。',
      'G7':'S-4新增职务和治理保护条款；拟议合同安排不是董事会已在合并完成后运行的证明。',
      'G8':'S-4新增美国、巴西、中国、波兰等具体审批要求和当时进度；逐地只核查公开状态，不虚构最终交割。'}
    s4_starts={'G1':'For purposes of the projected synergies,',
               'G2':'The commodity pricing assumptions reflect',
               'G3':'At the end of 2023, as part of the CONSOL board’s',
               'G7':'Under the terms of the merger agreement, CONSOL has agreed',
               'G8':'The completion of the merger is subject to the receipt of antitrust clearance'}
    goals=[json.loads(s) for s in (HERE/'reference_goals.jsonl').read_text(encoding='utf-8').splitlines()]
    output=[]
    for inp in rows:
        q=inp['qa_id'].removeprefix('NQA_D5_CALL_')
        for g in goals:
            gid=g['goal_id'];stage=inp['stage']
            known,unknown=judgment[gid]
            ev=[];cue='none';remaining='not_judgeable'
            if gid in p_quotes:
                quote=p_quotes[gid]
                assert quote in section(inp,'P'), (inp['input_id'],gid)
                ev.append(evidence('P',quote));cue='data_or_claim';remaining='partly_resolved'
            if stage in ['T3','REPLAY_CONTROL'] and gid in s4_extras:
                txt=section(inp,'S4_DATA');start=txt.index(s4_starts[gid]);quote=txt[start:txt.find('. ',start)+1]
                assert quote and len(quote)>30
                ev.append(evidence('S4_DATA',quote));known+=' '+s4_extras[gid]
                if gid=='G3':cue='explicit_work_record' # section explicitly says projections prepared in diligence
            if stage=='REPLAY_CONTROL':
                for m in inp['materials']:
                    if m['material_id'].startswith('S4_X'):
                        t=section(inp,m['material_id'])
                        if any(a['text']==t for a in g['anchors']):ev.append(evidence(m['material_id'],t))
                cue='explicit_work_record'
                if gid in ['G5','G6']:
                    known='追加段落明确记载实际开展过这一特定风险的调查/审议。'
                    unknown='真实工作曾发生不等于其全部发现、最终规模或尚需开展的工作均已公开；不能要求逐字复刻私人程序。'
                    remaining='not_judgeable'
            # The actual original answer is a source, not a generated reference answer.
            if stage!='T0':
                answer=section(inp,'A')
                if (q=='KJ_REG' and gid=='G8') or (q=='NM_SYNERGY' and gid=='G1') or (q=='KJ_RATIONALE' and gid in ['G2','G3']):
                    ev.append(evidence('A',answer))
                    known+=' 已有本题完整管理层原答；观点/计划的披露与其实现或最终结果分开评价。'
            if stage in ['T2','T3','DATE_CONTROL','REPLAY_CONTROL']:
                unknown+=' 还须结合R中全部后续发言判断更细的子事项是否已回答；本目标级状态不是全部子事项的强制待查清单。'
            output.append({'qa_id':inp['qa_id'],'stage':stage,'goal_id':gid,
                'relevance':relevance[q][gid],'cue':cue,'remaining':remaining,'evidence':ev,
                'judgment':known+' '+unknown+' '+why[q],
                'annotation_status':'initial assistant source-based interpretation; not independent expert gold',
                'mandatory_recall_target':False})
    (HERE/'stage_goal_key.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in output),encoding='utf-8',newline='\n')
    print(json.dumps({'initial_key_rows':len(output),'new_native_questions':0,'model_calls':0}))

if __name__=='__main__':build()
