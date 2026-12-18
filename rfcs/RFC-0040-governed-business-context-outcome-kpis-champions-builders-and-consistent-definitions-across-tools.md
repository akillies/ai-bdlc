# RFC-0040: Governed business context, outcome KPIs, champions, the business's own builders and consistent definitions across tools

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-16
- **Affects:** spec/spec.md §3 (Resource model), §6.5 (Decision rights), §9.3 (Cost and return), §10.1 (Orientation and zones), §11.1 (The week), §13 (Interfaces); spec/glossary.md; docs/guides/pathway.md §2, §5, §7; docs/guides/change.md §3; docs/guides/agents-mcp.md; conformance/requirements.json (only if the normative parts are accepted)
- **Extends:** RFC-0017 (knowledge store and retrieval), RFC-0018 (an ontology that adapts), RFC-0023 (knowledge items, who may write them), RFC-0035 (vocabulary steward). Related: RFC-0011 (apprenticeship), RFC-0030 (departments and review budgets), RFC-0034 (closed week)

## Problem

Public material from December 2026 and the maintainer's own adoption work point to five gaps in what AI-BDLC says today.

1. **Business context is scattered across tools.** Databricks reports that business context accumulates separately in agent instructions, skills, memories, semantic models and point-to-point MCP integrations, so a term such as "active customer" is defined differently depending on which agent is asked (Databricks Blog, 16 December 2026; the vendor's own account). AI-BDLC governs kinds and vocabulary (RFC-0018, RFC-0035) but has no governed home for what the business means by its own terms and measures, and no named steward for each domain.
2. **Several tools in one business.** The same post states, as a vendor claim: "According to the Databricks AI Index, 75% of enterprises already use two or more AI models or agent harnesses, and 50% use three or more." AI-BDLC is neutral about harnesses (docs/guides/agents-mcp.md), but it does not say that every harness a business uses should read the same approved definitions.
3. **Outcomes, not deployment.** A business needs to know what a handed-off process returned, in revenue, gross profit, cost or risk, measured in the terms that process already uses. AI-BDLC records cost and return (§9.3), asks for one money figure and one trust figure at the weekly review (R-PRI-7), and the pathway guide asks for margin, revenue per person and cash figures from the business's own books (pathway §5). It does not require a baseline and an outcome KPI for each handed-off process, stated in the terms of that process.
4. **Where adoption starts.** In the maintainer's experience running a champions program, the early phase, when people bring their half-formed ideas, frustrations and workarounds, is the most effective way found to gather use cases, including ones nobody had considered (Kline, 2026). The pathway guide says "Name a champion on the team" (Month 1) but not how champions are gathered or what they contribute.
5. **Capability that stays in the business.** Kline (2026) argues that every company needs an internal AI lab made of its own people, embedded in the company and fitting the tools to the work every day, with adoption and change management inside that lab. AI-BDLC already moves people toward judgment work (§12) and proposes an apprenticeship (RFC-0011), but it has no stated path by which a business's own people become its builders and stewards.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### A. Business context as a governed resource, with named stewards (must-have)

**A1. New resource (spec/spec.md §3, Table 2).** Add a row:

| Resource | File | Carries a person's approval |
|---|---|---|
| Business context (optional) | `context/definitions.json`, `context/drafts/` | Yes, per definition, by its domain steward |

**A2. Proposed requirements (spec/spec.md, new §10.4 "Business context").**

- **R-BCX-1 (T).** A business context definition MUST state the term or measure, its meaning in the business's own words, its domain, its steward, its sources, its data class and its version. A measure MUST also state how it is calculated and in what unit.
- **R-BCX-2 (T).** A definition MUST take effect only when approved by the listed person named as steward for its domain, or by a deputy recorded for them. A seat MAY draft a definition and MUST NOT approve one. A draft MUST be kept apart from approved definitions and MUST be marked as a draft wherever a seat or a person reads it.
- **R-BCX-3 (T).** A definition MUST be readable by a seat only where the seat may read the sources it names, under the zones and data classes of §10.1. A definition derived from a closed location MUST be refused to every seat.
- **R-BCX-4 (T).** A change to an approved definition MUST keep the version it replaces, MUST be recorded with who proposed it and who approved it, and MUST be reported to every seat and harness that reads definitions (see C).
- **R-BCX-5 (A).** Where the business keeps decision rights (§6.5), a row SHOULD name, for each domain, the one listed person who decides on its definitions.
- **R-BCX-6 (A).** A business SHOULD start with a short list of the terms that decide money, trust or risk (suggested ten or fewer), and add more from recorded conflicts, in the spirit of RFC-0035.

Draft text to sit around them: "Business context is what the business means by its own words: its terms, its measures and the rules behind them. It is governed like any other resource. Seats and people may propose, and the steward of the domain approves. A definition is never more open than the sources it rests on."

Relation to existing drafts: RFC-0018 and RFC-0035 govern the kinds the store files things under. This proposal governs what the business means by its terms and how it calculates its measures. The same steward MAY hold both.

### B. Outcome KPIs with a baseline and a rhythm (must-have)

**B1. spec/spec.md §9.3 (Cost and return).** Add:

- **R-REC-23 (A).** For each process handed to a seat, the business SHOULD name, before the seat starts, one outcome KPI in the terms of that process (for example revenue, gross profit, cost avoided, cash collected, cycle time or risk reduced), its baseline, the source of the figure and the listed person who owns it. A count of seats, models or deployments MUST NOT stand alone as the outcome.
- **R-REC-24 (T).** Where an outcome KPI is named, an implementation MUST report it beside its baseline and beside the seat's cost, review time and upkeep, and MUST flag a KPI whose owner or baseline is missing.

**B2. Rhythm (spec/spec.md §11.1).** Add:

- **R-RHY-7 (A).** The business SHOULD review each named outcome KPI against its baseline at least quarterly, and record the decision to continue, change, stop or pivot. The weekly review keeps its one money figure and one trust figure (R-PRI-7).

**B3. docs/guides/pathway.md §5 (Measures reported at every stage).** Add: "For each handed-off process, report its own outcome KPI against the baseline taken before it started, with its owner. Choose the KPI in the terms the people who run the process already use."

### C. Consistent definitions across tools (must-have, small)

**C1. spec/spec.md §10.1 or §13.** Add:

- **R-BCX-7 (T).** Where a business uses more than one agent harness, every harness that reads business context MUST be given the approved definitions as last approved, and a draft MUST NOT be given to any harness as approved. An implementation SHOULD offer the approved definitions through the same interface it offers seats (§13).

**C2. docs/guides/agents-mcp.md.** Add a short note that the entry file a harness reads may include the approved definitions, or point to them.

### D. The champion entry pattern (optional, guide only, no requirement)

**D1. docs/guides/change.md §3, new item 6:** "Gather the first champions from as many roles as possible, and let them bring their ideas, frustrations and workarounds before the first category is chosen. Record each use case they raise with the name of the person who raised it. A champion is a candidate to own an evaluation set, to steward their domain's definitions, or to teach the work to others."

**D2. docs/guides/pathway.md §7, Month 1:** after "Name a champion on the team", add "drawn from the people who raised the use cases the first money leak work answers".

### E. A path for the business's own builders (optional, guide only)

**E1. docs/guides/change.md, new §7 "Growing the business's own builders":** "The aim is an internal lab made of the business's own people, who learn to build and tend its seats, definitions and evaluation sets, with the work of adoption kept inside it. A person may move from reviewer, to owner of an evaluation set, to steward of a domain, to builder of a seat's routines, with review at each step. People who build are bound by the same gates as any seat, and a person who builds a seat's routines SHOULD NOT be the only person who approves that seat's promotions."

**E2. Link to earned autonomy.** A person's growing role may be recognized in their favour and is never used to rate, rank or pay them (R-PPL-3). A seat still earns autonomy only on counted evidence (§8.4). The path for people does not loosen the ladder for seats.

### Glossary (spec/glossary.md)

- **Business context definition:** "An approved statement of what the business means by one of its terms, or how it calculates one of its measures, with a domain, a steward and its sources."
- **Steward:** reuse the term as RFC-0035 defines it, extended to a domain of business context.
- **Outcome KPI:** "The measure, in the terms of a process, by which the business judges what a handed-off process returned, read against a baseline."

## Summary of must-have and optional

| Change | Weight | Lands in |
|---|---|---|
| A. Business context resource, stewards, drafts approved by people, permissions follow sources | Must-have | spec §3, new §10.4, §6.5, glossary |
| B. Outcome KPI with baseline, owner and quarterly review | Must-have | spec §9.3, §11.1, pathway §5 |
| C. The same approved definitions to every harness | Must-have | spec §10.1 or §13, agents-mcp guide |
| D. Champion entry pattern | Optional | change guide §3, pathway §7 |
| E. A path for the business's own builders | Optional | change guide, new §7 |

## Alternatives considered

- **Make no change.** Set aside for A to C: the definitions a business relies on would stay spread across tools, and outcomes would still be reported without a named baseline.
- **Require a vendor ontology format (OWL, RDF).** Set aside: AI-BDLC keeps plain files as the source of truth (RFC-0017). An export to open formats could be an optional adapter later.
- **Let seats approve definitions above a confidence band.** Set aside: RFC-0035 already set this aside for kinds, and a definition every reader relies on is a change to what the business means.
- **Require an outcome KPI for every seat (MUST).** Set aside for now: some seats do internal support work with no direct outcome. SHOULD with a flag keeps it visible without blocking small adopters.
- **Make the champion pattern and the capability path normative.** Set aside: both are practice with people, better as guidance, and the specification cannot test them.
- **Add deployment or usage counts as measures.** Rejected: it runs against measuring outcomes.
- **Merge this into RFC-0035.** Considered: RFC-0035 covers the kinds things are filed under, not the meaning of business terms and measures. Kept separate, marked as extending it.

## Effect on conformance

A and C add tested requirements (R-BCX-1 to R-BCX-4 and R-BCX-7) and two attestations (R-BCX-5, R-BCX-6), all only for a business that declares the business context resource. B adds one tested requirement (R-REC-24) that applies only where an outcome KPI is named, and two attestations (R-REC-23, R-RHY-7). An existing adopter that does not declare business context changes nothing. One that does states its first definitions and names a steward for each domain. Level 1 gains R-BCX-1, R-BCX-2, R-BCX-3, R-BCX-4, R-BCX-7 and R-REC-24. Level 2 gains the attestations R-BCX-5, R-BCX-6, R-REC-23 and R-RHY-7, in line with the attestations Level 2 already requires. D and E are guidance and change no conformance level.

## Effect on AI-SDLC parity

R-INT-3 already requires a priority item sent to engineering to carry its business context, and, for an item that asks for something to be built, the Compass and, where they exist, the rules on data. Approved definitions that describe what is to be built could travel inside that business context. If they do, check the bridge (spec/ai-sdlc-bridge.md) before adding them, and make sure the glossary entry above does not narrow how R-INT-3 already uses the words "business context".

## Evidence

- Databricks Blog, "Introducing Unity Ontology: the open, governed context layer for enterprise AI", 16 December 2026, https://www.databricks.com/blog/introducing-unity-ontology-open-governed-context-layer-enterprise-ai. Public. Every figure from it in this RFC, including the Databricks AI Index figures, is the vendor's own claim and has not been checked independently.
- Kline, A., "Bring the Briefcase Back", The Boundary Layer, 4 December 2026, https://alexanderkline.substack.com/p/bring-the-briefcase-back. Public. The basis for Problem items 4 and 5 and for D and E.

**What would show this was a mistake.** If adopters record few definition conflicts and no harness disagreement after a quarter, A and C add upkeep without value. If outcome KPIs are named but never reviewed, B is paperwork and should become guidance only.

## Open questions for the maintainer

1. Should business context be one file or one file per domain?
2. Should a domain steward be allowed to approve a definition that changes a money measure named in the Compass, or should that also need the Compass approver?
3. Is a quarterly review the right rhythm for outcome KPIs, or should it follow the business's own reporting cycle?

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174

Kline, A. (2026, December 4). *Bring the Briefcase Back*. The Boundary Layer. https://alexanderkline.substack.com/p/bring-the-briefcase-back

Databricks. (2026, December 16). *Introducing Unity Ontology: the open, governed context layer for enterprise AI*. Databricks Blog. https://www.databricks.com/blog/introducing-unity-ontology-open-governed-context-layer-enterprise-ai