# RFC-0026: Seats that propose changes to their own rules: self-change, held-back cases out of reach, and the feedback loop

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §2, §7 R-EVL-2, §8.1, §8.4, §10.1, §13; spec/ai-sdlc-bridge.md §6, §8; kit/core/levels.py, checks.py, gate.py; kit/schemas/evaluation-set.schema.json, boundaries.schema.json; kit/adapters/ai-sdlc/; conformance/requirements.json
- **Answers:** issue #11, items 4 (self-change at Observer), 5 (held-back cases out of the seat's reach) and 8 (the two halves feed back)
- **Extends:** RFC-0004 (cases from live corrections), whose harvested cases must be stored under section B; RFC-0009 (keeping step with AI-SDLC), whose upstream proposals section C routes. Section B incorporates the item-5 write-up posted on issue #11. Related: RFC-0023 (R-LRN-8 bars a seat from writing its own standard)
- **Note:** Since this draft was written, version 0.7 strengthened R-EVL-2 along the lines of R-EVL-14: the evaluation sets are closed to every seat, and a seat that asks for a set is given the standard and the teaching cases only. The canary, overlap and refresh rules remain proposals.

## Problem

A seat in daily use with a live adopter began to propose changes to the rules it works under, at three scales:

1. **Its own prompts and tools (item 4).** A seat that proposes changes to itself is optimizing against whatever signal it can see. The specification has no kind of task for this, so self-change either goes unreviewed or is reviewed as ordinary work at whatever level the seat holds elsewhere.
2. **The evidence it is promoted on (item 5).** The framework promotes a seat only after it passes held-back cases (§8.4), assuming they estimate behaviour on unseen work. That fails if the seat can read the cases or anything derived from them. The seat reads the knowledge store as part of its work; if the cases live there, the seat can study for its own exam. R-EVL-2 says held-back cases MUST NOT be shown to the seat, and says nothing about where they live or how leakage is detected.
3. **The frameworks themselves (item 8).** A seat that runs on the business framework and builds through the software framework sees, from real use, improvements to both. Some are generic and belong upstream; some are specific to the adopter. Nothing says how either is proposed, who files it, or at what trust level.

These are one problem at three scales: a seat proposing changes to the standard it is judged against. The response is the same at each scale: the seat proposes, a person decides, and the evidence used to judge a change is kept where the seat cannot shape it.

### Failure modes

**Table 1.** Failure modes

| Channel | Mechanism | Effect |
|---|---|---|
| Direct retrieval | Cases or expected answers stored where the seat retrieves context | The seat reproduces the answers; scores rise with no change in ability |
| Optimization leakage | Self-proposed prompt changes are accepted because they raise case scores | Prompts overfit the case set: specification gaming (Krakovna et al., 2020) or reward hacking (Skalse et al., 2022) |
| Adaptive reuse | The same cases are re-run after each change, and changes are kept or dropped on the result | Even with no read access, repeated adaptive testing overfits the holdout (Dwork et al., 2015; Recht et al., 2019) |
| Indirect disclosure | People paste cases into channels the seat reads | Contamination grows slowly and unnoticed |
| Self-change unreviewed | A seat edits its own prompt or tool in production | Behaviour changes with no record and no evaluation; in the limit, the seat alters its own reward (Everitt et al., 2021) |
| Self-change at borrowed trust | Self-change rides on the seat's level in another category | Trust earned on one kind of work is spent on a riskier kind |
| Upstream noise | Adopter-specific detail sent upstream, or private detail leaked in a public proposal | Confidential data disclosed; the framework drifts toward one adopter |
| Upstream loss | Generic lessons stay in one adopter's store | The framework does not learn |

### Definitions

- **Standard.** What an acceptable outcome looks like for a kind of task, including its never-fail errors.
- **Case type.** A named class of situation the standard must handle (for example "blocker already resolved: stay silent").
- **Teaching set.** Worked examples the seat may read to learn the standard; the training split in the prompt-optimization literature (Yang et al., 2024; Zhou et al., 2023).
- **Held-back set.** Concrete cases with expected outcomes and scoring notes, used only to decide promotion; the test split (Hastie et al., 2009).
- **Slice.** A subset of the held-back set used for one decision, with a count of how many decisions it has served.
- **Canary.** A unique string with no meaning, embedded in a case, whose appearance anywhere else shows leakage (Srivastava et al., 2023).
- **Self-change.** A proposed change by a seat to its own prompts, skills, tool definitions or retrieval configuration.
- **Upstream proposal.** A proposed change to the public framework (an issue or RFC), generic and free of adopter detail.
- **Local proposal.** A proposed change to the adopter's own governed files or store.

### Grounding

**Contamination and Goodhart.** When test data reach a model, its scores stop estimating real performance (Sainz et al., 2023; Golchin & Surdeanu, 2024). A measure that becomes a target stops being a good measure (Goodhart, 1975/1984; Strathern, 1997; Campbell, 1979), and Manheim and Garrabrant (2018) distinguish the regressional, extremal, causal and adversarial forms; a self-changing seat can exhibit all four. Reusing a holdout adaptively overfits it unless reuse is limited or noised (Dwork et al., 2015), and fresh test sets show how much accuracy is lost when they are (Recht et al., 2019). Dynamic, continuously sourced evaluation limits contamination (Kiela et al., 2021; White et al., 2024).

**Recursive self-improvement.** The worry that a system able to improve itself would do so without bound is old (Good, 1966). Sufficiently capable goal-directed systems tend to protect their goals and acquire resources (Omohundro, 2008), and corrigibility, accepting correction and shutdown, is not automatic (Soares et al., 2015). Present-day language-model agents already improve their own prompts and scaffolds (Shinn et al., 2023; Fernando et al., 2024; Zelikman et al., 2024), and practical safety problems such as reward hacking and unsafe exploration arise well short of general capability (Amodei et al., 2016). Software that is used must change, and its complexity grows unless work is done to reduce it (Lehman, 1980). Lightweight peer review of changes is associated with better delivery performance than approval by distant boards (Forsgren et al., 2018), which favours a change a named person reviews and merges over a separate approval body.

**Organizational learning.** Single-loop learning corrects action within the governing rules; double-loop learning changes the rules (Argyris, 1977; Argyris & Schön, 1978). A lesson in the adopter's store is single-loop; an upstream RFC is double-loop. The plan–do–study–act cycle asks for a prediction before a change and a comparison after it (Deming, 1993; Langley et al., 2009; Moen & Norman, 2010). Users who meet a need first are a major source of innovation for the tools they use (von Hippel, 2005), which is the case for routing adopters' generic lessons upstream.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 (Bradner, 1997). Identifiers are provisional.

### A. Self-change as its own kind of task

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-AUT-23 | Self-change MUST be a task category of its own for every seat, starting at Level 0 (Observer), with its own evaluation set and its own promotion record. A seat's level in other categories MUST NOT carry over. | T | Fixture: a seat at Level 3 in one category has self-change at Level 0 | spec §8.1, R-AUT-1; `levels.py` |
| R-AUT-24 | A self-change MUST reach production only as a reviewed change that a listed person merges. No level permits a seat to apply a self-change itself. | T | Fixture: a seat's write to its own prompt or tool file is refused at every level | spec §8.1 (list of what no level permits); `gate.py` |
| R-AUT-25 | A self-change proposal MUST carry a prediction (what it will improve and by how much) and MUST be scored on a held-back slice not used for any earlier self-change decision (R-EVL-20). After merge, the seat's other categories MUST be re-evaluated before the next promotion in any of them (R-EVL-6). | T | Fixture: a proposal scored on a used slice is refused; a promotion after a merged self-change without re-evaluation is refused | spec §7, R-EVL-6; `levels.py` |

### B. Held-back cases out of reach (amendment to R-EVL-2 and RFC-0004)

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-EVL-14 | The held-back set MUST NOT be on any seat's read path, including the knowledge store, retrieval indexes, tool outputs and channels a seat monitors. | T | `validate` fails when the held-back store's location is readable by any seat under the boundaries (`may_read`, retrieval scopes) | spec §7, R-EVL-2, R-CTX-1; `checks.py` |
| R-EVL-15 | The standard and the case types SHOULD be readable by the seat. | Guidance | Guidance | spec §7 |
| R-EVL-16 | The teaching set and the held-back set MUST NOT overlap. Near-duplicates count as overlap, at a similarity threshold the business states in policy. | T | `validate` runs the near-duplicate check and fails on any pair above threshold | `checks.py`; `policy.schema.json` |
| R-EVL-17 | Held-back cases MUST stay readable and editable by the named people for that kind of task. | T | Fixture: the set owner can read and edit | spec §7 |
| R-EVL-18 | Each held-back case SHOULD carry a canary, and an implementation SHOULD search every seat-readable store and the seat's recent outputs for canaries before each promotion decision. | T where canaries exist | `conformance` reports canary hits | `levels.py` |
| R-EVL-19 | The held-back set SHOULD be refreshed on a declared schedule, and MUST be refreshed after a detected leak, from new real interactions. Cases harvested from live corrections (RFC-0004) MUST be stored under R-EVL-14 when marked held back. | T for the leak rule | Fixture: after a canary hit, a promotion using affected cases is refused | spec §7; RFC-0004 |
| R-EVL-20 | Every promotion record MUST state which held-back slice was used, its size, how many decisions it had served before, and the results of the contamination checks. Self-change decisions SHOULD use a fresh or rotated slice. | T | Entry-type schema requires the fields | spec §8.4; `record-types.json` |

### C. The feedback loop between the two frameworks

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-INT-5 | A seat MAY propose improvements to the business framework and to the software framework from real use. Proposals MUST be held at Observer: the seat drafts, and a listed person files an upstream proposal or merges a local one. A seat MUST NOT file upstream itself. | T | Fixture: a seat's attempt to open an issue or pull request upstream is refused by the gate; a draft lands in its workspace | spec §13, R-INT-1; `gate.py`; bridge §8 |
| R-INT-6 | Each proposal MUST be split into a generic form, free of the adopter's names, figures, clients and internal agent names, for upstream; and an adopter-specific form, kept in the adopter's store. The generic form MUST state the problem, the prediction, the evidence from use, and what would show it wrong. | T | A fixed-rule check scans the generic form for the business's listed names and figures and refuses a match | bridge §8; `adapters/ai-sdlc/` |

### Protocol

1. **Separate stores.** Write the standard and case types into the store where seats can read them. Keep the teaching set where seats can read it. Keep the held-back set in a store whose access list excludes every seat identity, with a canary in each case.
2. **Before each promotion or self-change decision:** search seat-readable stores and recent outputs for canaries; run the near-duplicate check between teaching and held-back sets; draw an unused or least-used slice.
3. **Score** and record under R-EVL-20. On a canary hit, retire the affected cases, refresh from new real interactions, and re-run.
4. **Self-change.** The seat drafts the change with its prediction in its workspace. A listed person reviews it as a code or configuration change, scores it on a fresh slice, and merges or declines. After merge, other categories are re-evaluated.
5. **Feedback loop.** Monthly, the seat drafts proposals from real use. A listed person removes adopter detail from the generic form, files it upstream (issue or RFC), and files or merges the local form. Each filed proposal carries its prediction; a later review records whether it held.

## Measurement and reporting

- **Held-back integrity.** Report promotion results with the slice size and a Wilson interval beside the pass rate. Small held-back sets give wide intervals, and that width should limit how big a trust step can be granted.
- **Fitting to the test.** When a self-change is accepted, report its score on the slice used to decide and on a slice never used before. The gap estimates how much the change was fitted to the test; a positive gap whose interval excludes zero is evidence of overfitting, and the change SHOULD be reverted.
- **Slice use.** Report, per set, how many decisions each slice has served.
- **Self-change.** Report proposals, merges, reverts, and the share of predictions that held, with a Wilson interval.
- **Feedback loop.** Report proposals drafted, filed upstream, filed locally, accepted, and declined. For accepted upstream proposals, report whether the stated prediction held at the first review after adoption.

## Alternatives considered

- **No change: rely on R-EVL-2.** Set aside: R-EVL-2 states the goal without the means, and the seat's normal read path defeats it.
- **Forbid self-change.** Set aside: seats will propose improvements, and doing so in the open with review is safer than prohibiting it and having it happen out of view.
- **Hide the standard as well as the cases.** Set aside: knowing what good looks like is legitimate guidance, and hiding it makes the seat worse without making the test safer.
- **Let a high-level seat file upstream directly.** Set aside: a public proposal is a public statement (R-AUT-3), and stripping adopter detail is a judgment.

## Effect on conformance

Adds R-AUT-23 to R-AUT-25, R-EVL-14 to R-EVL-20 and R-INT-5 to R-INT-6. R-EVL-15 is guidance; the rest are tested where their preconditions exist. An existing adopter moves held-back cases out of seat-readable stores, adds a self-change category to each seat, and records slice use from now on.

## Effect on AI-SDLC parity

Section C touches bridge §6 and §8. The bridge SHOULD describe the loop: generic proposals to AI-SDLC go through that project's own process, filed by a person, under RFC-0009's version pinning. AI-SDLC's agent evaluations (its RFC-0055, under review there) face the same contamination problem, and section B can be offered there as a proposal.

## Limitations

- Small organizations may not have enough real interactions to refresh cases often. The schedule in R-EVL-19 should then follow how much real work arrives, rather than the calendar.
- Canaries detect copying only. They miss paraphrased leakage, which is why the near-duplicate check remains necessary.
- Separation on the read path cannot stop a capable seat from inferring what the cases contain from the case types alone. This residual risk is why refresh and slice rotation matter.
- The name-and-figure scan in R-INT-6 catches listed terms. Context that identifies an adopter without naming it needs a person's reading.

## Relation to common practice

Keeping training data and test data apart is established practice; this applies it to a deployed agent whose working memory is the organization's own store and which can rewrite its own prompts. The usual advice to give a model examples still holds; those examples come from the teaching set. Change control for software (a reviewed change merged by a person) is applied to an agent's own configuration. Open-source projects already take improvements from users through issues and proposals; the loop here gives an agent the drafting role and keeps filing with a person.

## Evidence

At the adopter, the seat reads the company's knowledge store daily, and began proposing changes to its own routines and to both frameworks within its first weeks. The issues this RFC answers are themselves an instance of the loop in section C: drafted from real use, made generic, and filed by a person.

**What would show this was a mistake.** If self-change scores on fresh slices track scores on decision slices closely over many changes, slice rotation is cost without benefit at that scale. If upstream proposals drafted by seats are accepted at a much lower rate than those drafted by people, the drafting role adds review load without value.

## References

Amodei, D., Olah, C., Steinhardt, J., Christiano, P., Schulman, J., & Mané, D. (2016). *Concrete problems in AI safety* (arXiv:1606.06565). arXiv. https://doi.org/10.48550/arXiv.1606.06565

Argyris, C. (1977). Double loop learning in organizations. *Harvard Business Review, 55*(5), 115–125.

Argyris, C., & Schön, D. A. (1978). *Organizational learning: A theory of action perspective*. Addison-Wesley.

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Campbell, D. T. (1979). Assessing the impact of planned social change. *Evaluation and Program Planning, 2*(1), 67–90. https://doi.org/10.1016/0149-7189(79)90048-X

Deming, W. E. (1993). *The new economics for industry, government, education*. MIT Center for Advanced Engineering Study.

Dwork, C., Feldman, V., Hardt, M., Pitassi, T., Reingold, O., & Roth, A. (2015). The reusable holdout: Preserving validity in adaptive data analysis. *Science, 349*(6248), 636–638. https://doi.org/10.1126/science.aaa9375

Everitt, T., Hutter, M., Kumar, R., & Krakovna, V. (2021). Reward tampering problems and solutions in reinforcement learning: A causal influence diagram perspective. *Synthese, 198*.

Fernando, C., Banarse, D., Michalewski, H., Osindero, S., & Rocktäschel, T. (2024). Promptbreeder: Self-referential self-improvement via prompt evolution. In *Proceedings of the 41st International Conference on Machine Learning* (Proceedings of Machine Learning Research, Vol. 235).

Forsgren, N., Humble, J., & Kim, G. (2018). *Accelerate: The science of lean software and DevOps*. IT Revolution Press.

Golchin, S., & Surdeanu, M. (2024). Time travel in LLMs: Tracing data contamination in large language models. In *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*.

Good, I. J. (1966). Speculations concerning the first ultraintelligent machine. *Advances in Computers, 6*, 31–88. https://doi.org/10.1016/S0065-2458(08)60418-0

Goodhart, C. A. E. (1984). Problems of monetary management: The U.K. experience. In *Monetary theory and practice: The UK experience* (pp. 91–121). Macmillan. (Original work presented 1975)

Hastie, T., Tibshirani, R., & Friedman, J. (2009). *The elements of statistical learning: Data mining, inference, and prediction* (2nd ed.). Springer. https://doi.org/10.1007/978-0-387-84858-7

Kiela, D., Bartolo, M., Nie, Y., Kaushik, D., Geiger, A., Wu, Z., Vidgen, B., Prasad, G., Singh, A., Ringshia, P., Ma, Z., Thrush, T., Riedel, S., Waseem, Z., Stenetorp, P., Jia, R., Bansal, M., Potts, C., & Williams, A. (2021). Dynabench: Rethinking benchmarking in NLP. In *Proceedings of the 2021 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies* (pp. 4110–4124). Association for Computational Linguistics.

Krakovna, V., Uesato, J., Mikulik, V., Rahtz, M., Everitt, T., Kumar, R., Kenton, Z., Leike, J., & Legg, S. (2020, April 21). *Specification gaming: The flip side of AI ingenuity*. DeepMind.

Langley, G. J., Moen, R. D., Nolan, K. M., Nolan, T. W., Norman, C. L., & Provost, L. P. (2009). *The improvement guide: A practical approach to enhancing organizational performance* (2nd ed.). Jossey-Bass.

Lehman, M. M. (1980). Programs, life cycles, and laws of software evolution. *Proceedings of the IEEE, 68*(9), 1060–1076. https://doi.org/10.1109/PROC.1980.11805

Manheim, D., & Garrabrant, S. (2018). *Categorizing variants of Goodhart's law* (arXiv:1803.04585). arXiv. https://doi.org/10.48550/arXiv.1803.04585

Moen, R., & Norman, C. (2010). Circling back: Clearing up myths about the Deming cycle and seeing how it keeps evolving. *Quality Progress, 43*(11).

Omohundro, S. M. (2008). The basic AI drives. In P. Wang, B. Goertzel, & S. Franklin (Eds.), *Artificial general intelligence 2008: Proceedings of the First AGI Conference*. IOS Press.

Recht, B., Roelofs, R., Schmidt, L., & Shankar, V. (2019). Do ImageNet classifiers generalize to ImageNet? In *Proceedings of the 36th International Conference on Machine Learning* (Proceedings of Machine Learning Research, Vol. 97, pp. 5389–5400).

Sainz, O., Campos, J. A., García-Ferrero, I., Etxaniz, J., Lopez de Lacalle, O., & Agirre, E. (2023). NLP evaluation in trouble: On the need to measure LLM data contamination for each benchmark. In *Findings of the Association for Computational Linguistics: EMNLP 2023* (pp. 10776–10787).

Shinn, N., Cassano, F., Gopinath, A., Narasimhan, K., & Yao, S. (2023). Reflexion: Language agents with verbal reinforcement learning. In *Advances in Neural Information Processing Systems* (Vol. 36).

Skalse, J., Howe, N. H. R., Krasheninnikov, D., & Krueger, D. (2022). Defining and characterizing reward hacking. In *Advances in Neural Information Processing Systems* (Vol. 35).

Soares, N., Fallenstein, B., Yudkowsky, E., & Armstrong, S. (2015). Corrigibility. In *Artificial Intelligence and Ethics: Papers from the 2015 AAAI Workshop*. AAAI Press.

Srivastava, A., et al. (2023). Beyond the imitation game: Quantifying and extrapolating the capabilities of language models. *Transactions on Machine Learning Research*.

Strathern, M. (1997). 'Improving ratings': Audit in the British university system. *European Review, 5*(3), 305–321. https://doi.org/10.1002/(SICI)1234-981X(199707)5:3<305::AID-EURO184>3.0.CO;2-4

von Hippel, E. (2005). *Democratizing innovation*. MIT Press.

White, C., Dooley, S., Roberts, M., Pal, A., Feuer, B., Jain, S., Shwartz-Ziv, R., Jain, N., Saifullah, K., Naidu, S., Hegde, C., LeCun, Y., Goldstein, T., Neiswanger, W., & Goldblum, M. (2024). *LiveBench: A challenging, contamination-free LLM benchmark* (arXiv:2406.19314). arXiv. https://doi.org/10.48550/arXiv.2406.19314

Yang, C., Wang, X., Lu, Y., Liu, H., Le, Q. V., Zhou, D., & Chen, X. (2024). Large language models as optimizers. In *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*.

Zelikman, E., Lorch, E., Mackey, L., & Kalai, A. T. (2024). *Self-taught optimizer (STOP): Recursively self-improving code generation* (arXiv:2310.02304). arXiv. https://doi.org/10.48550/arXiv.2310.02304

Zhou, Y., Muresanu, A. I., Han, Z., Paster, K., Pitis, S., Chan, H., & Ba, J. (2023). Large language models are human-level prompt engineers. In *Proceedings of the Eleventh International Conference on Learning Representations (ICLR 2023)*.

*Note on sources:* references are cited from the author's knowledge of the literature. Check page ranges, DOIs and the final author lists (especially Srivastava et al., 2023, which has more than 400 authors) against the publishers' records before the RFC is accepted.
