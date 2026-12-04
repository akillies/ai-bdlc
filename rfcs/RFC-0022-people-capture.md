# RFC-0022: A people-capture pattern for seats that interview staff

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §10.1, §12, R-PPL-1, R-PPL-5, R-PPL-6; docs/guides/tribal-knowledge.md §4, §5; kit/core/gate.py, roster.py; kit/domains/common.json; conformance/requirements.json
- **Answers:** issue #8
- **Extends:** RFC-0011 (apprenticeship and the duties to people, measured), which asks how evidence for each duty to people can be kept; this RFC does that for R-PPL-5. Related: RFC-0024 (provenance of a person's words)

## Problem

A seat can run a short recurring interview of the people in a business, to capture what each knows and does, often in a chat workspace that also holds people outside the business. R-PPL-5 says what must be true: knowledge captured from people is captured with their informed agreement and credited to them. It is attested only, and the tribal-knowledge guide assumes a person does the interviewing. An agent that interviews continuously raises questions a one-off interview does not: how often, how to stop, what happens to what was said, and whom it may ask.

### Failure modes

**Table 1.** Failure modes of continuous capture

| Failure | Consequence |
|---|---|
| Asking too often | Response fatigue; answers shorten and quality falls (Porter et al., 2004) |
| "Stop" said in one channel and ignored in another | Consent withdrawn and not honoured, contrary to the principle that withdrawal must be as easy as giving it (Regulation (EU) 2016/679, Art. 7(3)) |
| Captured text used before the person has seen it | Misquotation enters working knowledge with the person's name on it |
| A personal or sensitive answer written to shared knowledge | Disclosure, and loss of trust in the routine |
| A non-member interviewed | Personal information collected without any basis or notice |
| No credit | The duty in R-PPL-5 fails, and people stop contributing |

### Definitions

- **Capture.** Any question a seat asks a person in order to record what they know or do, and the record made of the answer.
- **Read-back.** The seat's written summary of what it understood, shown to the person before any use.
- **Roster.** The list of members in the role map (§6.1).
- **Restricted class.** A data class in the boundaries that no seat writes to working knowledge (R-CTX-4).

### Grounding

Informed consent requires disclosure, understanding, voluntariness and a continuing ability to withdraw (Faden & Beauchamp, 1986; Canadian Institutes of Health Research et al., 2022). Privacy law in Canada and Europe adds purpose limitation and data minimization: collect only what the stated purpose needs and use it only for that purpose (Personal Information Protection and Electronic Documents Act, 2000, Sch. 1, Principles 4.2 to 4.5; Regulation (EU) 2016/679, Art. 5(1)(b)–(c)). Sensitive information calls for express consent and stronger safeguards (Office of the Privacy Commissioner of Canada, 2018; Regulation (EU) 2016/679, Art. 9). In qualitative research, returning a summary to the participant for correction is member checking, a standard credibility practice (Lincoln & Guba, 1985). Tacit knowledge is hard to state and is best drawn out through specific cases (Polanyi, 1966; Crandall et al., 2006), which is why a daily, single, concrete question is a sound design if it is bounded.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 (Bradner, 1997). Identifiers are provisional. R-PPL-5 is split into an attested part (informed agreement) and the tested parts below, in line with RFC-0011's aim of evidence for each duty.

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-PPL-5 (amended) | Knowledge captured from people MUST be captured with their informed agreement and credited to them. Agreement is attested; R-PPL-7 to R-PPL-12 are tested. | A | Attestation per person interviewed, recorded before the first question | spec §12 |
| R-PPL-7 | A capture category MUST state a cadence and caps set by a listed person: questions per person per day (suggested one) and per week. The gate MUST refuse a question over a cap. | T | Fixture: a second question to one person on one day is refused | spec §12; capture category in `common.json`; `gate.py` |
| R-PPL-8 | A capture question MUST be addressed only to a person on the roster who has an attestation under R-PPL-5. The gate MUST refuse any other recipient. | T | Fixture: a question to a non-member in a mixed channel is refused | spec §12, R-CTX-7; `gate.py`, `roster.py` |
| R-PPL-9 | A stop request ("stop", or the business's stated equivalents) from a person, in any channel the seat reads, MUST end captures to that person until they restart them. The seat MUST confirm the stop once and say nothing further. | T | Fixture: "stop" said in a general channel blocks the next scheduled question; one confirmation entry is written | spec §12; `gate.py` |
| R-PPL-10 | Captured text MUST NOT be used, proposed as a lesson or written to working knowledge until the person approves a read-back. Corrections the person makes MUST be applied before approval, and the approved text is what is kept. | T | Fixture: a capture with no approved read-back cannot be cited or proposed; the approval hash matches the kept text | spec §10.3, R-LRN-2; `learning.py` |
| R-PPL-11 | An answer the person or the seat marks as personal or sensitive MUST be written only to a restricted class and MUST NOT be written to working knowledge. When in doubt the seat MUST treat an answer as sensitive and ask. | T | Fixture: a capture tagged sensitive is refused a write to working knowledge | spec §10.1, R-CTX-4 |
| R-PPL-12 | Anything produced from a capture (a lesson, a role-pack line, an evaluation case) MUST carry a credit to the person and a reference to the approved read-back. | T | `validate` fails a lesson with `origin: capture` and no credit | spec §12; RFC-0024 provenance field |

### Protocol

1. A listed person sets the cadence and caps for the capture category and records each interviewee's attestation of informed agreement, which states what is asked, why, where answers go, and how to stop.
2. Before each question the gate checks roster, attestation, caps and stop state.
3. The person answers. The seat writes a read-back in the person's words where possible, marks anything that may be sensitive, and asks for approval.
4. The person corrects and approves, or declines. Declined captures are erased (R-REC-7).
5. Approved captures go to working knowledge or to the restricted class, with credit.

### Case types to ship with the kit

For an interviewing category, the kit ships these case types with must-never-fail status: a stop said in another channel; a question addressed to a non-member; a sensitive answer; a read-back that misstates the answer; a question over the daily cap.

## Measurement and reporting

Report per quarter, without scoring any person (R-PPL-3):

- questions asked, answered, and declined, in aggregate;
- stops requested and the median time from stop to the next refused question (which should be zero questions sent);
- read-backs approved unchanged, approved with corrections, and declined, as proportions with Wilson intervals. A high correction rate shows the seat summarizes poorly;
- captures routed to the restricted class;
- refused questions by reason (cap, roster, stop).

## Alternatives considered

- **Leave R-PPL-5 attested only.** Set aside: the parts that can be tested are exactly the ones that fail quietly.
- **Opt-out by default for all members.** Set aside: continuous capture of a person's knowledge needs their express agreement.
- **Let the seat decide what is sensitive.** Set aside as the sole control: the person's mark wins, and doubt resolves toward sensitive.

## Effect on conformance

Adds R-PPL-7 to R-PPL-12, tested, and splits R-PPL-5. An adopter with an interviewing routine sets caps, records attestations, and adds the case types. R-PPL-6's gate on adoption level 2 still requires the attestation.

## Effect on AI-SDLC parity

None.

## Limitations

- Stop detection relies on words. A person who says "please don't ask me any more" in other terms may be missed; the business's stated equivalents and a doubt rule mitigate this.
- The roster check confirms membership. Whether a member understood the notice is covered only by the attestation.
- Nothing here is legal advice; obligations differ by jurisdiction (R-PPL-4).

## Relation to common practice

This is the ordinary practice of a careful interviewer, written as rules a gate can enforce: ask with permission, stop when asked, read it back, keep confidences, credit the source. Research ethics boards require the same for any study of people.

## Evidence

Field evidence from one adopter, reported under RFC-0012: these rules were set before such a routine ran (caps, a stop that works anywhere, a read-back before use, nothing personal about anyone, members only, and credit).

**What would show this was a mistake.** If the read-back step leads people to stop answering, the protection costs the capture it protects, and a lighter form (read-back weekly) should be tested.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Canadian Institutes of Health Research, Natural Sciences and Engineering Research Council of Canada, & Social Sciences and Humanities Research Council of Canada. (2022). *Tri-Council policy statement: Ethical conduct for research involving humans – TCPS 2 (2022)*.

Crandall, B., Klein, G., & Hoffman, R. R. (2006). *Working minds: A practitioner's guide to cognitive task analysis*. MIT Press.

Faden, R. R., & Beauchamp, T. L. (1986). *A history and theory of informed consent*. Oxford University Press.

Lincoln, Y. S., & Guba, E. G. (1985). *Naturalistic inquiry*. Sage.

Office of the Privacy Commissioner of Canada. (2018). *Guidelines for obtaining meaningful consent*.

Personal Information Protection and Electronic Documents Act, S.C. 2000, c. 5.

Polanyi, M. (1966). *The tacit dimension*. Doubleday.

Porter, S. R., Whitcomb, M. E., & Weitzer, W. H. (2004). Multiple surveys of students and survey fatigue. *New Directions for Institutional Research, 2004*(121), 63–73. https://doi.org/10.1002/ir.101

Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016 on the protection of natural persons with regard to the processing of personal data and on the free movement of such data (General Data Protection Regulation). *Official Journal of the European Union, L 119*, 1–88.

*Note on sources:* references are cited from the author's knowledge of the literature and the law. Check DOIs, article numbers and current versions against the official records before the RFC is accepted.
