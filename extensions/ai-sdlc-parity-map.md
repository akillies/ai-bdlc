# AI-SDLC parity map

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

The full concept-by-concept map between AI-SDLC and AI-BDLC, with the status of each AI-SDLC document as read from its main branch at commit 1b3bb0d on 2026-11-30. The working summary is in [spec/ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md).

## Parity map

Status is AI-SDLC's own, read from its main branch at commit 1b3bb0d on 2026-11-30. Its specification documents are marked Draft (v1alpha1). RFC statuses move, and that project's RFC registry is the authority.

| Concept | AI-SDLC | Status | AI-BDLC | Relationship |
|---|---|---|---|---|
| Executive layer | Deferred in RFC-0029 Principle 6; `escalate-to-executive` | Draft | The priority list, runway bands, the weekly meeting, [operating-rhythm.md](operating-rhythm.md) | AI-BDLC is a candidate specification of the layer AI-SDLC leaves open |
| Statement of intent | Design Intent Document (DID): the product's soul purpose | Implemented | The Compass | Product identity belongs to Product (RFC-0029 Principles 1 and 3). The Compass constrains it from outside, as executive context under Principle 6. An adopter SHOULD keep the two consistent |
| Core and evolving identity | `identityClass: core \| evolving`; healthy and unhealthy drift (RFC-0029 Principle 4); DID revision proposals (RFC-0031) | Implemented (0031) | Core and evolving Compass fields; the revealed Compass; Compass change review | The Compass borrows this model directly |
| Multiple lines | Tessellated DIDs (RFC-0009): a platform substrate with soul DIDs that inherit its invariants; variants with `complianceFloor: inherit` (RFC-0017) | Implemented | Company Compass with line Compasses | Same direction of inheritance. AI-BDLC states it as: a child may tighten and never loosen |
| Priority | Product Priority Algorithm (RFC-0005; spec §9b) | Approved | The priority list | Two levels of one ranking: see §4 |
| Deterministic first | RFC-0029 Principle 2 | Draft | Charter P2 | Same principle |
| Decisions | Decision Engine (VISION.md); Decision Catalog (RFC-0035) | Implemented (0035) | Asks, approval caps, the brief, the decision record | Same stance: people decide, the system prepares, and overrides are learned from |
| Readiness | Definition-of-Ready gate (RFC-0011) | Implemented | Checkpoints; data-poor tiers | A business item entering engineering passes the readiness gate like any other |
| Quality gates | QualityGate; advisory, soft-mandatory, hard-mandatory (policy.md) | Draft specification | Checkpoints; advisory, overridable, absolute | Same three levels. Overrides differ: AI-SDLC's covers a single evaluation and does not persist; AI-BDLC's is time-boxed. Where both apply, the stricter rule holds |
| Autonomy | Levels 0 to 3: Observer, Junior, Senior, Principal (autonomy.md) | Draft specification | The same four level names, per seat and per task category | See [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md) §11 |
| Routing | By complexity, 1 to 10 (autonomy.md §4); risk-tiered approvals, Tier 1 to 4 (agents.md §7.3) | Draft specification | By stakes, 1 to 10 | Same four strategies. Stakes scoring is the business analogue of the risk tiers |
| Agent definition | AgentRole | Draft specification | Agent seat | A seat adds a named accountable person and a trust record per category |
| Handoffs | Handoff contracts (agents.md §4) | Draft specification | Handoff contracts between roles ([roles-and-seats.md](roles-and-seats.md) §5) | Same construct, applied between business functions |
| Evaluations | Agent evals and plan gate (RFC-0055) | Under review | Evaluation sets per function | Same instrument, different cases and owners |
| Bounded model judgment | Judgment layer for closed-set questions (RFC-0049) | Ready for review | Bucketed, evidenced model inputs ([priority.md](priority.md) §2) | Same constraint on how a model's judgment enters a decision |
| Reviewer independence | A re-derivable tier: none, attested, isolated (RFC-0046) | Approved | The proposer does not score itself; disclosed test items for reviewers | Same principle |
| Record | Hash-chained audit entries (spec §12); provenance (metrics.md §4); head-bound review verdict (RFC-0061, successor to RFC-0042) | Implemented (0061) | The decision record | See §6 |
| Memory | Agent memory tiers (agents.md §5); just-in-time context engine (RFC-0053) | Signed off (0053) | Company memory | See §6 |
| Cost | Cost governance (RFC-0004, RFC-0032); usage ledger and routing (RFC-0050) | Signed off (0050) | Scoreboard; cost on every run; spend ceiling | The usage ledger can feed the scoreboard |
| Exploration | Exploration workstream (RFC-0026); burst spend (RFC-0032) | Draft | Grow-the-business lane; bets in the Compass | Same protected space for uncertain work |
| Signals | Signal ingestion (RFC-0030) | Draft | The environment input; the sense step | One intake, tagged by source |
| Findings mid-work | Emergent issue capture and triage (RFC-0024) | Implemented | Asks; the parked list | Same aim: capture without losing the thread |
| Calibration | Calibration coefficient; estimate calibration in t-shirt sizes (RFC-0016) | Implemented (0016) | Forecast accountability; weight review | Each calibrates its own level against outcomes |
| Metrics | Five categories (metrics.md §2) | Draft specification | Scoreboard measures and paired counter-measures | Engineering metrics are one function's measures on the scoreboard |
| Reporting | Governance report (RFC-0033) | Draft | The weekly meeting and the brief | The governance report is an input to the meeting |
| Monitoring of failures | Non-decision failure monitoring (RFC-0025) | Implemented | Demotion triggers; rule review | Candidate for closer alignment |
| Conformance | Core, Adapter, Full, with a test suite | Draft specification | Levels 1 to 4, in prose | Not equivalent: see §8 |

