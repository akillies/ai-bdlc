# RFC-0025: Speaking on signal, intent over commands, and the blocker sweep

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §6.2, §7, §8.3 R-AUT-9, §10.1, §11; kit/schemas/boundaries.schema.json, evaluation-set.schema.json; kit/domains/common.json; templates/role-pack.md, evaluation-set.md; conformance/requirements.json
- **Answers:** issue #11, items 3 (speak on signal), 6 (intent over commands) and 7 (a blocker sweep as a standard kind of task)
- **Extends:** RFC-0006 (the "needs you" band of the controls surface), RFC-0020 (post size and audiences). Related: RFC-0019 (vitals), whose alarms are one source of signal

## Problem

Three lessons from field use concern how a seat listens and when it speaks.

1. **Speak on signal (item 3).** Scheduled daily posts are received as interruptions. People want a seat that keeps a live picture and speaks only when something matters: a blocker it can help clear, an opening toward revenue, a risk to the metabolism, or something it can build with them. §11 already says "nothing to do" is a correct and common result for a check. Nothing says the same for speech, and nothing scores noise as a failure.
2. **Intent over commands (item 6).** People ask in plain words. The seat should pick the right view or sub-routine itself. Command forms are useful shortcuts and should never be required.
3. **The blocker sweep (item 7).** A useful recurring routine is a scan of the store, the task list and each person's waiting decisions for anything waiting on a person, raised with the one person who can unblock it, in one line: what is waiting, why it matters, and the smallest next step. It stays silent on what is already resolved, and does not raise again an item a person has already seen.

### Failure modes

**Table 1.** Failure modes

| Item | Failure | Consequence |
|---|---|---|
| Speech | False alarms: posts with nothing worth acting on | Alert fatigue; real signals ignored (Breznitz, 1984; Cvach, 2012) |
| Speech | Misses: silence when something mattered | The seat adds no awareness |
| Speech | Interruptions at a poor moment | Each costs resumption time and raises stress (Mark et al., 2008) |
| Intent | The seat requires command words | People who do not know them get no help |
| Intent | Wrong sub-routine picked | Wrong action, possibly with stakes |
| Intent | Out-of-scope request forced into an intent | Confident wrong answer (Larson et al., 2019) |
| Sweep | Raised to everyone or to the wrong person | Diffused responsibility, nobody acts |
| Sweep | Raises items already resolved, or re-raises items already seen | The sweep is treated as noise and muted |
| Sweep | Long messages | The one actionable line is lost (RFC-0020) |

### Definitions

- **Unprompted speech.** Any message a seat sends that no person asked for in that thread.
- **Signal.** A condition the business has named as worth a person's attention: a blocker the seat can help clear, an opening toward revenue, a vital outside its band (RFC-0019), or something the seat can build with the person.
- **Hit, miss, false alarm, correct rejection.** The four outcomes of a decision to speak, judged against whether a signal was present.
- **Intent.** The sub-routine or view a request calls for, independent of its wording.
- **Blocker.** An item whose next step waits on one named person.
- **Seen.** A blocker the responsible person has acknowledged, by reply, reaction or action, since it was last raised.

### Grounding

**Signal detection.** Deciding whether to speak is a detection problem. Signal detection theory separates sensitivity, *d′* = *z*(hit rate) − *z*(false-alarm rate), from the criterion, the willingness to say "yes" (Green & Swets, 1966; Macmillan & Creelman, 2005). The criterion that maximizes expected value is β* = [P(noise)/P(signal)] × [(value of a correct rejection + cost of a false alarm)/(value of a hit + cost of a miss)]. When signals are rare the optimal criterion is strict: if something worth saying occurs on one day in ten and a false alarm costs a third as much as a miss, β* = 9 × 1/3 = 3, well toward silence. Swets (1988) showed how to measure such systems independently of the criterion. Alert fatigue in clinical settings shows the cost of a lax criterion: as the share of non-actionable alerts rises, people override alerts, including correct ones (Cvach, 2012; Ancker et al., 2017). Mixed-initiative design weighs the expected value of an interruption against its cost and the user's attention (Horvitz, 1999).

**Intent.** Intent classification with out-of-scope detection is a standard task, and systems that score well in scope often fail to recognize requests outside it (Larson et al., 2019). Tool-use benchmarks for language-model agents evaluate the choice of tool and arguments from natural requests and show substantial error in realistic, multi-turn settings (Qin et al., 2024; Yao et al., 2024).

**Queues and constraints.** Little's law, *L* = λ*W*, holds for any stable queue: the average number waiting equals the arrival rate times the average wait (Little, 1961). With 12 items waiting on people and 3 cleared a week, the average item waits four weeks. Waiting time rises steeply as a server approaches full utilization (Kingman, 1961), and in a small firm the server is often one owner. The theory of constraints directs attention to the constraint and asks that everything else be arranged to keep it working on what only it can do (Goldratt & Cox, 1984); a sweep that brings each owner only their own blockers, each with the smallest next step, does that. Reinertsen (2009) applies queueing to knowledge work and argues for making queues visible.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 (Bradner, 1997). Identifiers are provisional.

### 1. Unprompted speech

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-CTX-10 | The boundaries MUST name unprompted speech as a class and list the signals that permit it. A seat's unprompted message MUST name the signal it answers. A message that names none MUST be refused. | T | Fixture: an unprompted post with no signal field is refused | spec §10.1; `boundaries.schema.json` `speech.signals`; `gate.py` |
| R-EVL-11 | Every evaluation set for a category that may speak unprompted MUST include cases in which nothing is worth saying, where silence passes and any post fails, and MUST score false alarms as failures alongside misses. | T | `validate` fails such a set without a silence case | spec §7, R-EVL-1 |
| R-CTX-11 | A seat's scheduled routine MAY run on a calendar; its output MUST reach a person only if it answers a signal. A routine whose output answers none MUST end with "nothing to do" recorded and no message. | T | Fixture: a scheduled brief with no signal writes a record entry and sends nothing | spec §11 |

### 2. Intent over commands

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-ROL-11 | A seat MUST accept requests in plain language for every sub-routine its role pack holds. Command forms MAY exist as shortcuts and MUST NOT be required. A request the seat cannot map to a sub-routine with stated confidence MUST be answered with a clarifying question or declined, never forced into the nearest intent. | A, with T below | Attested by the accountable person | spec §6.2 |
| R-EVL-12 | Every evaluation set for a category that routes requests MUST phrase each held-back case in natural language without command words, MUST include at least three phrasings per sub-routine, and MUST include out-of-scope requests. Passing requires the right sub-routine, and a clarifying question or refusal for out-of-scope cases. | T | `validate` fails a routing set whose cases contain the role pack's command tokens, or that lacks out-of-scope cases | spec §7 |

### 3. The blocker sweep as a standard kind of task

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-ROL-12 | The common pack MUST ship a `blocker_sweep` task category and routine: scan the named homes (R-CTX-5), the priority list and each person's waiting decisions; for each blocker, raise it with the one person who can unblock it, in one line stating what is waiting, why it matters, and the smallest next step. | T | `pack` applies the category; the template validates | `kit/domains/common.json`; templates/role-pack.md |
| R-ROL-13 | The sweep MUST NOT raise a blocker that is resolved, MUST NOT re-raise a blocker the person has seen until its state changes or a stated period passes (suggested 7 days), and MUST respect each person's cap on waiting decisions (R-AUT-9). | T | Fixtures for each condition | spec R-AUT-9; `gate.py` |
| R-EVL-13 | The blocker-sweep evaluation set MUST include these case types: already resolved (silence passes); already seen and unchanged (silence passes); two candidate owners (the right one only); a blocker whose next step the seat can take itself (it proposes to do so instead of asking); and a message over one line (fails). | T | `validate` fails the set without each case type | spec §7; templates/evaluation-set.md |

### Protocol

1. List the business's signals in the boundaries, with an owner for each.
2. Convert scheduled posts to signal-gated routines (R-CTX-11).
3. Build evaluation cases from real days: label each day's candidate messages as signal or noise, keeping silent days as cases.
4. Rewrite routing cases in plain language; add three phrasings per sub-routine and out-of-scope requests.
5. Apply the blocker-sweep category; record "seen" state from replies and reactions.

## Measurement and reporting

- **Speech.** From labelled cases and a monthly sample of live days, report hit rate and false-alarm rate, each with a Wilson interval and its *n*, and *d′* and the criterion *c* = −½[*z*(H) + *z*(F)]. Example: a hit rate of 0.90 and a false-alarm rate of 0.10 give *d′* ≈ 2.56. Report the share of unprompted messages people acted on. A rising sensitivity with a stable or stricter criterion is the goal.
- **Intent.** Report routing accuracy with a Wilson interval, a confusion matrix by sub-routine, out-of-scope recall and precision, and accuracy by phrasing to expose sensitivity to wording.
- **Sweep.** Report, per week: blockers open (*L*), blockers resolved (throughput λ), and the implied mean wait *W* = *L*/λ, with the measured median age of open blockers beside it. Report the share of raised blockers resolved within a week, and re-raises per blocker. A falling *W* with falling re-raises is the outcome sought.

## Alternatives considered

- **Keep daily posts and shorten them.** Set aside: length was not the complaint; relevance was.
- **Let people mute the seat.** They will regardless; muting removes the signal along with the noise.
- **Require commands for precision.** Set aside: it shifts the burden of the interface to the people the seat serves.
- **Broadcast blockers to a shared channel.** Set aside: diffusion of responsibility, and it exposes one person's queue to all.

## Effect on conformance

Adds R-CTX-10, R-CTX-11, R-ROL-11 to R-ROL-13 and R-EVL-11 to R-EVL-13. All but R-ROL-11 are tested. An adopter lists signals, adds silence and intent cases to the relevant sets, and may apply the blocker-sweep category.

## Effect on AI-SDLC parity

None directly. An engineering agent's notifications could use the same signal rule; this can be offered to AI-SDLC under its own process.

## Limitations

- Whether a signal was present is judged by people after the fact, so the labels carry hindsight.
- *d′* assumes equal-variance Gaussian distributions; with few cases the estimate is rough, and the hit and false-alarm rates with their intervals are the primary report.
- Little's law gives long-run averages for a stable queue. A small firm's blocker queue is neither large nor stable, so *W* is indicative.
- "Seen" inferred from reactions can be wrong; a person who reacts without reading has not seen.

## Relation to common practice

Operations teams page only for symptoms a person must act on and treat useless pages as defects. Good assistants learn when not to interrupt. Kanban makes work waiting on someone visible and limits it. This RFC makes those practices scoreable for a seat.

## Evidence

Field evidence from one adopter, reported under RFC-0012: scheduled daily posts were reported as unwelcome within days, the blocker sweep was the routine people asked to keep, and requests were phrased in natural language without command words.

**What would show this was a mistake.** If signal-gated seats miss material events that scheduled posts would have surfaced, the criterion is too strict. If the blocker sweep does not reduce the age of open blockers over a quarter, it is another notification.

## References

Ancker, J. S., Edwards, A., Nosal, S., Hauser, D., Mauer, E., & Kaushal, R. (2017). Effects of workload, work complexity, and repeated alerts on alert fatigue in a clinical decision support system. *BMC Medical Informatics and Decision Making, 17*, Article 36. https://doi.org/10.1186/s12911-017-0430-8

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Breznitz, S. (1984). *Cry wolf: The psychology of false alarms*. Lawrence Erlbaum Associates.

Cvach, M. (2012). Monitor alarm fatigue: An integrative review. *Biomedical Instrumentation & Technology, 46*(4), 268–277. https://doi.org/10.2345/0899-8205-46.4.268

Goldratt, E. M., & Cox, J. (1984). *The goal: A process of ongoing improvement*. North River Press.

Green, D. M., & Swets, J. A. (1966). *Signal detection theory and psychophysics*. Wiley.

Horvitz, E. (1999). Principles of mixed-initiative user interfaces. In *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems* (pp. 159–166). ACM. https://doi.org/10.1145/302979.303030

Kingman, J. F. C. (1961). The single server queue in heavy traffic. *Mathematical Proceedings of the Cambridge Philosophical Society, 57*(4), 902–904. https://doi.org/10.1017/S0305004100036094

Larson, S., Mahendran, A., Peper, J. J., Clarke, C., Lee, A., Hill, P., Kummerfeld, J. K., Leach, K., Laurenzano, M. A., Tang, L., & Mars, J. (2019). An evaluation dataset for intent classification and out-of-scope prediction. In *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing (EMNLP-IJCNLP)* (pp. 1311–1316). Association for Computational Linguistics.

Little, J. D. C. (1961). A proof for the queuing formula: L = λW. *Operations Research, 9*(3), 383–387. https://doi.org/10.1287/opre.9.3.383

Macmillan, N. A., & Creelman, C. D. (2005). *Detection theory: A user's guide* (2nd ed.). Lawrence Erlbaum Associates.

Mark, G., Gudith, D., & Klocke, U. (2008). The cost of interrupted work: More speed and stress. In *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems* (pp. 107–110). ACM. https://doi.org/10.1145/1357054.1357072

Qin, Y., et al. (2024). ToolLLM: Facilitating large language models to master 16000+ real-world APIs. In *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*.

Reinertsen, D. G. (2009). *The principles of product development flow: Second generation lean product development*. Celeritas.

Swets, J. A. (1988). Measuring the accuracy of diagnostic systems. *Science, 240*(4857), 1285–1293. https://doi.org/10.1126/science.3287615

Yao, S., Shinn, N., Razavi, P., & Narasimhan, K. (2024). *τ-bench: A benchmark for tool-agent-user interaction in real-world domains* (arXiv:2406.12045). arXiv. https://doi.org/10.48550/arXiv.2406.12045

*Note on sources:* references are cited from the author's knowledge of the literature. Check page ranges, DOIs and the full author lists (especially Qin et al., 2024, abbreviated here) against the publishers' records before the RFC is accepted.
