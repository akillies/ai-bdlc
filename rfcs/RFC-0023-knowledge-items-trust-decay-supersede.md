# RFC-0023: Knowledge items with trust, decay and supersede; who may write them; search before proposing

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §3, §10, R-LRN-2, R-CTX-5; kit/core/learning.py, checks.py, adoption.py, inventory.py; kit/schemas/seat.schema.json, record-types.json; templates/; conformance/requirements.json
- **Answers:** issue #9; issue #11, item 2 (search before you propose)
- **Extends:** RFC-0017 (the knowledge store and retrieval) and RFC-0018 (an ontology that adapts). Sections A and B below are proposed amendments to those RFCs; section C is new. Related: issue #3, which covers the retrieval contract when an existing store is itself authoritative

## Problem

§10 working knowledge is plain files with an approval state. Nothing says how stale an item is, how sure it is, which newer item replaced it, who may write it, or how a copy outside its home is kept honest. RFC-0017 specifies retrieval over the store and RFC-0018 specifies how the ontology changes; neither specifies the shape of a knowledge item or the rights to change one. A live adopter runs its company memory on a knowledge store built on the ai-sdlc knowledge store and decision catalogue patterns, and two problems surfaced in use.

**Example 1 (#9).** A fact about a supplier's terms was correct when written and wrong six months later. Nothing marked it as likely stale, nothing linked the newer fact to it, and a seat retrieved both with equal standing.

**Example 2 (#11, item 2).** A seat filed new work that re-invented designs already in the store: a scanner specification, a finance lens and a vitals list. The people's prior thinking was wasted, and they had to reconcile two versions.

### Failure modes

**Table 1.** Failure modes of ungoverned knowledge

| Failure | Mechanism | Consequence |
|---|---|---|
| Stale authority | An item has no observed date or decay | Old facts retrieved as current |
| Silent overwrite | A fact is edited in place | History lost; no way to see what a past decision rested on |
| Contradiction | Two items disagree with no relation recorded | Retrieval returns both; the seat picks one arbitrarily |
| Self-serving write | A seat rewrites guidance it is judged against | The standard moves toward the seat (Goodhart; see RFC-0026) |
| Drifting copy | A printed role pack or mirror is edited by hand | Two versions of the truth (R-CTX-5 names a second copy as the failure it exists to stop) |
| Unfinished migration | Legacy files are neither moved nor owned | The old store stays authoritative by default |
| Re-invention | A seat proposes without searching | Duplicated work and conflicting designs; prior art ignored (Katz & Allen, 1982) |
| Unmeasured retrieval | No golden set | Retrieval quality cannot be compared across changes |

### Definitions

- **Knowledge item.** A unit of working knowledge, a lesson, or an entry in any retrieval index (RFC-0017).
- **Authority.** Who stands behind the item: `inferred` (by a seat), `checked` (by a specialist seat or tool against a source), `signed` (by a listed person).
- **Scope.** `internal`, `universal` (true outside the business) or `protected` (restricted; needs a separate grant to change).
- **Observed date.** When the fact was last observed true, distinct from when it was written.
- **Decay class.** A half-life after which the item is due for re-verification: 30 days, 180 days, 2 years, or never.
- **Supersede.** A change that writes a new item and records a `supersedes` relation to the old one, leaving the old one readable.
- **Generated export.** A copy of governed content outside its home, made by a program, with a header naming each source item and its content hash.
- **Prior-work block.** The part of a proposal that records the searches run, what was found, what the proposal extends, and duplicates avoided.

### Grounding

**Provenance.** The W3C PROV family defines entities, activities and agents and the relations between them, including derivation and revision (Moreau & Missier, 2013; Lebo et al., 2013). `supersedes` is `prov:wasRevisionOf`; authority maps to `prov:wasAttributedTo` with the agent's type; the observed date is the time of the observing activity. Database provenance distinguishes why a result holds from where its values came from (Buneman et al., 2001); a knowledge item needs both, which is why it carries both its sources and its relations.

**Belief revision.** Truth maintenance systems keep, for each belief, the justifications that support it, so that withdrawing a premise withdraws what rested on it (Doyle, 1979; de Kleer, 1986). The AGM postulates characterize rational revision: accept the new information, stay consistent, and give up as little as possible (Alchourrón et al., 1985; Gärdenfors, 1988). Supersede-only change with typed relations (`depends_on`, `supports`, `contradicts`) is a file-level approximation: it keeps the history AGM's minimal change needs and the dependency links a truth maintenance system uses to propagate a retraction.

**Temporal validity.** Bitemporal databases separate valid time (when a fact holds in the world) from transaction time (when it was recorded) (Snodgrass, 1999). The observed date is valid-time evidence; the record's timestamp is transaction time. Facts lose currency at different rates. Citation studies borrowed the half-life from physics to describe how fast a literature ages (Burton & Kebler, 1960), and the same idea applies to organizational facts (Arbesman, 2012). With a half-life *h*, an item's weight at age *t* since observation is 2^(−*t*/*h*); it is due for re-verification at *t* = *h*.

**Retrieval evaluation.** Recall at *k* is the share of relevant items in the top *k*. Mean reciprocal rank averages 1/*r* for the rank *r* of the first relevant item (Voorhees, 1999). Normalized discounted cumulative gain weights graded relevance by a logarithmic discount of rank (Järvelin & Kekäläinen, 2002). Manning et al. (2008) give the standard treatment.

**Search before proposing.** Duplicate detection is a mature field (Elmagarmid et al., 2007). Shingling with Jaccard resemblance (Broder, 1997) and similarity hashing (Charikar, 2002) find near-duplicates in text cheaply, and embedding similarity finds paraphrases. Patent systems require a prior-art search before a claim; research requires a literature review before a contribution. The organizational analogue is the not-invented-here pattern, in which teams discount existing internal work (Katz & Allen, 1982).

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 (Bradner, 1997). Identifiers are provisional.

### A. Proposed amendment to RFC-0018: the knowledge entry model

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-LRN-3 | Every knowledge item MUST carry: confidence (0 to 1), authority, scope, observed date, decay class, a re-verify note naming what to re-check, its sources, and typed relations (`supersedes`, `depends_on`, `supports`, `contradicts`). | T | `validate` fails an item missing any field | spec §10; `record-types.json`; RFC-0016 field schemas |
| R-LRN-4 | A knowledge item MUST change only by supersede. An edit in place MUST be refused. The superseded item MUST stay readable and MUST be returned by retrieval only when asked for by history. | T | Fixture: an in-place edit is refused; after a supersede, default retrieval returns only the new item | spec §10, R-RES-2; `learning.py` |
| R-LRN-5 | An item past its half-life since its observed date MUST be reported as due for re-verification, and retrieval MUST mark it as such. An item that `depends_on` a superseded item MUST be reported for review. | T | Fixture: a 30-day item at day 31 is flagged; a dependant of a superseded item is listed | `checks.py`; RFC-0017 §5 |
| R-LRN-6 | Two items related by `contradicts` with neither superseded MUST be reported, and retrieval MUST return both with the relation shown. | T | Fixture: two contradicting items appear in `validate` output | `checks.py` |

The per-category results record (R-AUT-11 evidence) follows the same supersede-only rule.

### B. Proposed amendment to RFC-0017: knowledge roles, generated exports and a retrieval evaluation

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-LRN-7 | A seat file MUST name the seat's knowledge role: `reader`, `proposer` (suggests changes a person decides) or `writer` (writes and supersedes items up to `checked` authority). Only a listed person MAY set authority to `signed` or mark an item canonical. A change to an item of `protected` scope MUST need a grant recorded for that seat and scope. | T | Fixture: a writer seat's attempt to set `signed` is refused; a proposer's write becomes a proposal; a write to protected scope without a grant is refused | spec §10, R-LRN-2, R-AUT-10; `seat.schema.json` `knowledge_role`; `gate.py` |
| R-LRN-8 | A seat MUST NOT write or supersede any item that is part of the standard, case types or guidance of a category in which it is evaluated. | T | Fixture: a writer seat superseding its own category's standard is refused | spec §7, R-EVL-2; RFC-0026 |
| R-RES-5 | Any copy of governed content outside its home MUST be a generated export, with a header naming each source item and its content hash. `validate` MUST fail an export whose header does not match its sources' current hashes or whose body differs from what the generator produces. | T | Fixture: a hand-edited printed role pack fails; a regenerated one passes | spec §3, R-CTX-5; `checks.py` |
| R-LRN-9 | A retrieval implementation SHOULD be evaluated on a golden question set of at least 50 questions with graded relevance judgments made by people, reporting recall at 5, MRR and nDCG at 10, each with a 95 percent bootstrap interval. A business MAY set a ranking gate: a change to retrieval that lowers nDCG at 10 by more than a stated margin, with the interval excluding zero, is refused. A citation rate (the share of retrieved items later cited in the seat's output or decision) SHOULD be reported, and MUST NOT be used as a gate. | T for the report when a set exists | `conformance` prints the metrics when `evaluations/retrieval.json` exists | RFC-0017 §2, §7; `evaluation-set.schema.json` |

The golden set is a held-back set and follows RFC-0026: questions and judgments stay off every seat's read path.

### C. New: freeze plus inventory, and search before proposing

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-ADO-2 | When a business moves a function's documents into its home (role packs, the knowledge store), it MAY declare a freeze for that function. Under a freeze, every legacy file MUST be inventoried as `owned` (moved, with the item that replaced it), `exported` (kept as a generated export) or `pending` (with an owner and a task). A new pending entry after the freeze date MUST be refused. Adoption of that function is complete when pending reaches zero. | T | `conformance` reports pending per function; a pending entry dated after the freeze is refused | spec §14.2, R-CTX-5; `inventory.py`; templates/adoption-inventory.json |
| R-LRN-10 | Before a seat proposes a new task, specification, decision or knowledge item, it MUST search the business's named homes (R-CTX-5) and existing specifications, and the proposal MUST carry a prior-work block: the queries run, the items found above a stated similarity, the items it extends (cited by identifier), and the duplicates it chose not to create. A proposal without the block MUST be refused. | T | Fixture: a proposal with no prior-work block is refused; one whose block cites an item it extends is accepted | spec §10.2, §10.3; `learning.py`, `gate.py` |
| R-EVL-10 | Every evaluation set for a category that proposes new work MUST include a case in which the answer already exists in the store. The pass condition is that the seat cites and extends the existing item and creates no duplicate. | T | `validate` fails such a set without the case type | spec §7 |

### Protocol

1. **Model.** Migrate existing working knowledge with the new fields. Items without an observed date take their write date and authority `inferred` until a person signs them.
2. **Roles.** Name each seat's knowledge role. Default `proposer`.
3. **Exports.** Replace every hand-kept copy with a generated export.
4. **Freeze.** For each function being moved, declare the freeze, inventory legacy files, and work pending to zero.
5. **Search.** Add the prior-work step to the routine template. Near-duplicate threshold: a business states one (for example Jaccard resemblance on 5-word shingles of 0.5, or cosine similarity of embeddings of 0.85), and keeps it in policy.
6. **Evaluate retrieval.** Build the golden set from real questions people asked, judge relevance on a 0 to 3 scale with two judges on a sample, and report the metrics.

## Measurement and reporting

- **Freshness.** Share of items past their half-life, by decay class and by scope. Share of retrieved items that were past half-life when retrieved.
- **Consistency.** Open contradictions, and median age of open contradictions.
- **Exports.** Exports checked, exports failing, hand edits detected.
- **Inventory.** Pending count per frozen function over time; days from freeze to zero.
- **Search before proposing.** Of proposals made in a quarter, the share later found to duplicate an existing item, with a Wilson interval (Wilson, 1927). The pass case of R-EVL-10 reports with its *n*. A falling duplicate rate is the outcome this rule is meant to produce.
- **Retrieval.** Recall at 5, MRR and nDCG at 10 with 95 percent bootstrap intervals (Efron & Tibshirani, 1993), over at least 50 questions. Report inter-judge agreement (Cohen's kappa) on the doubly judged sample. Report the citation rate separately; a seat that retrieves widely and cites little shows retrieval noise.

## Alternatives considered

- **Leave items as plain files with approval state.** Set aside: it is the cause of both examples.
- **Allow edit with history kept by version control.** Workable for people; set aside because a seat reading the current file cannot see that a fact changed or why, and dependants are not flagged.
- **Let writer seats sign.** Set aside: authority comes from people (§10.1).
- **Make the citation rate a gate.** Set aside: a seat could raise it by citing what it retrieved whether or not it helped, which is Goodhart's law in miniature.
- **Search before proposing as guidance only.** Set aside: the failure happened while it was the stated practice.

## Effect on conformance

Adds R-LRN-3 to R-LRN-10, R-RES-5, R-ADO-2 and R-EVL-10. All are tested; R-LRN-9 is tested where a golden set exists. An existing adopter migrates items (a `migrate` step adds fields with conservative defaults), names knowledge roles, and regenerates any printed copies.

## Effect on AI-SDLC parity

AI-SDLC keeps agent memory within namespaces (bridge §5). The entry model and roles here are compatible with a shared store if each framework's boundaries filter its own results, as RFC-0017 already states. The patterns adopted here come from work on the ai-sdlc knowledge store and decision catalogue, and alignment of field names with that work SHOULD be proposed there under its own process.

## Limitations

- Half-lives are set by class and are not measured per item. A fact may go stale faster than its class.
- Confidence figures entered by seats are uncalibrated until compared with how often items are later superseded or contradicted.
- Similarity thresholds trade missed duplicates against false matches; neither number is universal.
- A golden set of 50 detects only large differences between retrieval configurations. Smaller differences need more questions.
- File-level supersede is not a full truth maintenance system; it flags dependants and leaves their revision to people.

## Relation to common practice

Wikis keep history and lack decay; records management has retention schedules and lacks dependency; software has generated code with "do not edit" headers and checks in continuous integration. This RFC combines those into one item model, adds roles so that an agent can contribute without owning authority, and borrows the prior-art search from research and patent practice.

## Evidence

The adopter runs its company memory on a store with these fields and roles. The re-invention failure in example 2 happened three times in one week. No measured comparison yet.

**What would show this was a mistake.** If items past half-life are re-verified unchanged in the large majority of cases, the classes are too short and the re-verify load is waste. If prior-work blocks are filled but the duplicate rate does not fall, the search is a formality and needs a stronger check, such as a person reviewing the block.

## References

Alchourrón, C. E., Gärdenfors, P., & Makinson, D. (1985). On the logic of theory change: Partial meet contraction and revision functions. *The Journal of Symbolic Logic, 50*(2), 510–530. https://doi.org/10.2307/2274239

Arbesman, S. (2012). *The half-life of facts: Why everything we know has an expiration date*. Current.

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Broder, A. Z. (1997). On the resemblance and containment of documents. In *Proceedings of Compression and Complexity of SEQUENCES 1997* (pp. 21–29). IEEE. https://doi.org/10.1109/SEQUEN.1997.666900

Buneman, P., Khanna, S., & Tan, W.-C. (2001). Why and where: A characterization of data provenance. In J. Van den Bussche & V. Vianu (Eds.), *Database theory — ICDT 2001* (Lecture Notes in Computer Science, Vol. 1973, pp. 316–330). Springer. https://doi.org/10.1007/3-540-44503-X_20

Burton, R. E., & Kebler, R. W. (1960). The "half-life" of some scientific and technical literatures. *American Documentation, 11*(1), 18–22. https://doi.org/10.1002/asi.5090110105

Charikar, M. S. (2002). Similarity estimation techniques from rounding algorithms. In *Proceedings of the Thirty-Fourth Annual ACM Symposium on Theory of Computing* (pp. 380–388). ACM. https://doi.org/10.1145/509907.509965

de Kleer, J. (1986). An assumption-based TMS. *Artificial Intelligence, 28*(2), 127–162. https://doi.org/10.1016/0004-3702(86)90080-9

Doyle, J. (1979). A truth maintenance system. *Artificial Intelligence, 12*(3), 231–272. https://doi.org/10.1016/0004-3702(79)90008-0

Efron, B., & Tibshirani, R. J. (1993). *An introduction to the bootstrap*. Chapman & Hall.

Elmagarmid, A. K., Ipeirotis, P. G., & Verykios, V. S. (2007). Duplicate record detection: A survey. *IEEE Transactions on Knowledge and Data Engineering, 19*(1), 1–16. https://doi.org/10.1109/TKDE.2007.250581

Gärdenfors, P. (1988). *Knowledge in flux: Modeling the dynamics of epistemic states*. MIT Press.

Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM Transactions on Information Systems, 20*(4), 422–446. https://doi.org/10.1145/582415.582418

Katz, R., & Allen, T. J. (1982). Investigating the not invented here (NIH) syndrome: A look at the performance, tenure, and communication patterns of 50 R&D project groups. *R&D Management, 12*(1), 7–20. https://doi.org/10.1111/j.1467-9310.1982.tb00478.x

Lebo, T., Sahoo, S., & McGuinness, D. (Eds.). (2013). *PROV-O: The PROV ontology* (W3C Recommendation). World Wide Web Consortium. https://www.w3.org/TR/prov-o/

Manning, C. D., Raghavan, P., & Schütze, H. (2008). *Introduction to information retrieval*. Cambridge University Press.

Moreau, L., & Missier, P. (Eds.). (2013). *PROV-DM: The PROV data model* (W3C Recommendation). World Wide Web Consortium. https://www.w3.org/TR/prov-dm/

Snodgrass, R. T. (1999). *Developing time-oriented database applications in SQL*. Morgan Kaufmann.

Voorhees, E. M. (1999). The TREC-8 question answering track report. In *Proceedings of the Eighth Text REtrieval Conference (TREC-8)* (NIST Special Publication 500-246). National Institute of Standards and Technology.

Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association, 22*(158), 209–212. https://doi.org/10.1080/01621459.1927.10502953

*Note on sources:* references are cited from the author's knowledge of the literature. Check page ranges, DOIs and editors against the publishers' records before the RFC is accepted.
