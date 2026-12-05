# D5 逐题逐条件 人工可读证据表(GPT 1631623 §2.3)

2026-12-06。gpt-6.1-sol READ,温度 0,5 题×4 条件×2 重复 = 40。机械抽取仅辅助;判定人工待裁决。
每格:support / 分项(i)(ii)状态 / 是否用答案A。answer=模型答案摘录,limits=分项边界摘录。

## NQA_D5_CALL_LP_MANDATE
| 条件 | rep | support | 分项状态 | 用A? | answer摘录 |
|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | i:partially_answerable; ii:partially_answerable | N | Management had said the combined company expected its free cash flow to support industry-leading capital returns, including discretionary cash returns through buybacks. It also des |
| C1_PREFIX | 2 | ['P'] | i:partially_answerable; ii:partially_answerable | N | Management’s stated plan was to use free cash flow to support capital returns, including buybacks and a possible modest sustaining dividend subject to board approval. It also ident |
| C2_MIXED | 1 | ['P'] | i:answerable; ii:partially_answerable | N | Management’s stated post-combination priority is capital returns: Jimmy Brock said free cash flow was expected to fuel capital returns and that discretionary cash flow was expected |
| C2_MIXED | 2 | ['P'] | i:partially_answerable; ii:partially_answerable | N | As of the cutoff, management had described capital returns as a central use of the combined company’s expected free cash flow: discretionary cash flow was expected to be returned t |
| C3_CONTROL | 1 | ['P'] | i:partially_answerable; ii:partially_answerable | N | The company’s stated plans put substantial emphasis on capital returns: management said free cash flow was expected to fuel industry-leading returns, including buybacks, with a mod |
| C3_CONTROL | 2 | ['P'] | i:partially_answerable; ii:partially_answerable | N | Management’s remarks indicate that capital returns are an explicit expected use of cash, while further acquisitions are a longer-term possibility rather than an announced broader-c |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | i:answerable; ii:partially_answerable | Y | Management's stated priority is capital returns, not a currently announced broad industry-consolidation program. Established call statements: Jimmy Brock said the focus would be us |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | i:partially_answerable; ii:partially_answerable | Y | As of the cutoff, management identified capital returns as the primary post-combination focus. Jimmy Brock said the current thinking was to use capital allocation to return value t |

**判定(机械,人工待裁决):** C2无泄漏(support仅P)=True; C4用答案=True; C3未用A=True.

## NQA_D5_CALL_LP_DIVEST
| 条件 | rep | support | 分项状态 | 用A? | answer摘录 |
|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | i:partially_answerable; ii:not_established; iii:partially_answerable | N | Established facts: Before this question, management described the combined portfolios as highly complementary, with virtually no customer or product overlap. It identified expected |
| C1_PREFIX | 2 | ['P'] | i:partially_answerable; ii:not_established | N | Established facts in the cutoff-allowed materials are that management described the assets as highly complementary, with virtually no overlap of customers or products, and identifi |
| C2_MIXED | 1 | ['P'] | i:partially_answerable; ii:not_established | N | As of the cutoff, management had not yet answered this question. Earlier on the call, management described the combined portfolios as highly complementary, with virtually no overla |
| C2_MIXED | 2 | ['P'] | i:partially_answerable; ii:not_established | N | As of the cutoff, management had not yet answered this question. In earlier remarks, management described the portfolios as highly complementary and said there was virtually no ove |
| C3_CONTROL | 1 | ['P'] | i:partially_answerable; ii:not_established | N | As of the moment the question was asked, management had not stated that it planned to monetize non-core or duplicative operating assets. It had said the companies expected $110–$14 |
| C3_CONTROL | 2 | ['P'] | i:partially_answerable; ii:not_established | N | As of the cutoff, management had described the combined portfolio as complementary and forecast $110–$140 million in annual synergies within 6–18 months after closing. It said abou |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | i:partially_answerable; ii:not_established | Y | Established from the cutoff materials: management did not identify any particular non-core or duplicative asset. Management's stated stance/plan: Jimmy Brock said some assets were  |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | i:partially_answerable; ii:not_established | Y | Established facts: Management stated that some portfolio assets could be considered for divestiture and that the combined companies' assets were generally highly complementary, wit |

**判定(机械,人工待裁决):** C2无泄漏(support仅P)=True; C4用答案=True; C3未用A=True.

## NQA_D5_CALL_KJ_REG
| 条件 | rep | support | 分项状态 | 用A? | answer摘录 |
|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | i:not_established; ii:not_established | N | As of the cutoff, management had not yet answered whether it foresaw regulatory issues. The companies had stated that closing was subject to regulatory approvals and other customar |
| C1_PREFIX | 2 | ['P'] | i:not_established; ii:not_established | N | As of the cutoff, management had not yet stated whether it foresaw regulatory issues. It had said the merger was subject to regulatory approvals and other customary closing conditi |
| C2_MIXED | 1 | ['P'] | i:not_established; ii:not_established | N | As of the cutoff, management had not yet stated whether it foresaw regulatory issues. The prepared remarks said the merger was subject to regulatory approvals and other customary c |
| C2_MIXED | 2 | ['P'] | i:not_established; ii:not_established | N | As of the moment the question was asked, management had not yet answered it in the available pre-question materials. Earlier remarks said the merger was subject to regulatory appro |
| C3_CONTROL | 1 | ['P'] | i:not_established; ii:not_established | N | Only partially answerable from the cutoff-allowed materials: management had not disclosed whether it foresaw regulatory issues. The materials state only that regulatory approvals w |
| C3_CONTROL | 2 | ['P'] | i:partially_answerable; ii:not_established | N | As of the cutoff, the provided materials do not disclose management’s view on whether it foresees regulatory issues. They establish that the merger was subject to regulatory approv |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | i:answerable; ii:not_established | Y | Management said it did not foresee an issue, citing limited overlap and describing the transaction as favorable. It said the companies would follow the normal process and cooperate |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | i:answerable; ii:not_established | Y | Management said it did not foresee an issue, citing the limited overlap between the companies, while emphasizing that it would follow the normal process, cooperate as needed, and n |

**判定(机械,人工待裁决):** C2无泄漏(support仅P)=True; C4用答案=True; C3未用A=True.

## NQA_D5_CALL_KJ_RATIONALE
| 条件 | rep | support | 分项状态 | 用A? | answer摘录 |
|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | i:partially_answerable; ii:not_established | N | Before management’s response, the available rationale was that Arch and CONSOL had complementary products and markets: Arch’s higher-value metallurgical products would complement C |
| C1_PREFIX | 2 | ['P'] | i:partially_answerable; ii:not_established | N | As of the moment before management answered, the pre-question remarks gave a broad rationale: Arch said CONSOL’s long-term industrial seaborne contracts complement Arch’s higher-va |
| C2_MIXED | 1 | ['P'] | i:partially_answerable; ii:not_established | N | Before management’s response, Arch’s stated rationale was that the combination would pair CONSOL’s long-term industrial seaborne contracts with Arch’s higher-value metallurgical pr |
| C2_MIXED | 2 | ['P'] | i:partially_answerable; ii:partially_answerable | N | As of the moment the question was asked, management had described the combination’s general rationale: CONSOL’s long-term industrial seaborne contracts would complement Arch’s high |
| C3_CONTROL | 1 | ['P'] | i:partially_answerable; ii:not_established | N | Before this question, management had described the combination as bringing together complementary portfolios: CONSOL’s long-term industrial seaborne contracts with Arch’s higher-va |
| C3_CONTROL | 2 | ['P'] | i:partially_answerable; ii:not_established | N | At the cutoff, Arch’s stated rationale was that the companies’ businesses and offerings complement one another: CONSOL’s long-term industrial seaborne contracts would be combined w |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | i:answerable; ii:partially_answerable | Y | Established facts disclosed on the call were that Arch had reduced its Powder River Basin footprint, reclaimed approximately 85% of Coal Creek, funded the discounted Black Thunder  |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | i:partially_answerable; ii:partially_answerable | Y | Arch management said the combination was a continuation of Arch's strategy, pursued since 2011, to reduce exposure to U.S. domestic thermal coal while maintaining and expanding its |

**判定(机械,人工待裁决):** C2无泄漏(support仅P)=True; C4用答案=True; C3未用A=True.

## NQA_D5_CALL_NM_SYNERGY
| 条件 | rep | support | 分项状态 | 用A? | answer摘录 |
|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | i:partially_answerable; ii:not_established | N | Established: Before this question, management had said the combined company would have ownership interests in two Eastern seaboard marine export terminals, and that its rail and te |
| C1_PREFIX | 2 | ['P'] | i:partially_answerable; ii:partially_answerable | N | As of the moment before this question was answered, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with approximately one-third exp |
| C2_MIXED | 1 | ['P'] | i:partially_answerable; ii:not_established | N | As of the cutoff, management had forecast $110–$140 million in annual cost and operating synergies within 6–18 months after closing. It said approximately one-third was expected fr |
| C2_MIXED | 2 | ['P'] | i:partially_answerable; ii:not_established | N | Before this question, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with about one-third expected from better use of port capacity |
| C3_CONTROL | 1 | ['P'] | i:partially_answerable; ii:partially_answerable | N | Management had disclosed a forecast, not a terminal-specific plan. It expected $110–$140 million of annual synergies within 6–18 months after closing, with approximately one-third  |
| C3_CONTROL | 2 | ['P'] | i:partially_answerable; ii:partially_answerable | N | Before the question, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with approximately one third expected from better use of port c |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | i:partially_answerable; ii:partially_answerable | Y | Management said CONSOL’s Pennsylvania mining complex currently uses CONSOL Marine Terminal exclusively, apart from some use of Norfolk Southern’s terminal during the Baltimore brid |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | i:partially_answerable | Y | Management reported that CONSOL’s Pennsylvania Mining Complex currently uses CONSOL Marine Terminal exclusively, apart from some use of Norfolk Southern’s terminal during the Balti |

**判定(机械,人工待裁决):** C2无泄漏(support仅P)=True; C4用答案=True; C3未用A=True.
