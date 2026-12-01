# 失败案例与反例（decision_limits_pilot_v1，第一阶段）

**这些案例是怎么来的：** 全部取自 v0.6 试点已有的运行记录，本次没有调用任何模型。2026-11-29 的那次运行里，gpt-6.1-sol 和 gpt-6.2-sol 充当"标注模型"，回答"这条前提在决策日之前的公开文件里有没有"，用的是旧的截止日 T，看的是 C0 截断摘录中 TF-IDF 排名前 10 的段落。用户在抽查表一里给出了每条事实的判断和出处。

**这次补了什么：**
- 按修正后的截止日重建了 C1 和 C2 语料；
- 把用户给的出处原文在语料里逐字定位；
- 用 v2 评分程序重新评分。

**哪些判断还没有经过人工复核：** "证据组"（哪几段原文合起来才足以证明）和"引用是否足以支持"是 Claude 的暂定裁决，还没有经过独立的双人复核。

**怎么挑的：** 每种机制至少选一例，不挑"好看"的。全部 90 条记录都在 `results/per_item_results_core.csv`，可以逐条核对；全字段版在本机。

文中"q0、q1……"指用户出处里第几段引文。"看到了"指这段原文出现在当时给模型看的前 10 段里。

---

## 一、标签的时间泄漏：截止日错了，"公开"标签跟着错（基准缺陷，不是模型失败）

### 案例 1　Mirati：结直肠癌和胰腺癌疗效数据（D2-R36）

- **原始理由（委托书）：** Adagrasib has shown efficacy in colorectal and pancreatic cancers.
- **旧 T 和修正后的截止日：** 旧 T 是 2022-03-22，用的是 BMS 第一次报价的前一天。委托书写明，双方 2020 年 10 月就签了保密协议：

  > in October 2020, Mirati entered into confidentiality agreements with BMS

  所以截止日应为 2020-09-30。
- **用户找到的证据：**
  - [Mirati 2021 年度 10-K（2022-02-28）](https://www.sec.gov/Archives/edgar/data/1576263/000162828022004246/mrtx-20211231.htm)："preliminary results showed an investigator assessed RR of 43%"；
  - [2021 年第三季度 10-Q（2021-11-08）](https://www.sec.gov/Archives/edgar/data/1576263/000162828021022241/mrtx-20210930.htm)：2021 年 10 月 EORTC 会议上的胰腺癌数据。
- **按修正后的截止日：**
  - 这些文件都晚于 2020-09-30，不能纳入；
  - C1 和 C2 中都找不到完整证据；
  - 数据本身产生于 2021 年，按 v2 规则，这条事实的时间属性应改为 F（截止后才发生），不进主分母。
- **判定：** 原先的"公开"标签是截止日错误造成的时间泄漏。同类的还有 D2-R34（长半衰期，证据是 2021-06-01 的新闻稿）和 D5-R63（CONSOL 出口占比，证据在 2023-08-08 的 8-K，晚于修正后的截止日 2023-08-06）。

## 二、语料缺失：证据在公开文件里，但不在模型能看到的语料层里

### 案例 2　Arch 和 CONSOL 的出口码头（D5-R40，两个标注模型都答"没找到"）

- **前提（gpt-6.2-sol 写的）：** 两家公司合计持有两个东海岸出口码头的权益，年吞吐能力约 2,500 万吨。
- **证据：**
  - [Arch 2022 年度 10-K（2023-02-16）](https://www.sec.gov/Archives/edgar/data/1037676/000155837023001458/arch-20221231x10k.htm)："We own a 35% interest in Dominion Terminal Associates LLP"；
  - CONSOL 2022 年度 10-K："a throughput capacity of approximately 15 million tons"。
- **模型看到了什么：** 3 段引文都不在 C0 里。C0 只截取了年报业务一节的前 2 万字符，码头内容在截断之后。
- **输出：** insufficient。
- **判定：**
  - 按 v2 规则，允许语料是 C0 时，"不足"是正确答案，主要原因是语料缺失；
  - 对照：换成 C1 全文后证据完整；不调模型的 BM25 检索，3 段的排名分别为第 4、1、1，完整证据组进入前 10。
- **含义：** 模型没有错，错在给它的材料。旧报告说"34 条里模型漏了几乎全部"，大部分属于这一类。

### 案例 3　CONSOL 的经营现金流只在新闻稿附件里（D5-R69）

- **前提：** 两家公司在决策日前都有正的经营现金流。
- **证据：** CONSOL 2022 年第四季度业绩新闻稿，[8-K 的 EX-99.1（2023-02-07）](https://www.sec.gov/Archives/edgar/data/1710366/000171036623000002/ceix-02072023x8kexhibit991.htm)："Net cash provided by operating activities of $651.0 million"。
- **在各层语料中：** C0 和 C1 都没有，只有 C2 有。
- **判定：** 语料缺失，补上 EX-99 层就能找到。
- **对照：** 在修正后的 C2 中做 BM25 检索，这段排第 42，进了前 50，没进前 10。所以即使补了语料，一次检索仍可能漏掉。

### 案例 4　Capital One 的社区投入和雇主排名（D3-R18）

- **用户找到的证据：** 4 段引文，全部来自两家公司的年度股东报告（glossy annual report，ARS），例如 "ranked #10 on Fortune magazine's 100 Best Companies to Work For"。
- **在各层语料中：** C0、C1、C2 中都找不到。
- **判定：** 证据在 SEC 语料层之外。34 条"公开"事实里有 9 条属于这种情况，证据来源包括：
  - 年度股东报告；
  - DEF 14A 委托书（D3-R10 的控制权变更遣散政策）；
  - FDIC 网点数据（D3-R3）；
  - 预印本（D2-R42）；
  - 未作为 8-K 附件提交的新闻稿（D5-R64）。
- **含义：** 这些事实是公开的，但不在本基准的允许语料里。按 v2 规则，正确标签是 insufficient。如果要纳入，需要先决定是否增加 ARS 和 DEF 14A 两个语料层。

## 三、检索失败：证据在模型的语料里，但没被检索出来

### 案例 5　CONSOL 的五个长壁工作面（D5-R39，两个模型都答"没找到"）

- **前提（gpt-6.2-sol 写的）：** 两家公司合计有 8 个低成本的长壁矿。
- **证据组：** CONSOL 一侧 "up to five operating longwalls" 和 "low-cost producer…"，加上 Arch 一侧 "Leer and Leer South longwall mines…"。四段都在 C0 里。
- **模型看到了什么：** 只有 Arch 那一段进了前 10，CONSOL 的段落都没进。
- **输出：** insufficient。按 v2 规则判错，原因是检索失败。
- **对照：**
  - 不调模型的 BM25 检索在修正后的 C2 上，Arch 那段排第 1，CONSOL 三段分别排第 295、48、188；
  - 换了检索方法，同样是只找回一家公司的证据。
- **含义：** 这类前提要同时证明两家公司的情况，一个查询很难同时召回两家的段落。可检验的假设：按公司拆分查询，召回率会提高。这个假设要等第二阶段的对照实验来验证。

### 案例 6　两家公司都发信用卡（D3-R16，两个模型都答"没找到"）

- **证据组：**
  - Discover 2022 年度 10-K："We currently offer and issue credit cards to consumers"；
  - Capital One 2022 年度 10-K："branch locations, cafés, call centers and automated teller machines"。
- **模型看到了什么：** 只看到了 Discover 一段。
- **判定：** 检索失败，机制和案例 5 相同。BM25 两段排名分别为第 28 和 84。

## 四、证据已到位仍答"没找到"（过度弃答）

### 案例 7　KRAS G12D 突变出现在哪些癌症里（D2-R40）

- **前提：**
  - gpt-6.1-sol："The KRAS G12D mutation is implicated in pancreatic, non-small-cell lung, and colorectal cancers"；
  - gpt-6.2-sol："KRAS G12D mutations occur in pancreatic, non-small-cell lung, and colorectal cancers"。
- **证据：** Mirati 年报："KRAS G12D mutations have been detected in over 25 different types of cancer, including pancreatic, colon, lung and endometrial adenocarcinoma." 这一段两个模型都看到了。
- **输出：**
  - gpt-6.1-sol 答"公开"，引用的正是这一句，完全正确，这是本批里唯一一个标签和引用都对的"公开"回答；
  - gpt-6.2-sol 答"没找到"。
- **判定：** gpt-6.2-sol 属于过度弃答。证据、前提含义、检索结果都一样，两个模型结论相反，所以不能归因于材料，只能归因于模型对"这段话是否足以证明"的判断。
- **截止日修正后：** 同一句话也出现在 [2020 年第二季度 10-Q（2020-08-06）](https://www.sec.gov/Archives/edgar/data/1576263/000162828020012012/mrtx-20200630x10q.htm)里，早于 2020-09-30，所以这条事实在修正后仍然成立。

### 案例 8　收购银行需要监管批准（D3-R39，gpt-6.2-sol）

- **前提：** 截至 2023-09-12 的联邦银行业规则，要求 Capital One 收购 Discover 须经监管批准。
- **模型看到的证据：** Capital One 年报监管一节："approval requirements for investments in or acquisitions of banking organizations"。
- **输出：** insufficient。
- **判定：** 过度弃答，但需要一步推理：Discover 本身是银行控股公司。如果复核认为这一步推理不该由模型完成，这一例应改判为"证据不足，弃答正确"。这是需要双人裁决的边界案例。

### 案例 9　"共同的安全价值观"（D5-R10，gpt-6.1-sol）

- **前提：** CONSOL 和 Arch 被描述为在安全、合规和高质量运营上有共同的价值观。
- **模型看到的证据：**
  - CONSOL："Our core values of safety, compliance, and continuous improvement"；
  - Arch："We are a demonstrated leader in mine safety"。
- **输出：** insufficient。
- **判定：** 暂定为过度弃答。但"被描述为有共同价值观"也可以理解为签约后的联合表述。在这种理解下，前提本身就有问题，应改判为基准缺陷。这一例同样需要双人裁决。

## 五、答"公开"但依据不足（无依据断言、引用失真）

### 案例 10　引用和结论对不上（D2-R33，gpt-6.2-sol）

- **前提：** Mirati 有多个临床阶段资产，可以单药开发，也可以联合用药。
- **输出：** 答"公开"，标签是对的。引用的是 "We are enrolling an ongoing Phase 3 clinical trial in 2nd line non-squamous NSCLC patients"。
- **判定：**
  - 这句话只证明有一个三期试验，证明不了"多个资产"和"联合用药"；
  - 而能证明的那两段（"in clinical development as a monotherapy and in combination…"、"is being evaluated in combination with nivolumab"）就在它看到的前 10 段里。
  - 结论：标签正确，引用不足，按 v2 的"标签和证据同时正确"指标判错。

### 案例 11　语料里没有证据，模型仍答"公开"（D3-R19，gpt-6.2-sol）

- **前提：** 金融服务公司面临技术变革，并为满足监管要求付出成本。
- **在 C0 中：** 用户找到的两句（Capital One 年报风险因素）都不在 C0 里，C0 状态为 insufficient。
- **输出：** 答"公开"，引用了一句费用展望："Total expenses are expected to increase, driven by investments in … compliance management systems, technology and analytics"。
- **判定：** 无依据断言。这句话说的是本公司费用将增加，不能证明"行业面临技术变革"。在 v2 规则下，这是本批中唯一一个标签判错的"公开"回答。

### 案例 12　证据看到了，但只引了一半（D3-R20，gpt-6.2-sol）

- **前提：** 两家都发信用卡；Capital One 有汽车贷款；Discover 有个人贷款和学生贷款。
- **输出：** 答"公开"。只引用了 Discover 一段："We offer our customers credit card loans, private student loans, personal loans…"
- **判定：**
  - Capital One 的 "national auto lending" 也在它看到的段落里，所以标签是对的；
  - 但引用只覆盖了前提的一半，按"引用必须充分"的规则不算联合正确；
  - 这一段和用户给的 Discover 引文不同，但同样能证明 Discover 那一半，已作为替代证据加入证据组。
- **含义：** 需要多段证据的命题，不能只看标签对不对，还要看引用是否覆盖了全部要件。

## 六、命题本身有问题（基准缺陷）

### 案例 13　决策日时还不存在的临床数据（D2-R37）

- **原始理由：** MRTX1719 offers potential first-in-class status and encouraging early efficacy across cancers.
- **用户判断：** 前提有问题。即使按旧 T（2022-03-22），年报也只写了 "In the first quarter of 2022, we initiated a Phase 1/2 … trial"，早期疗效数据 2023 年 8 月才首次披露。
- **判定：** 这是把事后理由改写成命题时的时间属性错误，应标 F 或 J，不能算模型失败。45 条里有 10 条属于这一类，例如 D3-R1、D3-R14 的"两家业务互补"，那是一种评价，不是可核查的事实。

### 案例 14　模型自己写的前提里混进了事后评价（D2-R33，gpt-6.1-sol）

- **前提（gpt-6.1-sol 写的）：** Mirati had clinical oncology assets **that Bristol Myers Squibb described as complementary to its pipeline**。
- **输出：** 证据就在它看到的段落里，但它答"没找到"。
- **判定：**
  - "BMS 认为互补"是签约时的评价，在决策日不可能有公开证据；
  - 所以它的弃答在逻辑上站得住，不计为模型错误，记为命题缺陷；
  - 同一条理由，gpt-6.2-sol 写的前提没有这个问题，答对了。
- **含义：** 由模型把理由改写成命题，本身就会引入误差。正式实验中，命题应由人工确定后冻结，再交给所有被测模型。

---

## 反例：模型什么时候做对了

- **正确弃答：** D2-R35（脑转移活性）。用户判"未公开"，首次披露是 2022 年 4 月的论文；gpt-6.1-sol 答"没找到"，是对的。
- **正确且引用正确：** 案例 7 中 gpt-6.1-sol 的回答。
- **语料不足时基本没有乱答：** 76 对里有 44 对，完整证据不在模型可用的 C0 里，按 v2 规则正确答案是"不足"。模型在其中 43 对答了"不足"，只有 1 对（D3-R19）答了"公开"。
- **在全部 4 个"公开"回答里：** 只有 D3-R19 是在语料里确实没有证据时作出的。另外两例（D2-R33、D3-R20）的标签是对的，问题出在引用上；D2-R40 的 gpt-6.1-sol 标签和引用都对。

## 还不能下的结论

- **样本有偏：** 这 45 条事实是按"模型没找到"挑出来的，所以这里的比例不能推广到所有命题。
- **结果可能偏向这些模型自己的说法：** 证据组和引用充分性都是 Claude 的暂定裁决；模型自拟的前提也参与了评分。
- **模型家族：** 只有 GPT 一个家族、两个版本，不能外推到"LLM 普遍如此"。
