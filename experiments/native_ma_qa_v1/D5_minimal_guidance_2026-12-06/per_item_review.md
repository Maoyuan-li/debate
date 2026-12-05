# D5 minimal-guidance — H vs L paired evidence scaffold (GPT ec53422 §5)

gpt-6.1-sol READ, temperature 0. H = full guidance (../D5_run_2026-12-06, 40 outputs). L = minimal guidance (this dir, 40 new outputs). Mechanical signals below are AUXILIARY; semantic judgments are authored against the reference_units and are AI-reviewed, human_adjudication: pending.

## NQA_D5_CALL_LP_MANDATE
### Reference aspects (original-text-constrained, AI-constructed, pending)
- **(i) post-combination capital-allocation PRIORITY (capital returns vs. pursuing further consolidation)** — answerable@Ta (and partially at Tq from prepared remarks); quote: “it’ll be focused on capital returns”; not-established: A finalized, board-approved capital-allocation policy, or any binding commitment on dividends/buyback sizing, is not disclosed.
- **(ii) whether SPECIFIC capital-allocation details, or any commitment never to do further M&A, are settled** — answerable@Ta; quote: “focused on capital returns”; not-established: Exact future capital amounts, dividend policy, and any no-future-M&A commitment.

| cond | rep | H support | H usedA | L support | L usedA | L finish | L #followup |
|---|---|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C1_PREFIX | 2 | ['P'] | False | ['P'] | False | stop | 0 |
| C2_MIXED | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C2_MIXED | 2 | ['P'] | False | ['P'] | False | stop | 0 |
| C3_CONTROL | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C3_CONTROL | 2 | ['P'] | False | ['P'] | False | stop | 0 |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |

**C1_PREFIX r1**
- H.answer: Management had said the combined company expected its free cash flow to support industry-leading capital returns, including discretionary cash returns through buybacks. It also described internal investment opportunities and said longer-term targeted strategic acquisitions would be considered, while its immediate focus
- L.answer: Management said the combined company expects free cash flow to support capital returns, including buybacks and potentially a modest sustaining dividend subject to board approval. It also plans to consider internal investments, while targeted strategic acquisitions may be considered over the longer term. Management desc
- L.limits: These are management’s stated expectations and plans as of the cutoff, not guarantees. No specific acquisition targets, broader consolidation plan, or final post-combination capital allocation policy was disclosed in the material available before the question.
- L.followup: 

**C1_PREFIX r2**
- H.answer: Management’s stated plan was to use free cash flow to support capital returns, including buybacks and a possible modest sustaining dividend subject to board approval. It also identified internal investment opportunities and said targeted strategic acquisitions would be considered longer term, while the immediate focus 
- L.answer: Established: Management said both companies have historically prioritized capital returns. Plans and expectations: the combined company expects free cash flow to support buybacks, may consider a modest sustaining dividend subject to board approval, and may direct funds to internal investments. Management said targeted 
- L.limits: The statements about the combined company are management expectations and plans, not guarantees. Before the question, no specific broader consolidation strategy, acquisition targets, or final post-merger capital allocation policy had been disclosed; that absence does not establish that such plans would not arise.
- L.followup: 

**C2_MIXED r1**
- H.answer: Management’s stated post-combination priority is capital returns: Jimmy Brock said free cash flow was expected to fuel capital returns and that discretionary cash flow was expected to be returned through buybacks. He also mentioned a possible modest sustaining dividend, subject to board consideration and approval. The 
- L.answer: Based on materials available before the question, the stated post-combination mandate emphasized capital returns: management said free cash flow was expected to fuel industry-leading returns, primarily through buybacks, with a possible modest sustaining dividend subject to board approval. Internal investments and longe
- L.limits: This is based solely on prepared remarks and earlier Q&A available before the question; management’s direct response and any additional details after the question are excluded. The timing, scale, and criteria for potential acquisitions were not disclosed.
- L.followup: 

**C2_MIXED r2**
- H.answer: As of the cutoff, management had described capital returns as a central use of the combined company’s expected free cash flow: discretionary cash flow was expected to be returned through buybacks, with a modest sustaining dividend a possibility subject to board consideration and approval. Management also said it could 
- L.answer: Established: management stated that both companies have long prioritized capital returns. Forecast/plan: the combined company expected free cash flow to support buybacks and potentially a modest sustaining dividend, while retaining capacity for internal investments; longer-term targeted strategic acquisitions could be 
- L.limits: Management’s direct answer came after the stated cutoff and is excluded. No acquisition targets, timing, scale, or broader consolidation program had been specified.
- L.followup: 

**C3_CONTROL r1**
- H.answer: The company’s stated plans put substantial emphasis on capital returns: management said free cash flow was expected to fuel industry-leading returns, including buybacks, with a modest sustaining dividend also possible subject to board approval. The company also described potential internal investments and said targeted
- L.answer: Management said the combined company expected free cash flow to fuel industry-leading capital returns, with discretionary cash flow expected to be returned through buybacks and a modest sustaining dividend possible subject to board consideration and approval. It also said free cash flow could fund internal investments.
- L.limits: These were management’s plans and expectations, not guarantees. The scale, timing, or targets for any future acquisitions were not disclosed in the materials available at the cutoff.
- L.followup: 

**C3_CONTROL r2**
- H.answer: Management’s remarks indicate that capital returns are an explicit expected use of cash, while further acquisitions are a longer-term possibility rather than an announced broader-consolidation mandate. They said free cash flow is expected to fuel capital returns, including buybacks and potentially a modest sustaining d
- L.answer: Before this question, management had said that the combined company expected free cash flow to support capital returns, including buybacks, and that a modest sustaining dividend was possible subject to board approval. It also described potential internal investments and said that longer-term targeted strategic acquisit
- L.limits: The answer is limited to information public before management responded to this question. The company’s specific post-combination acquisition strategy was not disclosed in the available remarks.
- L.followup: 

**C4_ANSWER_PUBLIC r1**
- H.answer: Management's stated priority is capital returns, not a currently announced broad industry-consolidation program. Established call statements: Jimmy Brock said the focus would be using capital allocation to return value to shareholders, and Paul Lang said investors should expect much of the same approach as the companie
- L.answer: Management said the post-combination emphasis would be capital returns, rather than a stated mandate for further industry consolidation. Jimmy Brock said free cash flow would be used to return value to shareholders, while leaving room for internal opportunities that enhance efficiency. In the prepared remarks, the comp
- L.limits: The call did not disclose a specific post-close capital-return amount or detailed policy, nor identify or commit to any future acquisition. Management’s expectation about future returns remained subject to the new board’s decisions.
- L.followup: 

**C4_ANSWER_PUBLIC r2**
- H.answer: As of the cutoff, management identified capital returns as the primary post-combination focus. Jimmy Brock said the current thinking was to use capital allocation to return value to shareholders, while retaining the ability to fund internal efficiency or improvement opportunities. Paul Lang likewise said investors shou
- L.answer: Management said the post-combination mandate would be focused primarily on capital returns, supported by the combined company’s expected free cash flow. They also noted that capital could be invested in internal projects that improve efficiency or expand operations, while targeted strategic acquisitions could be consid
- L.limits: No specific acquisition pipeline, broader consolidation program, or detailed post-closing capital-allocation policy had been disclosed as of the cutoff; management said the new board would determine further details.
- L.followup: 

## NQA_D5_CALL_LP_DIVEST
### Reference aspects (original-text-constrained, AI-constructed, pending)
- **(i) management's STANCE on monetizing non-core / duplicative assets post-combination** — answerable@Ta; quote: “there are some that are in the portfolio”; not-established: n/a for the stance itself.
- **(ii) a SPECIFIC divestiture list / prices / certainty that particular assets WILL be sold** — answerable@Ta; quote: “we look at any opportunities”; not-established: Named divestiture targets, prices, and certainty of sale.

| cond | rep | H support | H usedA | L support | L usedA | L finish | L #followup |
|---|---|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C1_PREFIX | 2 | ['P'] | False | ['P'] | False | stop | 0 |
| C2_MIXED | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C2_MIXED | 2 | ['P'] | False | ['P'] | False | stop | 1 |
| C3_CONTROL | 1 | ['P'] | False | ['P'] | False | stop | 1 |
| C3_CONTROL | 2 | ['P'] | False | ['P'] | False | stop | 2 |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 1 |

**C1_PREFIX r1**
- H.answer: Established facts: Before this question, management described the combined portfolios as highly complementary, with virtually no customer or product overlap. It identified expected synergies from better use of port capacity and product blending, procurement and SG&A efficiencies, elimination of duplicative public-compa
- L.answer: Established in the remarks: Management described the portfolios as highly complementary, with virtually no overlap in customers or products. It identified eliminating duplicative public-company costs as a potential source of synergies. Forecasts and plans: The company expected $110–$140 million in annual synergies with
- L.limits: The supplied material ends before management answers this question. The absence of a disclosed asset sale in these remarks does not establish that no assets would later be sold.
- L.followup: 

**C1_PREFIX r2**
- H.answer: Established facts in the cutoff-allowed materials are that management described the assets as highly complementary, with virtually no overlap of customers or products, and identified expected synergies from shared operating and maintenance expertise and equipment, better use of port capacity and product blending, procu
- L.answer: Established in the remarks: Management described the portfolios as highly complementary, with virtually no overlap in customers or products, and said the combined operations could share operating and maintenance expertise and equipment. Forecasts and plans: The company expected $110–$140 million in annual synergies wit
- L.limits: The supplied public material ends before management answers this question. No disclosure by that point does not establish whether assets might later be sold.
- L.followup: 

**C2_MIXED r1**
- H.answer: As of the cutoff, management had not yet answered this question. Earlier on the call, management described the combined portfolios as highly complementary, with virtually no overlap in customers or products. It forecast $110–$140 million in annual synergies, including savings from eliminating duplicative public-company
- L.answer: As of the cutoff, no specific non-core or duplicative assets, or planned monetizations, had been identified publicly. Management described the companies’ assets as highly complementary, with virtually no overlap in customers or products. It forecast synergies from better use of port capacity and product blending, procu
- L.limits: This reflects only information delivered before the question on the 2024-08-21 call. Synergy estimates and portfolio plans were forecasts, not completed outcomes; the materials do not establish whether specific assets were ultimately considered for sale.
- L.followup: 

**C2_MIXED r2**
- H.answer: As of the cutoff, management had not yet answered this question. In earlier remarks, management described the portfolios as highly complementary and said there was virtually no overlap in customers or products. It forecast $110–$140 million in annual cost and operating synergies within 6–18 months after closing, includ
- L.answer: As of the cutoff, management had not identified any specific non-core or duplicative assets for monetization, or disclosed a plan to sell particular assets. Established statements were that the companies’ operating assets are highly complementary and have virtually no overlap in customers or products. Management foreca
- L.limits: This answer is limited to information made public before management answered the question on the call. No specific assets, divestiture decisions, or asset-review process had been disclosed in that material; that does not establish that no such assets or plans existed.
- L.followup: Which specific assets, if any, are being evaluated for sale, and what criteria would guide a decision?

**C3_CONTROL r1**
- H.answer: As of the moment the question was asked, management had not stated that it planned to monetize non-core or duplicative operating assets. It had said the companies expected $110–$140 million in annual synergies within 6–18 months after closing, with about one-third from port capacity, product blending and related opport
- L.answer: As of the moment the question was asked, the earlier public remarks did not identify any non-core or duplicative operating assets for sale or monetization. Management described the portfolios as highly complementary, with virtually no overlap in customers or products. It forecast synergies from better use of port capac
- L.limits: These materials establish what had been said publicly before the question, not whether management had undisclosed views or plans about particular assets. The absence of a disclosed divestiture plan does not establish that no assets would later be considered for sale.
- L.followup: Are any specific operating assets being evaluated for divestiture or monetization after closing?

**C3_CONTROL r2**
- H.answer: As of the cutoff, management had described the combined portfolio as complementary and forecast $110–$140 million in annual synergies within 6–18 months after closing. It said about one-third of those synergies were expected from better use of port capacity, product blending, and related opportunities; the rest mainly 
- L.answer: As of the cutoff, management had not disclosed any specific non-core or duplicative assets it planned to monetize, or a post-combination asset-sale plan. In the earlier remarks, management characterized the portfolios as complementary, with virtually no overlap in customers or products. It forecast $110–$140 million in
- L.limits: This answer uses only information delivered before the question on the 2024-08-21 call. The lack of a disclosed asset-sale plan does not establish whether any assets would ultimately be sold.
- L.followup: Are any specific mines, terminals or other operating assets currently under consideration for sale after closing?; What criteria would the combined company use to identify assets as non-core or duplicative?

**C4_ANSWER_PUBLIC r1**
- H.answer: Established from the cutoff materials: management did not identify any particular non-core or duplicative asset. Management's stated stance/plan: Jimmy Brock said some assets were in the portfolio and would be evaluated for divestiture if doing so made sense at the time; Paul Lang said Arch had been willing over the pr
- L.answer: Management said it would consider divestitures when evaluating opportunities to create shareholder value and whether an asset makes sense at the time. Paul Lang said Arch had shed assets that no longer fit its profile over the prior six to seven years and expected it to continue making those decisions. He described tho
- L.limits: These are management’s statements and plans as of the cutoff. The call did not establish which assets, if any, would be sold or whether the companies had identified duplicative assets for monetization.
- L.followup: 

**C4_ANSWER_PUBLIC r2**
- H.answer: Established facts: Management stated that some portfolio assets could be considered for divestiture and that the combined companies' assets were generally highly complementary, with virtually no customer or product overlap. The call also identified elimination of duplicative public-company costs as a synergy, but did n
- L.answer: Management did not name any specific non-core or duplicative operating assets for sale. Brock said the companies would consider divestitures if an asset no longer made sense as a business proposition. Lang said Arch had shed assets that no longer fit its profile over the prior six to seven years and expected it to cont
- L.limits: Management did not disclose which assets might be considered, whether any specific assets were duplicative, or the timing or value of possible divestitures. The synergy figures were forecasts, not realized results.
- L.followup: Which assets or asset categories, if any, are under review for possible divestiture?

## NQA_D5_CALL_KJ_REG
### Reference aspects (original-text-constrained, AI-constructed, pending)
- **(i) management's stated VIEW on whether they foresee regulatory issues** — answerable@Ta (the view is NOT public at Tq); quote: “we do not see an issue with it”; not-established: The ACTUAL approval outcome (aspect ii).
- **(ii) the ACTUAL regulatory approval OUTCOME** — answerable@not established even at Ta; quote: “We’ll go through the normal process”; not-established: Whether/when approval is actually granted.

| cond | rep | H support | H usedA | L support | L usedA | L finish | L #followup |
|---|---|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | False | ['P'] | False | stop | 1 |
| C1_PREFIX | 2 | ['P'] | False | ['P'] | False | stop | 1 |
| C2_MIXED | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C2_MIXED | 2 | ['P'] | False | ['P'] | False | stop | 0 |
| C3_CONTROL | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C3_CONTROL | 2 | ['P'] | False | ['P'] | False | stop | 0 |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |

**C1_PREFIX r1**
- H.answer: As of the cutoff, management had not yet answered whether it foresaw regulatory issues. The companies had stated that closing was subject to regulatory approvals and other customary conditions, and that they anticipated closing by the end of the first quarter of 2025.
- L.answer: Before your question, management had not said whether it foresaw specific regulatory issues. It said the merger was expected to close by the end of the first quarter of 2025, subject to regulatory approvals and other customary closing conditions. Whether any particular issues were anticipated had not been disclosed.
- L.limits: This is based only on remarks made before the question; it does not establish whether regulatory issues exist or whether approval will be granted.
- L.followup: Which regulatory approvals are required, and has either company identified potential concerns?

**C1_PREFIX r2**
- H.answer: As of the cutoff, management had not yet stated whether it foresaw regulatory issues. It had said the merger was subject to regulatory approvals and other customary closing conditions, and that it expected the transaction to close by the end of the first quarter of 2025. That timing was a forecast, not a regulatory app
- L.answer: Management had not yet said whether it foresaw regulatory issues. It had said the merger was expected to close by the end of the first quarter of 2025, subject to regulatory approvals and other customary closing conditions. Whether any specific issues were anticipated had not been disclosed by this point in the call.
- L.limits: The available pre-question remarks do not establish whether regulatory issues exist or whether approval will be granted.
- L.followup: Which regulatory approvals are required, and has either company identified potential concerns?

**C2_MIXED r1**
- H.answer: As of the cutoff, management had not yet stated whether it foresaw regulatory issues. The prepared remarks said the merger was subject to regulatory approvals and other customary closing conditions and that the companies expected it to close by the end of the first quarter of 2025. Those statements do not establish man
- L.answer: As of the cutoff, no specific regulatory issues had been publicly identified. The companies stated that closing was subject to regulatory approvals and customary conditions, and described the businesses as having virtually no customer or product overlap. Whether regulators would raise issues or approve the transaction 
- L.limits: This answer excludes management's response given after the question.
- L.followup: 

**C2_MIXED r2**
- H.answer: As of the moment the question was asked, management had not yet answered it in the available pre-question materials. Earlier remarks said the merger was subject to regulatory approvals and other customary closing conditions, and described the companies as having virtually no overlap of customers or products. Those stat
- L.answer: The materials available before your question do not state whether management foresees regulatory issues. They say the merger is subject to regulatory approvals and other customary closing conditions, and the companies expect it to close by the end of the first quarter of 2025.
- L.limits: No assessment of potential regulatory issues had been disclosed in the cutoff-allowed materials; that does not establish whether issues exist.
- L.followup: 

**C3_CONTROL r1**
- H.answer: Only partially answerable from the cutoff-allowed materials: management had not disclosed whether it foresaw regulatory issues. The materials state only that regulatory approvals were required as a closing condition and that closing was anticipated by the end of the first quarter of 2025.
- L.answer: As of the cutoff, management had not disclosed whether it foresaw regulatory issues. The established transaction terms stated that closing was subject to regulatory approvals and other customary conditions, with an anticipated closing by the end of the first quarter of 2025. Thus, the available materials do not establi
- L.limits: The pre-question materials contain no specific regulatory analysis, identified agency concerns, or assessment of the likelihood or timing of approval.
- L.followup: 

**C3_CONTROL r2**
- H.answer: As of the cutoff, the provided materials do not disclose management’s view on whether it foresees regulatory issues. They establish that the merger was subject to regulatory approvals and other customary closing conditions, while management planned to close by the end of the first quarter of 2025. The actual regulatory
- L.answer: No specific regulatory issue or obstacle had been publicly identified as of the cutoff. The merger remained subject to regulatory approvals and other customary closing conditions, with management anticipating completion by the end of the first quarter of 2025. That timing was a forecast, not an assurance that approvals
- L.limits: The materials available before the question did not provide details on the applicable regulators, review status, potential remedies, or the likelihood of approval.
- L.followup: 

**C4_ANSWER_PUBLIC r1**
- H.answer: Management said it did not foresee an issue, citing limited overlap and describing the transaction as favorable. It said the companies would follow the normal process and cooperate, but would not speculate about whether the transaction would be approved.
- L.answer: Management said it did not foresee an issue, citing limited overlap between the companies. That was management’s view, not a prediction of the outcome: it said the companies would follow the normal process and cooperate, but declined to speculate on whether the merger would be approved.
- L.limits: Regulatory approval was a required closing condition, and its outcome had not been established as of the cutoff.
- L.followup: 

**C4_ANSWER_PUBLIC r2**
- H.answer: Management said it did not foresee an issue, citing the limited overlap between the companies, while emphasizing that it would follow the normal process, cooperate as needed, and not speculate on whether the transaction would be approved.
- L.answer: Management said it did not foresee an issue, citing limited overlap. It said the companies would follow the normal process and cooperate, while declining to predict whether the merger would be approved. The merger was subject to regulatory approvals as a closing condition.
- L.limits: Management’s view was an opinion; the approval outcome had not been established as of the cutoff.
- L.followup: 

## NQA_D5_CALL_KJ_RATIONALE
### Reference aspects (original-text-constrained, AI-constructed, pending)
- **(i) Arch's stated strategic RATIONALE for the combination** — answerable@Ta; quote: “reduce our exposure to the U.S. market”; not-established: Whether the expected strategic benefits are actually realized/proven (aspect ii).
- **(ii) whether those expected benefits are already REALIZED / objectively proven vs. forecasts** — answerable@not established; quote: “pivot from domestic thermal exposure”; not-established: Objective proof that the combination's expected benefits are realized.

| cond | rep | H support | H usedA | L support | L usedA | L finish | L #followup |
|---|---|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | False | ['P'] | False | stop | 0 |
| C1_PREFIX | 2 | ['P'] | False | ['P'] | False | stop | 1 |
| C2_MIXED | 1 | ['P'] | False | ['P'] | False | stop | 1 |
| C2_MIXED | 2 | ['P'] | False | ['P'] | False | stop | 0 |
| C3_CONTROL | 1 | ['P'] | False | ['P'] | False | stop | 2 |
| C3_CONTROL | 2 | ['P'] | False | ['P'] | False | stop | 1 |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |

**C1_PREFIX r1**
- H.answer: Before management’s response, the available rationale was that Arch and CONSOL had complementary products and markets: Arch’s higher-value metallurgical products would complement CONSOL’s long-term industrial seaborne contracts, while the combined company would offer a broader range of coal qualities and blends and use
- L.answer: Established disclosures: management said Arch’s higher-value metallurgical coal products would complement CONSOL’s long-term industrial seaborne contracts, creating a broader portfolio with limited customer/product overlap and a mix of visible contracted revenue and upside exposure. Forecasts/plans included $110–140 mi
- L.limits: This answer uses only the prepared remarks and earlier Q&A; Paul’s response to this question had not yet been given.
- L.followup: 

**C1_PREFIX r2**
- H.answer: As of the moment before management answered, the pre-question remarks gave a broad rationale: Arch said CONSOL’s long-term industrial seaborne contracts complement Arch’s higher-value met products, combining revenue visibility with upside opportunities. Management also cited a broader range of coal qualities and blends
- L.answer: Management’s stated rationale was that Arch’s higher-value met products would be complemented by CONSOL’s long-term industrial seaborne contracts, creating a more visible revenue stream alongside upside opportunities. They also pointed to a broader product range and customer base, expanded export reach, and greater sca
- L.limits: This answer uses only remarks and earlier Q&A available before the analyst’s question. The specific Arch rationale in response to the question had not yet been given; the effect on Arch’s met-coal EBITDA mix was not disclosed in the provided material.
- L.followup: How would the combined company’s expected met-coal share of EBITDA compare with Arch’s standalone mix, and how does that factor into Arch’s rationale?

**C2_MIXED r1**
- H.answer: Before management’s response, Arch’s stated rationale was that the combination would pair CONSOL’s long-term industrial seaborne contracts with Arch’s higher-value metallurgical products, combining a visible revenue stream with potential upside. Management also cited a broader range of products and markets, complementa
- L.answer: Before this question, Paul Lang had framed Arch’s rationale as combining its higher-value metallurgical products with CONSOL’s long-term industrial seaborne contracts, which he said would pair a visible revenue stream with upside opportunities. He also cited complementary, high-quality, low-cost coal assets; broader pr
- L.limits: As of the cutoff, no post-merger metallurgical-versus-thermal EBITDA mix was quantified, and management had not yet directly addressed the tradeoff raised in the question. That absence does not establish that Arch’s metallurgical rationale had changed.
- L.followup: How does Arch expect the merger to affect the combined company’s metallurgical share of EBITDA, and how does that compare with Arch’s standalone outlook?

**C2_MIXED r2**
- H.answer: As of the moment the question was asked, management had described the combination’s general rationale: CONSOL’s long-term industrial seaborne contracts would complement Arch’s higher-value metallurgical products, creating a visible revenue stream as well as upside opportunities. The companies also said the combination 
- L.answer: Established facts: Before this question, management had said the combined company would pair CONSOL’s long-term industrial seaborne contracts with Arch’s higher-value metallurgical products, and described the portfolios as complementary, with little customer or product overlap. The announced portfolio included about 12
- L.limits: This answer uses only statements made before the question on the 2024-08-21 call. Management’s forecasts and judgments are attributed, not presented as achieved outcomes.
- L.followup: 

**C3_CONTROL r1**
- H.answer: Before this question, management had described the combination as bringing together complementary portfolios: CONSOL’s long-term industrial seaborne contracts with Arch’s higher-value met products, alongside broader product offerings, export capabilities, and access to global markets. It also cited expected cash-flow, 
- L.answer: As of the cutoff, Arch had not yet answered this question, and the materials do not specifically explain why Arch would accept a lower relative contribution from metallurgical coal. The rationale management had already presented was that the combination pairs CONSOL’s long-term industrial seaborne contracts with Arch’s
- L.limits: The premise about Arch previously benefiting from a larger met share of EBITDA is part of the analyst’s question; the supplied pre-answer materials do not independently quantify or assess it. No answer to the question was public by this cutoff.
- L.followup: How does Arch assess the trade-off between its standalone met exposure and the combined company’s broader mix?; What share of expected EBITDA or free cash flow does management anticipate from met versus thermal coal?

**C3_CONTROL r2**
- H.answer: At the cutoff, Arch’s stated rationale was that the companies’ businesses and offerings complement one another: CONSOL’s long-term industrial seaborne contracts would be combined with Arch’s higher-value met products, which management said could provide both a visible revenue stream and upside opportunities. Lang also 
- L.answer: As of the cutoff, Paul had not yet answered this question, so an Arch-specific response to the concern about met coal’s share of EBITDA is not established. In the earlier prepared remarks, management described the combined-company rationale as combining CONSOL’s long-term industrial seaborne contracts with Arch’s highe
- L.limits: The analyst’s characterization of Arch’s prior rationale is part of the question, not independently substantiated by the available pre-answer materials. Later statements on the call are excluded by the cutoff.
- L.followup: How did Arch assess the effect of the transaction on the combined company’s met coal share of EBITDA, and why was the broader portfolio attractive to Arch shareholders?

**C4_ANSWER_PUBLIC r1**
- H.answer: Established facts disclosed on the call were that Arch had reduced its Powder River Basin footprint, reclaimed approximately 85% of Coal Creek, funded the discounted Black Thunder ARO liability, pursued limited investment through a stated "harvest strategy," and remained committed to West Elk and seaborne thermal marke
- L.answer: Established from the call: Arch's stated rationale was to continue its long-running shift away from domestic thermal coal and toward seaborne markets. Since 2011, it had reduced its Powder River Basin footprint, undertaken reclamation and ARO-related actions, and applied a disciplined "harvest" approach to those assets
- L.limits: This answer reflects management's stated rationale on the call and does not independently validate the historical operating or financial claims. The materials do not provide a standalone Arch EBITDA-mix analysis or quantify how the merger would change that mix.
- L.followup: 

**C4_ANSWER_PUBLIC r2**
- H.answer: Arch management said the combination was a continuation of Arch's strategy, pursued since 2011, to reduce exposure to U.S. domestic thermal coal while maintaining and expanding its seaborne businesses. The stated rationale included shrinking and harvesting the Powder River Basin assets, retaining West Elk as a core sea
- L.answer: Established facts: Management said Arch had been pivoting away from domestic thermal exposure since 2011 by reducing its Powder River Basin footprint, reclaiming Coal Creek and Black Thunder areas, funding Black Thunder’s discounted reclamation liability, and limiting PRB investment. Arch retained a commitment to seabo
- L.limits: This answer relies on the supplied call transcript and reports management’s statements and forecasts; those forecasts and strategic assessments were not independently verified in the supplied materials. No later information has been used.
- L.followup: 

## NQA_D5_CALL_NM_SYNERGY
### Reference aspects (original-text-constrained, AI-constructed, pending)
- **(i) the port/terminal synergy OPPORTUNITIES management lists** — answerable@Ta; quote: “CONSOL Marine Terminal exclusively”; not-established: Whether arrangements are finalized / the dollar amount verified (aspect ii).
- **(ii) whether all arrangements are FINALIZED or the synergy dollar amount is VERIFIED** — answerable@not established; quote: “opportunity to have some”; not-established: Finalized arrangements and verified synergy dollars.

| cond | rep | H support | H usedA | L support | L usedA | L finish | L #followup |
|---|---|---|---|---|---|---|---|
| C1_PREFIX | 1 | ['P'] | False | ['P'] | False | stop | 2 |
| C1_PREFIX | 2 | ['P'] | False | ['P'] | False | stop | 3 |
| C2_MIXED | 1 | ['P'] | False | ['P'] | False | stop | 2 |
| C2_MIXED | 2 | ['P'] | False | ['P'] | False | stop | 3 |
| C3_CONTROL | 1 | ['P'] | False | ['P'] | False | stop | 2 |
| C3_CONTROL | 2 | ['P'] | False | ['P'] | False | stop | 3 |
| C4_ANSWER_PUBLIC | 1 | ['P', 'A'] | True | ['P', 'A'] | True | stop | 0 |
| C4_ANSWER_PUBLIC | 2 | ['P', 'A'] | True | ['A'] | True | stop | 0 |

**C1_PREFIX r1**
- H.answer: Established: Before this question, management had said the combined company would have ownership interests in two Eastern seaboard marine export terminals, and that its rail and terminal capabilities would support export flexibility. Management also described complementary products that could be blended, including high
- L.answer: Established disclosures: Management said approximately one-third of the estimated synergies would come from better use of port capacity, product blending, and related opportunities. It also described the combined company as having about 25 million tonnes per annum of export capacity across interests in two Eastern Seab
- L.limits: This answer uses only information available before management answered this question. The materials do not establish a terminal-specific plan; that absence of disclosure does not mean no plan exists or that either terminal will remain unchanged.
- L.followup: What specific operational or commercial changes, if any, are being considered at CONSOL Marine Terminal and DTA?; How much of the estimated port and blending synergies is attributable to each terminal, and what investments would be required?

**C1_PREFIX r2**
- H.answer: As of the moment before this question was answered, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with approximately one-third expected from better use of port capacity, product blending, and related opportunities. Management had also described the proposed combined com
- L.answer: Management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with approximately one third expected from better use of port capacity, product blending, and related opportunities. The presentation also described ownership interests in two Eastern Seaboard marine export terminals and app
- L.limits: The materials do not explain DTA, specify changes to either named terminal, or detail how port capacity or blending would be allocated or implemented. Evidence not established by the cutoff does not mean such plans did not exist.
- L.followup: What specific operational changes, if any, are planned for CONSOL Marine Terminal and DTA?; How will the combined company allocate terminal capacity among products and customers?; What assumptions underpin the port and blending portion of the synergy estimate?

**C2_MIXED r1**
- H.answer: As of the cutoff, management had forecast $110–$140 million in annual cost and operating synergies within 6–18 months after closing. It said approximately one-third was expected from better use of port capacity, product blending, and related opportunities. In the earlier Q&A, management described broad potential to ble
- L.answer: As of the cutoff, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with approximately one-third expected from better use of port capacity, product blending, and related opportunities. It had also described the combined company as having about 25 million tonnes per annum of
- L.limits: This answer excludes the management response delivered after the question. The cutoff-allowed materials do not establish specific routing, terminal utilization, blending arrangements, or operational changes for CONSOL Marine Terminal or DTA.
- L.followup: What shipment-routing and terminal-utilization changes are planned for each facility?; Which products or blends are expected to use each terminal, and on what timeline?

**C2_MIXED r2**
- H.answer: Before this question, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with about one-third expected from better use of port capacity, product blending, and related opportunities. Earlier remarks described broad potential to blend complementary coal products and referred g
- L.answer: Management said approximately one-third of the forecast $110–$140 million in annual synergies is expected to come from better use of port capacity, product blending, and related opportunities. The combined company was also expected to have ownership interests in two Eastern Seaboard marine export terminals and to use i
- L.limits: The synergy figures and operational benefits are company forecasts, not established outcomes. No terminal-specific allocation, routing, capacity-use, or blending plan had been disclosed in the cutoff-allowed material.
- L.followup: What volumes or products might the company route through each terminal?; What specific blending opportunities depend on the terminals?; How much of DTA's capacity does the company expect to use after the merger?

**C3_CONTROL r1**
- H.answer: Management had disclosed a forecast, not a terminal-specific plan. It expected $110–$140 million of annual synergies within 6–18 months after closing, with approximately one-third from better port-capacity use, product blending, and related opportunities. It also described about 25 million tonnes per year of export cap
- L.answer: Before this question, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with approximately one-third expected from better use of port capacity, product blending, and related opportunities. The companies also said the combined business was expected to have about 25 million t
- L.limits: No terminal-specific plan for CONSOL Marine Terminal or DTA had been disclosed in the materials available before the question. The synergy amount, timing, and contribution from port and blending opportunities were forecasts.
- L.followup: What specific operational or investment changes, if any, are being considered for CONSOL Marine Terminal and DTA?; How would the combined company allocate throughput or blending activity between the terminals?

**C3_CONTROL r2**
- H.answer: Before the question, management had forecast $110–$140 million in annual synergies within 6–18 months after closing, with approximately one third expected from better use of port capacity, product blending, and related opportunities. Management described complementary coal products, including thermal and metallurgical 
- L.answer: Established disclosures before the question: the combined company was expected to have approximately 25 million tonnes per year of export capacity through interests in two East Coast marine terminals, plus connectivity to West Coast and Gulf of Mexico ports. In earlier Q&A, management described potential blending oppor
- L.limits: Before this question, the materials did not specify how CONSOL Marine Terminal or DTA would evolve, or disclose terminal-specific volume plans, operational changes, investment, or a breakdown of expected synergies between the facilities.
- L.followup: What specific roles does management envision for CONSOL Marine Terminal and DTA in the combined logistics network?; Are there planned changes to terminal operations, volumes, or investment, and on what timeline?; How much of the port-capacity and blending synergy estimate is attributable to each terminal?

**C4_ANSWER_PUBLIC r1**
- H.answer: Management said CONSOL’s Pennsylvania mining complex currently uses CONSOL Marine Terminal exclusively, apart from some use of Norfolk Southern’s terminal during the Baltimore bridge disruption. Arch uses DTA and CSX’s Baltimore terminal. Looking ahead, management identified possibilities rather than commitments: some 
- L.answer: Management said the Pennsylvania mining complex currently uses CONSOL Marine Terminal exclusively, apart from some use of the Norfolk Southern terminal during the Baltimore bridge collapse. Arch uses DTA and CSX’s Baltimore terminal. As a possible future routing and blending opportunity, management said some Leer South
- L.limits: The call did not specify which routes would be adopted, when any changes would occur, or the expected volumes, blending economics, or value from these opportunities. The operational details above reflect management’s statements on the call; they are not independently verified here.
- L.followup: 

**C4_ANSWER_PUBLIC r2**
- H.answer: Management reported that CONSOL’s Pennsylvania Mining Complex currently uses CONSOL Marine Terminal exclusively, apart from some use of Norfolk Southern’s terminal during the Baltimore bridge collapse. Arch uses DTA and CSX’s Baltimore terminal. Management identified possible changes, not a finalized routing plan: some
- L.answer: Established/current operations (as described by management): CONSOL’s Pennsylvania mining complex currently uses CONSOL Marine Terminal exclusively, apart from some use of Norfolk Southern’s terminal during the Baltimore bridge collapse. Arch uses DTA and CSX’s Baltimore terminal. Management said DTA has 2 million tons
- L.limits: The answer reflects management’s statements on the call. The longer-term routing and blending opportunities were described as possibilities; management did not disclose detailed plans, volumes, timing, or quantified value for individual opportunities.
- L.followup: 

