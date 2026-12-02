# Regulatory overlay and business variations

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

> Not legal advice. This section describes good practice in general terms. Duties under employment, privacy and other law differ by country and change. Confirm what applies to you with qualified advisers.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs. Nothing here is legal advice. Regulatory facts are examples as of 2026-12-01 and MUST be confirmed with counsel for each jurisdiction.

## 1. The overlay

Regulation changes what agents may do, what must be kept, who must sign, and what must be explained. AI-BDLC handles this with one overlay that tightens the defaults of any profile, in place of a separate framework for each industry.

1. A business MUST declare the regimes that apply to it in a regimes file kept next to the Compass. Each entry states the regime, jurisdiction, the business's legal role (for example covered entity, deployer, processor, registered firm), the lines it applies to, and its effective date.
2. Each regime is applied through an regulatory pack: a small, versioned, dated checklist that sets any of the following.

| Setting | Effect |
|---|---|
| Data classes | Adds classes (for example health information, privileged, student record, material non-public information) and their handling rules |
| Autonomy ceilings | A maximum autonomy level per task category that earned trust cannot exceed |
| Required checkpoints | Mandatory checks, with the role that must evaluate each |
| Retention | A minimum period, and a maximum where law requires deletion |
| Qualified sign-off | A required role: licensed professional, compliance officer, or a reviewer independent of whoever built the seat |
| Evidence | Explainability, validation and monitoring records to be kept |

3. Regulatory packs MUST only tighten defaults, never loosen them. Where packs conflict, the stricter value applies. A multinational business MAY scope a pack to named lines or regions, above one global floor.
4. A declared regime without a pack, or a pack that cannot be evaluated, fails closed: affected work waits.
5. A task category named by any pack is regulated. Regulated categories cannot rise above the pack's ceiling, however strong the trust record.
6. Every pack MUST carry a review date. A pack past its review date MUST be flagged at the weekly meeting.
7. Conformance Level 3 in a regulated business requires counsel to have confirmed the regimes file.
8. A change of regime (a new market, a new law taking effect) MUST trigger a Compass review.

## 2. Requirements every regulated business needs

1. **Qualified person.** Where a pack requires it, sign-off MUST come from a person holding the stated qualification, licence or independence, not any accountable person.
2. **Decisions about people.** Where an agent contributes to a decision about a client, applicant, patient, student or employee (credit, coverage, eligibility, scheduling, discipline), the business MUST be able to give reasons, offer human review, and keep evidence of testing for unfair bias, as the applicable pack requires.
3. **Agent disclosure.** Outbound messages and content MUST disclose agent involvement where a regime requires it.
4. **Incidents.** The business MUST maintain an incident process with the notification deadlines its regimes set (for example data-breach and operational-incident reporting), triggered from the decision record.
5. **Third parties.** The business MUST keep a register of model, platform and tool vendors that touch regulated data, with the agreements the regime requires (for example business associate agreements, processor terms, bans on training with the business's data) and an exit plan.
6. **Retention and erasure.** Where a regime requires write-once retention and another requires erasure, the record keeps an entry showing that a deletion occurred, without its content (a tombstone), plus a legal-hold flag that suspends deletion when required.
7. **Hard constraints in the priority list.** Regulatory deadlines and obligations are constraints, not weights. They MUST NOT be outranked (see [priority.md](priority.md) §3).

## 3. Sector notes

Informative. Examples to confirm with counsel.

| Sector | Typical effects on AI-BDLC |
|---|---|
| Healthcare | Health-information data class with minimum-necessary access per seat; vendor agreements before any seat touches patient data; agent output that informs diagnosis or treatment capped at drafting unless a person has determined it falls outside medical-device rules; consent and suppression checks on every patient message; long retention for compliance records |
| Banking, lending, investment | Every seat that influences a decision registered as a model, with inventory, risk tiering, independent validation and monitoring (US SR 11-7; Canada OSFI E-23 from 2027-05-01); AI-generated client communications retained and supervised as firm communications, sent only through captured channels; claims about AI capability signed off with evidence; recommendations capped at drafting under fiduciary and suitability duties; agents may gather and flag for anti-money-laundering checks but never clear or file; reason codes for credit decisions; no agent approves entries or payments |
| Insurance | Written AI programme, bias testing and vendor audit rights (many US states have adopted the NAIC AI bulletin); no autonomous underwriting or claim denial; reasons for adverse decisions |
| Legal | Privileged data class with strict per-matter isolation; vendor terms that bar training on inputs; a lawyer reviews all work product; no legal advice to the public from agents |
| Public sector | Autonomy ceiling set by the impact level of the decision; impact assessment, notice and recourse; procurement and data-residency checkpoints |
| Education | Student-record and minor data classes; no contact with minors without consent; grading and admissions capped at drafting |
| Energy, utilities, telecoms | No agent write access to operational systems; incident reporting as a checkpoint |
| Defence and export-controlled work | Export-controlled data class; vendor and hosting region restricted; no untrusted-network tools |

Cross-cutting regimes to consider (dates as understood on 2026-12-01; verify each before relying on it): the EU AI Act (transparency and staff AI-literacy duties now; high-risk duties from 2027-12-02, product-embedded duties from 2028-08-02, as amended in 2026), state and provincial automated-decision laws, privacy laws on profiling and opt-out, consumer-protection rules on AI claims and fake reviews, employment rules where agents rank, schedule or monitor staff, and accessibility law for any channel an agent operates.

## 4. Business variations

| Variation | What changes |
|---|---|
| Nonprofit or charity | Mission is the purpose; a funds input replaces cash, split between restricted and unrestricted money; donors and grants are the money flow; the trust account covers donors and beneficiaries; fundraising consent rules apply |
| Cooperative or employee-owned | The Compass is adopted by member vote; autonomy changes and Compass edits need a defined governance body and quorum; agents must not shape member votes or communications unchecked |
| Franchise | The franchisor Compass is inherited; each franchisee adds a local Compass that may narrow but not contradict; franchisee data isolated from the franchisor |
| Public company | Material non-public information as a data class with restricted lists and trading windows; anything to investors or the press signed by a person; seats feeding financial reporting capped at internal action |
| Family business | A tiebreak rule for multiple owners; clear separation of personal and business data and spending; succession planning outside the Compass but linked to [accountability-and-continuity.md](accountability-and-continuity.md) |
| Solo operator or micro-business | One person is owner, approver and accountable person, so separation of duties is impossible; a lightweight tier with a one-page Compass, weekly self-review and an outside reviewer for the highest-risk items |
| Marketplace or platform | A two-sided ideal client (supply and demand); balance between sides as a priority input; the trust account covers both sides and disputes |
| Retail and hospitality | Sampling review instead of per-item approval for high-volume, low-value interactions, with safety, allergen and consumer-protection checks as hard gates; reviews are untrusted input and responses are outbound |
| Agency with white-label work | The client's regime can bind the agency; disclosure of agent use is a contract matter; per-client isolation matters most |
| Grant-funded organisation | Grants are restricted obligations with deliverable schedules that enter the capacity input; funder rules on reporting, allowable cost and data residency apply |
| Multinational | Regimes attach per line and jurisdiction; data localisation and cross-border transfer are checkpoints |
| Business in crisis or turnaround | A time-limited crisis mode, declared and approved by a person, narrowing to cash and survival work with tighter spending limits and every overlay ceiling still in force; creditor communications and payment sequencing signed by a person |
