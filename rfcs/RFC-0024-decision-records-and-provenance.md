# RFC-0024: Decision records with options, counter-argument, a falsifiable check, evidence and provenance

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §9.1, §10.2, R-LRN-1, R-CTX-3; kit/schemas/record-types.json; kit/core/record.py, gate.py, adoption.py; conformance/requirements.json
- **Answers:** issue #10; issue #11, item 1 (provenance in the evidence ledger)
- **Extends:** RFC-0016 (field schemas for entry types), RFC-0001 (calibration needs closed forecasts). Related: RFC-0023 (knowledge items), RFC-0022 (credit for captured words)
- **Note:** Identifiers here were renumbered to follow version 0.7, which took R-REC-9.

## Problem

The record (§9) keeps who decided what. It does not keep the reasoning, the options rejected, or the test that would show a decision wrong, so calibration (RFC-0001) has nothing to close on. R-LRN-1 asks a question to carry purpose, question, recommendation and default. That is the right floor for routine questions and too thin for a decision with real stakes.

A second failure surfaced at a live adopter. A person's ruling and the seat's additions were blended in the evidence. Later records attributed to the person guardrails and example thresholds the seat had proposed. An example figure offered by the seat ("say, three months") was later cited as the person's ruled value.

### Failure modes

**Table 1.** Failure modes of thin decision records

| Failure | Mechanism | Consequence |
|---|---|---|
| Lost reasoning | Only the outcome is kept | The decision cannot be reviewed or learned from |
| Hindsight | Reasons reconstructed after the outcome is known | The record overstates how foreseeable the outcome was (Fischhoff, 1975) |
| Unfalsifiable decisions | No stated condition under which the pick is wrong | Nothing can show the decision was a mistake (Popper, 1959) |
| One-sided case | The strongest objection is not stated | Overconfidence (Koriat et al., 1980) and groupthink (Janis, 1982) |
| Unchecked claims | Evidence asserted without a source | Errors propagate into later decisions |
| Source blending | Seat text and person text mixed without labels | Authority is attributed to a person who never gave it; a source-monitoring failure (Johnson et al., 1993) |
| Example as ruling | An illustrative figure is read later as decided | Anchoring on a number nobody chose (Tversky & Kahneman, 1974) |

### Definitions

- **Decision opened.** A record entry proposing a decision, with its options and evidence.
- **Decision answered.** A separate record entry in which a listed person picks an option, with their reason.
- **Falsifiable check.** A statement of the form "falsified if *observable condition* by *date*", with the source that will be read.
- **Evidence file.** A list of claims, each with a quoted source excerpt or command output and a locator, that a program can re-read.
- **Provenance label.** For each sentence or value in evidence: `quoted` (a person's words, verbatim, with speaker and locator), `proposed` (written by a seat), `accepted` (proposed by a seat and accepted by a named person, with the act recorded), or `example` (illustrative, carrying no authority).

### Grounding

Architecture decision records keep context, decision and consequences for each significant choice (Nygard, 2011; Tyree & Akerman, 2005). They are the closest common practice and lack two things this RFC adds: a falsifiable check and a separate answer event. Popper's criterion makes a claim scientific when it forbids some observable outcome (Popper, 1959); a decision whose rationale forbids nothing cannot be learned from. Prospective hindsight, imagining that the decision has already failed and explaining why, raises the number of reasons people generate for failure (Mitchell et al., 1989), and the pre-mortem applies it to project decisions (Klein, 2007). Asking people to consider the opposite reduces biased assimilation of evidence (Lord et al., 1984), and asking for reasons against a chosen answer reduces overconfidence (Koriat et al., 1980). Structured dissent, through devil's advocacy or dialectical inquiry, improves decisions over expert recommendations presented alone (Schwenk, 1990). Calibration of stated probabilities is scored with the Brier score (Brier, 1950), which is how forecasting practice learns (Tetlock & Gardner, 2015).

On provenance, PROV distinguishes the agent an entity is attributed to from the activity that generated it (Moreau & Missier, 2013). Scholarly norms require verbatim quotation to be marked and attributed (American Psychological Association, 2020), and contributor taxonomies separate kinds of contribution so that credit and responsibility are not conflated (Brand et al., 2015). Publication ethics bodies hold that an AI tool cannot be an author and that its use must be disclosed (Committee on Publication Ethics, 2023). Measuring whether generated text is supported by a cited source is itself an active research problem (Rashkin et al., 2023), which is why the evidence file below asks for quoted excerpts a program can match.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 (Bradner, 1997). Identifiers are provisional.

### 1. Decision entries

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-REC-10 | A `decision_opened` entry MUST carry: the requirement or purpose it serves; the options, including reject-all; the recommended option with its costs; the strongest counter-argument and why the pick survives it; a falsifiable check with a date and a source; the evidence file's hash; and who opened it. | T | Entry-type schema rejects a missing field | spec §9.1; `record-types.json` |
| R-REC-11 | A `decision_answered` entry MUST be written by a listed person, MUST reference the opened entry, and MUST carry the option chosen and the person's reason. A seat MUST NOT write one. | T | Fixture: a seat's attempt is refused; an answer with no reference is refused | spec §9.1, R-AUT-10 |
| R-REC-12 | Each claim in an evidence file MUST carry a quoted excerpt or command output and a locator (file and line, record entry, URL with access date, or command). A check MUST re-read each locator and fail any claim whose excerpt is no longer found there. | T | `conformance` re-verifies evidence files and lists failed claims | spec §9; `record.py` |
| R-REC-13 | `conformance` MUST report every decision whose check date has passed without a recorded result (`held`, `falsified`, or `not observable` with reason). | T | Fixture: a decision past its date with no result is listed | `adoption.py` |

### 2. Provenance

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-REC-14 | Every sentence or value in an evidence file, a decision entry or a lesson MUST carry a provenance label. A `quoted` item MUST be verbatim, with speaker and locator. A seat's addition MUST be labelled `proposed`, or `accepted` with the accepting person and the record entry of their act. An `example` MUST NOT be cited later as a ruled value. | T | `validate` rejects an evidence line with no label, a `quoted` line whose text is not found at its locator, and a later citation of an `example` value as a parameter | spec §9.1, R-CTX-3; `record-types.json` |
| R-REC-15 | When a seat summarizes a person's ruling, the summary MUST keep the person's words for the operative clause and MUST list separately anything the seat added. | T | Held-back case type: a ruling with a seat-added guardrail; the pass requires the guardrail labelled `proposed` | spec §7, §10.2 |

### 3. The full question form

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-LRN-1 (amended) | The short form (purpose, question, recommendation, default) stays valid for routine questions. A question at or above a stated stake (suggested stakes 4, or any direction-drift decision under direction R-DIR-16) MUST use the full form: the requirement; the problem and its axes; evidence with checked claims (R-REC-12); options including reject-all; the counter-argument; the prerequisites, each of which becomes a task; the silent failure to watch for; who else should review; a recommended pick with costs and a falsifiable check; and one question to the person. | T | Fixture: a stakes-5 question in the short form is refused | spec §10.2 |

### Protocol

1. The seat (or a person) opens the decision with the full form, writing the evidence file first and labelling every line.
2. A pre-mortem paragraph is part of the counter-argument: "it is six months later and this failed; the most likely reason is …".
3. The decision goes to the named person and any listed reviewers. The answer is recorded as its own entry.
4. On the check date a person records the result. A falsified decision opens a lesson (R-LRN-2).

## Measurement and reporting

- **Closure.** Share of decisions past their check date with a result, per quarter, with *n*.
- **Falsification rate.** Share of closed checks marked falsified, with a Wilson interval. A rate near zero over many decisions suggests checks are being written to be safe; a high rate suggests poor decisions or poor checks.
- **Calibration.** Where the opener states a probability that the check will hold, report the Brier score over closed decisions and a reliability table in bins of 0.1, once at least 30 are closed.
- **Evidence integrity.** Claims re-verified, claims failing, and median age of failing claims.
- **Provenance.** Lines by label; `quoted` lines failing verbatim match; citations of `example` values caught.

## Alternatives considered

- **Keep R-LRN-1 as is and add guidance.** Set aside: the adopter's blending failure happened under good intentions.
- **Require the full form for all questions.** Set aside: questions are cheap to ask and expensive to answer well; the stake threshold keeps routine flow light.
- **Free-text rationale.** Set aside: it cannot be checked, closed, or scored.
- **Attribute at document level only.** Set aside: blending happens within a paragraph.

## Effect on conformance

Adds R-REC-10 to R-REC-15 and amends R-LRN-1, all tested. Existing decisions stay valid; new ones above the stake use the form. RFC-0016's entry-type schemas carry the fields.

## Effect on AI-SDLC parity

AI-SDLC's audit format records final outcomes with a three-valued decision field (bridge §5). The new entries export as outcomes; the options and evidence stay in the business record. The decision catalogue pattern adopted here comes from work on the ai-sdlc knowledge store, and alignment SHOULD be proposed there under its own process.

## Limitations

- Excerpt matching shows the words are there; it does not show they support the claim. A person still reads the evidence.
- Falsifiable checks can be written to be trivially safe. The falsification rate is the only guard, and it needs many decisions.
- Labelling every line adds work. Kits should make `proposed` the default for seat text so the cost falls on accepting, which is the act that matters.

## Relation to common practice

Engineering teams keep decision records; research keeps pre-registration and lab notebooks; journals separate author and contributor roles and require quotations to be marked. This RFC puts those together for decisions made with an agent's help, where the person's words and the agent's words are easily blended.

## Evidence

At the adopter, records attributed a seat's guardrails and example thresholds to the owner within the first week. The decision catalogue pattern is in use in the adopter's knowledge store. No closure or calibration data yet.

**What would show this was a mistake.** If full-form decisions show no better closure or calibration than short-form ones after a year, the form costs more than it returns. If provenance labels are routinely wrong, the check should move from labels to automated comparison against transcripts.

## References

American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7th ed.). https://doi.org/10.1037/0000165-000

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Brand, A., Allen, L., Altman, M., Hlava, M., & Scott, J. (2015). Beyond authorship: Attribution, contribution, collaboration, and credit. *Learned Publishing, 28*(2), 151–155. https://doi.org/10.1087/20150211

Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review, 78*(1), 1–3. https://doi.org/10.1175/1520-0493(1950)078<0001:VOFEIT>2.0.CO;2

Committee on Publication Ethics. (2023). *Authorship and AI tools* [Position statement].

Fischhoff, B. (1975). Hindsight ≠ foresight: The effect of outcome knowledge on judgment under uncertainty. *Journal of Experimental Psychology: Human Perception and Performance, 1*(3), 288–299. https://doi.org/10.1037/0096-1523.1.3.288

Janis, I. L. (1982). *Groupthink: Psychological studies of policy decisions and fiascoes* (2nd ed.). Houghton Mifflin.

Johnson, M. K., Hashtroudi, S., & Lindsay, D. S. (1993). Source monitoring. *Psychological Bulletin, 114*(1), 3–28. https://doi.org/10.1037/0033-2909.114.1.3

Klein, G. (2007). Performing a project premortem. *Harvard Business Review, 85*(9), 18–19.

Koriat, A., Lichtenstein, S., & Fischhoff, B. (1980). Reasons for confidence. *Journal of Experimental Psychology: Human Learning and Memory, 6*(2), 107–118. https://doi.org/10.1037/0278-7393.6.2.107

Lord, C. G., Lepper, M. R., & Preston, E. (1984). Considering the opposite: A corrective strategy for social judgment. *Journal of Personality and Social Psychology, 47*(6), 1231–1243. https://doi.org/10.1037/0022-3514.47.6.1231

Mitchell, D. J., Russo, J. E., & Pennington, N. (1989). Back to the future: Temporal perspective in the explanation of events. *Journal of Behavioral Decision Making, 2*(1), 25–38. https://doi.org/10.1002/bdm.3960020103

Moreau, L., & Missier, P. (Eds.). (2013). *PROV-DM: The PROV data model* (W3C Recommendation). World Wide Web Consortium. https://www.w3.org/TR/prov-dm/

Nygard, M. (2011, November 15). *Documenting architecture decisions*. Cognitect.

Popper, K. R. (1959). *The logic of scientific discovery*. Hutchinson.

Rashkin, H., Nikolaev, V., Lamm, M., Aroyo, L., Collins, M., Das, D., Petrov, S., Tomar, G. S., Turc, I., & Reitter, D. (2023). Measuring attribution in natural language generation models. *Computational Linguistics, 49*(4).

Schwenk, C. R. (1990). Effects of devil's advocacy and dialectical inquiry on decision making: A meta-analysis. *Organizational Behavior and Human Decision Processes, 47*(1), 161–176.

Tetlock, P. E., & Gardner, D. (2015). *Superforecasting: The art and science of prediction*. Crown.

Tversky, A., & Kahneman, D. (1974). Judgment under uncertainty: Heuristics and biases. *Science, 185*(4157), 1124–1131. https://doi.org/10.1126/science.185.4157.1124

Tyree, J., & Akerman, A. (2005). Architecture decisions: Demystifying architecture. *IEEE Software, 22*(2), 19–27. https://doi.org/10.1109/MS.2005.27

*Note on sources:* references are cited from the author's knowledge of the literature. Check page ranges, DOIs and the full author list for Rashkin et al. (2023) against the publishers' records before the RFC is accepted.
