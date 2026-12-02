# Evaluations: how each function proves its work

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. The idea

Informative. When an agent does the work, the person's job becomes knowing whether the work is right. Software teams answer that with tests. An evaluation gives every other function the same instrument: a set of real cases, a written standard for what good means, and a scorer that is separate from the agent being scored.

Evaluations test an agent against known work before it acts. Shadow mode (see [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md) §4) tests it against live work without acting. A seat needs both to earn autonomy.

## 2. What an evaluation set contains

An evaluation set covers one task category in one function. It MUST contain:

| Part | What it is |
|---|---|
| Cases | Real past examples of the task with the outcome people accepted, plus cases known to be wrong |
| Standard | What good means for this task, written in terms a reviewer can observe |
| Scorer | The check applied to each case: a fixed rule, a person, or a separate model checked against people |
| Pass mark | The agreement rate required, and the cases that must never fail |
| Owner | The named person accountable for the set |

1. The standard MUST be written or approved by the person accountable for the function. Agents MAY propose cases and draft standards. A person approves them.
2. The agent under evaluation MUST NOT score itself, and MUST NOT have access to the cases held back for testing (Charter P7).
3. Where a fixed rule can check a property (a total, a date, a required clause, a price floor), the fixed rule MUST be used ahead of any judgment (Charter P2).
4. A model used as scorer MUST be checked against people on a sample at a stated interval. The check MUST include cases known to be wrong, and MUST record how often the scorer passes them, because a scorer that passes everything agrees with people most of the time. A scorer SHOULD come from a different model family than the seat it scores. A change of scorer model is a material change.
   A person used as scorer SHOULD NOT have written the output and SHOULD score without seeing who or what produced it.
5. Every set MUST include cases at the boundaries of the Compass: work the business turns down, clients it does not serve, and methods it does not use.
6. Every set MUST include must-never-fail cases for the errors that cost most (a wrong amount, a breach of confidence, a commitment the business cannot keep). One failure on these blocks promotion regardless of the overall rate.

## 3. Where cases come from

1. Cases SHOULD be drawn from the decision record: approved outputs, edited outputs with the edit, and rejections with the reason.
2. Every reversal, complaint or person-caught error in a category MUST be added to that category's set as a case within a stated period. An error the business has paid for once becomes a test it runs from then on.
3. A portion of the set MUST be held back: never shown to the seat, and never used to tune its playbook or prompt. Results that support a promotion MUST come from held-back cases. The owner refreshes the held-back portion at a stated interval, and after any run in which its cases were used to change the playbook.
4. Cases containing personal or client-confidential data MUST follow the data classes in [security-and-privacy.md](security-and-privacy.md). Synthetic or redacted cases MAY be used where the original cannot be kept.

## 4. Evaluations by function

Informative. Examples, to be adapted.

| Function | Example task | Fixed-rule checks | Judgment the standard captures | Counter-measure |
|---|---|---|---|---|
| Client delivery | Status update to a client | Facts match the project record; no unapproved dates | Tone fits this client; bad news is stated plainly | Client replies asking for clarification |
| Sales | Proposal draft | Price at or above floor; scope matches an approved offer | Fit with the ideal client; claims the firm can support | Scope disputes after signing |
| Marketing | Article or campaign draft | No unverified claims; required disclosures present | Voice, relevance to the ideal client | Unsubscribes and complaints |
| Finance | Invoice chase | Amount, due date and contact match the ledger | Firmness suited to the relationship and its history | Clients lost after collection contact |
| Operations | Schedule or purchase recommendation | Within budget and capacity limits | Trade-off between cost, speed and risk | Rework and expedite costs |
| People | Screening summary for a hire | Criteria applied are the published ones | None delegated: a person decides (see [regulated.md](regulated.md)) | Appeals and reversals |
| Customer success | Renewal risk brief | Renewal date and value match the contract; usage figures cite the product data | Which accounts are at risk and why | Renewals lost that the brief rated safe |
| Solutions engineering | Technical answer before a sale | Every capability stated exists in the current release | What may be promised, and what must be marked as not committed | Promises that implementation could not keep |
| Field service | Dispatch recommendation | Certification held; response time meets the contract; parts confirmed | Priority between jobs | Repeat visits and cost per visit |
| Product | Demand signal digest | Every signal cites its source | Which signals matter | Signals later found duplicated or invented |
| Support | Reply to a client question | Answer matches the current playbook or policy | When to hand over to a person | Repeat contacts on the same issue |

## 5. When evaluations run

1. Before a seat gains autonomy in a category.
2. After any material change to a model, tool, prompt or playbook, before the change serves live work (see [accountability-and-continuity.md](accountability-and-continuity.md) §3).
3. At a stated interval, to detect drift.
4. After an incident in the category.

Results MUST be written to the decision record with the set version, the scorer and the outcome.

## 6. Judgment at the edge

1. Each evaluation set defines a coverage boundary: the kinds of case it has tested. A seat's autonomy in a category MUST NOT extend past that boundary. Whether a case is inside coverage MUST be decided by a fixed rule or a person. A seat's own view that a case is covered is not sufficient.
2. A seat MUST hand a case to a person when the case falls outside coverage, when fixed rules and the standard conflict, or when the action is irreversible, is not correctable, or reaches the public (see [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md) §5).
3. A person's decision on a handed-over case SHOULD be recorded with its reason and added to the set. The boundary moves outward as people decide new cases, and people's attention moves with it.
4. These decisions stay with people in every category: writing and changing the standard, changing the Compass, setting the pass mark, and accepting a risk on behalf of the business.

Informative. This is the working meaning of "people decide, agents propose". The person's contribution is concentrated where the business has no settled answer yet.

## 7. Evaluating the evaluators

1. Review is checked under [people.md](people.md) §4, to protect reviewers from overload and to confirm that agent work is being read.
2. A static set shows whether a seat still does known work. It does not show that the work arriving has changed. The owner SHOULD compare a sample of live cases with the set at a stated interval and add the kinds that are missing.
3. A small set certifies little. Ten cases support a start at drafting, and nothing more. A set that supports autonomy SHOULD hold at least thirty held-back cases.
4. A set that passes at or near 100 percent for a sustained period SHOULD be reviewed: it may be too easy, or out of date.
5. A set SHOULD be compared with outcomes. If a seat passes its evaluations while complaints or reversals rise, the set is measuring the wrong thing and MUST be revised before further promotion.
6. The owner MUST review each set at a stated interval and after any change to the Compass.

## 8. Proportion

1. A business in data-poor mode (see [priority.md](priority.md) §7) MAY start a set with ten cases and a one-page checklist, and grow it from the decision record.
2. Time spent building and maintaining evaluations counts towards framework upkeep under Charter P11.
3. A category with no evaluation set stays at drafting: a person approves every action.
4. In a small firm most categories never gather thirty held-back cases. Proposals and client delivery are usually among them. Those categories stay at drafting by design, and the firm still gains from the drafts and from the written standard.

## 9. Conformance

A business at conformance Level 3 or above MUST have an evaluation set for every category in which a seat acts without per-action approval.
