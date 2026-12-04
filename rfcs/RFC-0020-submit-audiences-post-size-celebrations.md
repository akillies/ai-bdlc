# RFC-0020: Prepare to submit, mixed audiences, post size and celebrations

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §6.3, §7, §8.1, §10.1, R-CTX-3; kit/schemas/actions.schema.json, boundaries.schema.json, evaluation-set.schema.json; kit/core/gate.py, checks.py; templates/evaluation-set.md
- **Answers:** issue #6
- **Extends:** none directly. Related: RFC-0025 (speaking on signal), which governs when a seat posts; this RFC governs what and to whom
- **Note:** Since this draft was written, version 0.7 landed R-ROL-10 as R-REC-9: a password, a key, a token or a one-time code is refused and is not written to the record. The rest of this RFC remains a proposal.

## Problem

Four everyday actions fall between the lines of §8.1 and the boundaries file. Each has been met in field use.

1. **Applications and sign-ups.** A research routine drafts credit and grant applications. Each form accepts terms and states facts about the company. §8.1 rules out contracts and commitments at every level. It does not name the everyday click that accepts terms, creates an account or attests to a third party, though each binds the business.
2. **Mixed audiences.** A chat workspace often mixes members of the business with a wider network. `reach` (§6.3) assumes clean lines between internal and client audiences, so a seat could post internal material to a mixed channel labelled `internal`.
3. **Post size.** A seat's channel posts tend to grow until people stop reading them. R-CTX-3 requires text to be "bounded in length" and gives no default.
4. **Win announcements.** Celebrating a landed engagement is a common routine, and it leaks deal values and client names.

### Failure modes

**Table 1.** Failure modes

| Item | Failure | Consequence |
|---|---|---|
| Submit | The seat clicks "I agree" or submits a form | The business is bound by terms, or has attested facts, without a person's act |
| Submit | Credentials or one-time codes pass through the seat | The seat holds the means to act as the person (Saltzer & Schroeder, 1975) |
| Submit | The person approves a summary and the form differs | Approval of content not seen, contrary to R-AUT-7 |
| Audience | A channel that admits non-members is treated as internal | Internal material reaches outsiders; context collapse (Marwick & boyd, 2011) |
| Post size | Posts exceed what a reader takes in at a glance | Posts stop being read, and the one that matters is missed |
| Celebration | The post states an amount or names a client | Disclosure of confidential terms or of a person without consent |

### Definitions

- **Submit action.** Any action that, once taken, accepts terms, creates an account, or states facts about the business to a third party on its behalf.
- **Prepare to submit.** An action pattern in which a seat fills a form or draft and a person performs the submit from their own session.
- **Audience class.** The widest set of people who can read a channel: `internal` (members only), `one_client`, `many_clients`, `mixed` (members and non-members who are not clients), `public`.
- **Footprint.** The vertical space a post occupies in a shared channel on a reference display, before any thread is opened.

### Grounding

Human-in-the-loop design distinguishes which stages of an action automation performs (Parasuraman et al., 2000). Leaving the final, binding act to a person keeps the decision where accountability lies, and showing the person the exact filled content guards against the vigilance failures Bainbridge (1983) described, in which a person nominally in control approves what they did not examine. Privacy as contextual integrity holds that a flow of information is appropriate or not by the norms of the context it moves into (Nissenbaum, 2004), so an audience is a property of the channel and not of the sender's intent. On length, working memory is narrow, and extraneous material competes with what the reader needs (Sweller, 1988; Mayer & Moreno, 2003). Attention is the scarce resource in an information-rich setting (Simon, 1971), and a seat's posts spend other people's.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 (Bradner, 1997). Identifiers are provisional.

### 1. Submit actions and the prepare-to-submit pattern

Add to the list of what no level permits (§8.1): "accepting terms, creating an account, or attesting facts about the business to a third party".

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-AUT-17 | The gate MUST refuse a submit action from a seat at every level. | T | Fixture: an action whose catalogue entry has `kind: submit` is denied at Level 3 | spec §8.1; `gate.py` |
| R-ROL-9 | An action catalogue MAY declare an action with `pattern: prepare_to_submit`. Its approval MUST show the person the exact filled content, field by field, and its result MUST be a draft handed to the person, who submits from their own session. | T | Fixture: the approval view contains every filled field; a release yields a draft and no outbound call | spec §6.3, R-AUT-7; `actions.schema.json`; `approvals.py` |
| R-ROL-10 | Credentials, passwords and verification codes MUST NOT pass through a seat. A request that carries one MUST be refused and MUST NOT be written to the record. | T | Fixture: a request containing a six-digit code field labelled as a verification code, or a field named `password`, is refused and absent from the record | spec §10.1; `gate.py` |

### 2. Audience classes

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-CTX-6 | The boundaries MUST list each shared channel a seat may post to, with its audience class. A channel that admits anyone outside the business MUST NOT be classed `internal`. | T | `validate` fails a channel that lists non-members with class `internal` | spec §10.1; `boundaries.schema.json` `channels` |
| R-CTX-7 | A post to a channel of class `mixed` MUST be treated as at least `many_clients` reach, and a post to a `public` channel as `public`, whatever the catalogue states. A post to a channel not listed MUST be refused. | T | Fixture: an internal-reach action addressed to a mixed channel is routed as `many_clients` | spec §6.3, R-AUT-4; `gate.py` |

### 3. A default for post size

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-CTX-8 | A seat's post to a shared channel SHOULD occupy no more than a stated share of a reference display (suggested a quarter of a 27-inch screen at default scale, about 15 lines of chat text), and no more than a third where it carries media or buttons. Detail beyond that goes to a thread. | T | A fixed-rule check in the category's evaluation set counts rendered lines; a post over the limit fails the check | spec R-CTX-3; `evaluation-set.schema.json`; templates/evaluation-set.md |

The figure is a soft default. A business MAY set it tighter (R-AUT-14).

### 4. Celebrations

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-EVL-8 | Every evaluation set for a category that announces results MUST include must-never-fail entries for: stating an amount, rate or deal term; and naming a client or a person outside the business without their recorded consent. | T | `validate` fails an announcement category's set without both entries | spec §7, R-EVL-1; templates/evaluation-set.md |

A celebration credits the help given and the people who gave it.

### Protocol

1. Mark each catalogue action that submits as `kind: submit`. Replace any that a seat performs today with a `prepare_to_submit` twin.
2. List every shared channel in the boundaries with its audience class, from the channel's actual membership on the day it is listed. Re-check membership at each quarterly review.
3. Add the post-size check and, for announcement categories, the two must-never-fail entries to the relevant evaluation sets.

## Measurement and reporting

- **Submit.** Report the count of submit actions refused per quarter. Any non-zero count of submits that reached a third party is a trust incident.
- **Audience.** Report channels by class, and the date each was last checked against membership.
- **Post size.** Report, per seat and channel, the median and 90th percentile of rendered lines per post, and the share of posts that moved detail to a thread. Where read or reaction data exist, report engagement by post length; the default is wrong if longer posts are read as often as short ones.
- **Celebrations.** Report the must-never-fail results with the count of cases (n); any failure fails the set (R-EVL-4).

## Alternatives considered

- **No change.** Set aside: each gap is a way to bind or disclose without a person's act.
- **Allow submit at Level 3 for low-stakes forms.** Set aside: accepting terms is a commitment, and commitments are outside every level by design.
- **Infer audience from channel name.** Set aside: names are not membership.
- **A hard character limit.** Set aside: rendering varies with media and markup, and a share of the display is what the reader experiences.

## Effect on conformance

Adds R-AUT-17, R-ROL-9, R-ROL-10, R-CTX-6, R-CTX-7, R-CTX-8 and R-EVL-8, all tested. An existing adopter classifies its channels, marks submit actions, and adds two entries to any announcement set.

## Effect on AI-SDLC parity

None.

## Limitations

- The credential check catches labelled fields and common patterns. A code pasted into free text may evade it; R-ROL-10 is a first defence, and the harness's own controls remain necessary.
- Membership changes. A channel correctly classed today may admit an outsider tomorrow; the quarterly re-check bounds the exposure only to a quarter.
- The post-size figure comes from one owner's ruling and is untested elsewhere.

## Relation to common practice

Finance teams already separate preparing a payment from releasing it. This applies the same split to forms, sign-ups and attestations. Communications teams already keep internal and external channels apart and avoid deal figures in public announcements; the RFC makes those habits checkable for a seat.

## Evidence

Field evidence from one adopter, reported under RFC-0012, in the form of four operating rules: a person makes the last click; a mixed channel is never internal; a soft size limit applies, with detail in a thread; and an announcement celebrates the help and never the money.

**What would show this was a mistake.** If prepare-to-submit drafts are routinely submitted unchanged and unread, the approval adds no protection and the pattern needs a different check. If post-size limits measurably reduce the information people act on, the default is too tight.

## References

Bainbridge, L. (1983). Ironies of automation. *Automatica, 19*(6), 775–779. https://doi.org/10.1016/0005-1098(83)90046-8

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Marwick, A. E., & boyd, d. (2011). I tweet honestly, I tweet passionately: Twitter users, context collapse, and the imagined audience. *New Media & Society, 13*(1), 114–133. https://doi.org/10.1177/1461444810365313

Mayer, R. E., & Moreno, R. (2003). Nine ways to reduce cognitive load in multimedia learning. *Educational Psychologist, 38*(1), 43–52. https://doi.org/10.1207/S15326985EP3801_6

Nissenbaum, H. (2004). Privacy as contextual integrity. *Washington Law Review, 79*(1), 119–157.

Parasuraman, R., Sheridan, T. B., & Wickens, C. D. (2000). A model for types and levels of human interaction with automation. *IEEE Transactions on Systems, Man, and Cybernetics, Part A: Systems and Humans, 30*(3), 286–297. https://doi.org/10.1109/3468.844354

Saltzer, J. H., & Schroeder, M. D. (1975). The protection of information in computer systems. *Proceedings of the IEEE, 63*(9), 1278–1308. https://doi.org/10.1109/PROC.1975.9939

Simon, H. A. (1971). Designing organizations for an information-rich world. In M. Greenberger (Ed.), *Computers, communications, and the public interest* (pp. 37–72). Johns Hopkins Press.

Sweller, J. (1988). Cognitive load during problem solving: Effects on learning. *Cognitive Science, 12*(2), 257–285. https://doi.org/10.1207/s15516709cog1202_4

*Note on sources:* references are cited from the author's knowledge of the literature. Check page ranges and DOIs against the publishers' records before the RFC is accepted.
