# RFC-0029: The job: a sealed handoff for each task

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §6.2 R-ROL-3, §8.3, §9.1, §10.3; spec/glossary.md (Job); kit/schemas/role-pack.schema.json; new kit/schemas/job.schema.json; kit/core/gate.py, record.py; conformance/requirements.json
- **Extends:** R-ROL-3 (a handoff states the fields the receiver needs). Related: RFC-0003 (handover of the operator role), RFC-0024 (decision records), RFC-0026 (the feedback loop)

## Problem

The role pack is the role's briefcase (§6.2). It holds what the role always carries. It says nothing about a single piece of work handed to a seat or a person: what the task is, why it matters, how much effort it deserves, what done looks like, who approves it and how the result comes back.

R-ROL-3 asks a handoff to state the fields the receiver needs, and leaves those fields to each business. In field use this produced a handoff that carried an agent's name and a free-text request of a few hundred characters. Nothing travelled with it that a person could check later: no test for done, no budget, no narrowing of what the seat could read, and no path for the result to return. When the result was wrong there was no record of what the seat had been given.

**Example.** A person asks a seat to "draft the renewal note for the client". The seat writes one, at a length it chose, from material it chose, and posts it. Nobody can say whether it was asked for a short note or a full proposal, whether it was allowed to read the pricing file, or whether the person who asked has approved what went out.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional. Kind T is tested and kind A is attested, as in spec §1.2.

### Definitions

- **Job.** One unit of work handed from a person or a role to a seat or a person, carried with the role pack of the role doing it.
- **Packed.** A job with every required field filled.
- **Sealed.** A packed job whose fields are fixed by a content hash at the moment of handoff.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-JOB-1 | A job MUST carry: the task; the intent (why it matters, in the asker's words); the appetite (the effort it deserves, as time or size); the context it may read, as a subset of the role's zones; a budget in tokens or money; a test for done that a person can apply; the approval path (who approves, at which level of §8); and where the result returns. | T | `job.schema.json` refuses a job missing any field | §6.2; `job.schema.json` |
| R-JOB-2 | A handoff MUST be refused when the readiness check fails. The check covers the fields of R-JOB-1, that the receiver holds the kind of task at a level that permits the approval path, and that the context asked for lies inside the receiver's zones. A refusal MUST be recorded as a gap with its reason, and MUST NOT be guessed past. | T | Fixture: a job with no test for done is refused and a gap entry is written | R-ROL-3; `gate.py` |
| R-JOB-3 | A job MUST be sealed at handoff. The seal is the hash of its fields, written to the record, so the inputs can be replayed later. A change after sealing MUST be a new job that references the first. | T | Fixture: an edit to a sealed job's budget is refused; a re-pack with a reference is accepted | §9.1; `record.py` |
| R-JOB-4 | A job MUST move through named states: packed, handed, working, delivered, accepted, edited, rejected, withdrawn. Each move MUST be a record entry carrying the job's seal. | T | Fixture: a move from packed to delivered with no handed entry is refused | §9.1 |
| R-JOB-5 | A delivered job MUST return to the person named in its approval path, who accepts, edits or rejects it. An edit or a rejection MUST carry a reason, and the reason MUST be offered as a proposed lesson under §10.3. | T | Fixture: a rejection with no reason is refused; a reason produces a lesson proposal | §10.3; RFC-0026 |
| R-JOB-6 | A job MUST NOT widen what the receiver may do. Its context MAY only narrow the receiver's zones, and its budget MAY only lower the seat's budget under R-MET-1. | T | Fixture: a job naming a zone outside the seat's boundaries is refused | §8.2, §10.1 |
| R-JOB-7 | The spend and time used by a job SHOULD be recorded against its seal, so return on compute (R-MET-2) can be read per job. | A | Attested by the operator | §11 |

### Glossary

Add **Job**: "One unit of work handed to a seat or a person, with its task, intent, appetite, context, budget, test for done, approval path and return. A job travels in the role's briefcase and is sealed when handed over."

## Alternatives considered

- **Leave the fields to each business under R-ROL-3.** Set aside: in field use the fields were left empty, and nothing in conformance noticed.
- **Put the job fields in the role pack.** Set aside: the pack is stable and approved as it stands (R-ROL-8); a job changes for every task.
- **Use the AI-SDLC handoff contract as is.** Set aside as the only form: it is written for software work and carries no appetite, intent or approval path. The job schema SHOULD map to it so a job that crosses into build work keeps its seal.

## Effect on conformance

Adds R-JOB-1 to R-JOB-7. Level 1 gains R-JOB-1 and R-JOB-2. Level 2 gains R-JOB-3 to R-JOB-6. An existing adopter keeps its current handoffs working and adds the job fields; a kit MAY ship the job layer behind a switch until the business turns it on.

## Effect on AI-SDLC parity

Touches `spec/ai-sdlc-bridge.md` §5 (records): a job handed to build work SHOULD carry its seal into the AI-SDLC handoff, so the two records join. A matching proposal in AI-SDLC is not needed for the business side to adopt this.

## Evidence

Field evidence from one adopter (a six-founder firm whose people each work a few hours a week): its handoff carried a name and a free-text request, and a later review could not reconstruct what a seat had been given for any delivered piece of work. Shape Up's appetite (Singer, 2019) and the definition of done in common agile practice are the sources for two of the fields.

**What would show this was a mistake.** If, after a quarter, sealed jobs show no fall in rejected or edited deliveries against the earlier free-text handoffs, the fields cost more than they return, and R-JOB-1 should shrink to the task, the test for done and the approval path.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174

Singer, R. (2019). *Shape Up: Stop running in circles and ship work that matters*. Basecamp. https://basecamp.com/shapeup
