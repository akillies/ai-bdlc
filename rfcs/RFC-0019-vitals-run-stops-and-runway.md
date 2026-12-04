# RFC-0019: Vitals, run-level stops, and a runway link to the metabolism

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §3, §11, R-MET-1; spec/direction.md §5, §10, §12, R-DIR-17; kit/schemas/signals.schema.json; kit/core/gate.py, metering.py, stop.py, checks.py, adoption.py; conformance/requirements.json; templates/
- **Answers:** issue #5
- **Extends:** RFC-0002 (figures from systems of record), RFC-0008 (conformance depth)
- **Note:** Since this draft was written, version 0.7 landed part of section 2 as R-MET-4: the gate stops a seat that repeats one request too often in an hour or would pass its budget for the day, and only a person resumes it. The step cap per run and the rest of this RFC remain proposals. Identifiers here were renumbered to follow 0.7.

## Problem

§11 says work starts for one of three reasons, one of which is "a vital sign leaving its safe band", and that "a cheap check runs before any costly work". The direction layer already has signals with a source, a band and a stale period (R-DIR-17, `signals.schema.json`). A live adopter, a small owner-led firm before its first revenue, built the first piece of its operating layer as exactly such a check: code with no model call that reads credits, daily spend, budget lines, runway and infrastructure cost, and raises an alarm. Writing it showed that the specification governs the reading and leaves the check itself ungoverned.

**Example.** The owner set the runway band at under three months. Nothing records that the owner set it, or when. The alarm carries money figures, and the channel it was first pointed at was wider than the data class allowed, so the check would have leaked what it guarded. The check has no model, so the held-back judgment cases of §7 do not fit it, and nothing says how it is tested instead. If the spend meter stops reporting, a check that compares readings with bands stays quiet indefinitely. Inside a run, R-MET-1 caps tokens per run and per week, but a seat that repeats one tool call in a loop spends its whole run budget before any person sees it. And although survive mode exists (direction §5) and the metabolism is specified (direction §10), nothing connects a short runway to what seats work on or how often costly routines run.

### Failure modes

**Table 1.** How an unguarded vital fails

| Failure | Mechanism | Consequence | Covered today |
|---|---|---|---|
| Unowned band | A band is typed in with no owner or date | Nobody is answerable when the band is wrong; it drifts by edit | No |
| Leaking alarm | The alarm reaches an audience wider than the data class of the figures it carries | The guard discloses restricted data (R-CTX-4 governs actions, not alarms) | No |
| Missed crossing | A coding or unit error means a reading outside the band raises nothing | The one failure that matters for a guard, silent by construction | No test |
| Silent source | The reading source stops; the last value stays inside the band | Indefinite false reassurance | Partly: R-DIR-17 flags a silent signal, but nothing tests that the flag fires |
| Alarm flood | Bands set too tight, or flapping around a threshold | People stop reading alarms (alarm fatigue) | No |
| Runaway run | A seat repeats an action or loops within one run | Budget spent with no outcome before any review | Partly: per-run budget only |
| Tunnelling under scarcity | Survival pressure is allowed to reorder everything | Obligations and boundaries yield to cash-seeking | No |
| Indifference to scarcity | A short runway changes nothing in what seats do | The organization burns its last months at its usual pace | No |

### Definitions

- **Vital.** A signal (direction §12) whose band crossing starts or stops work. Every vital is a signal; not every signal is a vital.
- **Band.** The closed interval [low, high] of readings considered safe. Either bound may be absent.
- **Band owner.** The listed person who set the band, with the date and reason, recorded.
- **Alarm audience.** The set of people and channels an alarm may reach, stated as the most restricted data class of the figures it carries (R-CTX-4).
- **Stale-after period.** The longest interval between readings before the vital itself is flagged as silent.
- **Watcher.** Code that reads vitals and raises alarms, with no model call and no action on the business. A watcher is distinct from a seat: it has no level, no catalogue and no judgment.
- **Run.** One invocation of a seat from trigger to completion, with a step count and token count.
- **Repeat action.** The same action name with arguments that are identical after canonicalization (sorted keys, whitespace removed).

### Grounding

The arrangement is a homeostat. Cannon (1932) named the maintenance of internal variables within bounds as the defining property of a living system, and Ashby (1956) formalized the regulator: a controller can only hold an essential variable in bounds if it can sense that variable and has enough distinct responses to the disturbances it faces (the law of requisite variety). Beer's viable system model places this function in System 3* (audit) and the algedonic channel, an alarm path that bypasses ordinary reporting when a vital leaves its range (Beer, 1972, 1979). The watcher is the algedonic channel. A regulator whose sensor has failed is open loop, which is why staleness is a first-class failure here: in control terms, a lost measurement is a lost feedback path (Åström & Murray, 2008).

The test regime borrows from statistical process control and reliability practice. Shewhart (1931) separated common-cause from special-cause variation, and Page (1954) introduced cumulative-sum detection for small sustained shifts that a fixed threshold misses. Site reliability practice alerts on symptoms a person must act on and treats every page that needs no action as a defect (Beyer et al., 2016). Circuit breakers and bulkheads stop a failing component from exhausting shared resources (Nygard, 2018); the run-level stops below are a circuit breaker on a seat.

Runway is a survival quantity. The time until cash is exhausted at the present rate is a deterministic projection of a stochastic process, and the probability of surviving past a horizon is properly estimated with survival methods that handle censoring (Kaplan & Meier, 1958; Cox, 1972). Organizations under resource pressure change what they attend to: below an aspiration or survival point, attention shifts toward the survival threshold (March & Shapira, 1992; Cyert & March, 1963). Scarcity also narrows attention onto the scarce quantity at the expense of everything else, which is costly when obligations sit outside the tunnel (Mullainathan & Shafir, 2013). The runway link below is designed to take the first effect and bound the second.

## Proposal

The key words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 (Bradner, 1997). Identifiers are provisional and are fixed on acceptance.

### 1. A vitals register

A signal in `signals.json` becomes a vital when it carries `"vital": true`. A vital adds these fields to those R-DIR-17 already requires: `band_owner`, `band_set_on`, `band_reason`, `audience` (a data class from the boundaries), `stale_after_days` (already in the schema, required for a vital), `on_cross` (what the crossing starts or stops: a routine, a mode, or an alarm only), and `test` (the replay fixture that exercises it).

**Table 2.** Requirements for vitals

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-MET-5 | A vital MUST name a band owner who is a listed person, the date the band was set and a reason. A change to a band MUST be a recorded change by a listed person (R-RES-2). | T | `validate` refuses a vital with no `band_owner`, `band_set_on` or `band_reason`; a band edit without a record entry is reported | spec §11; `signals.schema.json`; `checks.py` |
| R-MET-6 | A vital MUST name the data class of its alarm audience. An alarm MUST NOT be delivered to a person or channel not permitted for that class. | T | Fixture: an alarm whose audience class is `money` addressed to a channel that admits non-members is refused | spec §11, R-CTX-4; `gate.py` |
| R-MET-7 | A vital MUST state a stale-after period. A vital with no reading inside that period MUST raise an alarm of its own, to the same audience. | T | Replay with the source withheld for longer than `stale_after_days` must produce a silent-vital alarm | direction R-DIR-17; `checks.py` |
| R-MET-8 | A watcher MUST make no model call and take no action on the business beyond raising an alarm or starting a named routine through the gate. A watcher MUST be tested by a fixed-rule replay that places at least one reading on each side of every bound and one stale gap. A missed crossing and a missed stale gap are each must-never-fail. | T | `conformance` runs each vital's replay fixture and fails on any missed crossing or stale gap | spec §7 (exempted from held-back cases), §11; `conformance/` |
| R-MET-9 | A watcher SHOULD complete a shadow period (suggested 14 days) before its alarms reach people, during which alarms are counted and each is labelled actionable or not by the band owner. | A | Attested by the band owner, with the counts recorded | spec §11 |

### 2. Run-level stops

R-MET-1 bounds tokens per run and per week. These add the controls that catch a loop before a budget is spent.

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-MET-10 | Each seat MUST have a step cap per run (suggested 50 tool calls) and the gate MUST end a run that reaches it. | T | Fixture: the 51st call in one run is refused and the run is ended | spec §11; `seat.schema.json` `limits.steps_per_run`; `gate.py` |
| R-MET-11 | The gate MUST end a run in which the same action with the same canonical arguments is requested a stated number of times (suggested three). | T | Fixture: three identical requests end the run; three requests differing in one argument do not | `gate.py` |
| R-MET-12 | Each seat MUST have a daily budget. The gate MUST alert the seat's accountable person at a stated share of it (suggested 80 percent) and MUST stop the seat at 100 percent. | T | Fixture: spend crossing 80 percent writes an alert entry; spend reaching 100 percent sets `stopped` | `seat.schema.json` `limits.spend_per_day`; `gate.py`, `stop.py` |
| R-MET-13 | Every stop under R-MET-10 to R-MET-12 MUST be written to the record with its reason, the run, the step count and the spend. A seat stopped this way MUST stay stopped until a listed person resumes it (R-AUT-6). | T | Fixture: a stopped seat is refused its next request; `stop --resume` by a seat is refused | spec §9, R-AUT-6; `stop.py`, `record-types.json` |

### 3. The runway link

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-DIR-21 | When the runway vital is outside its band, an implementation MUST multiply the priority of items that bring cash in within the runway by a bounded factor (suggested at most 1.5), and MUST lengthen the cadence of routines whose cost per run exceeds a stated figure (suggested doubling the interval). Both adjustments MUST be shown on the list and in the record with the reading that triggered them. | T | Fixture: runway below band; a cash item gains no more than the bound; a costly routine's next run moves out; both show in `levers` | direction §5, §8, §10; `layers/direction.py` |
| R-DIR-22 | The runway adjustment MUST NOT raise an item above an obligation (R-PRI-2), MUST NOT change what the boundaries permit, and MUST NOT lower a seat's level or loosen a gate. | T | Fixture: a boosted cash item still ranks below a legal obligation; a boosted item still needs the approval its stakes require | spec R-PRI-2, §8.2 |
| R-DIR-23 | The runway SHOULD be reported with the assumption it rests on (the rate of spend used) and, where at least six months of history exist, with a range from at least two spend rates. | A | Attested in the weekly review | direction §4, §5 |

### Protocol

1. **Register.** For each vital, a listed person sets the band, the audience and the stale period, and records the reason. `validate` refuses an incomplete vital.
2. **Fixture.** The implementer writes a replay: a sequence of timestamped readings with at least one reading below each lower bound, one above each upper bound, one on each bound, and one gap longer than the stale period. The expected alarms are listed.
3. **Replay.** `conformance` runs every vital's fixture. Any missed crossing or stale gap fails conformance (R-MET-8).
4. **Shadow.** For the shadow period the watcher writes alarms to the record only. The band owner labels each actionable or not.
5. **Go live.** Alarms reach the declared audience. The record keeps every alarm, its label when given, and every band change.
6. **Run stops.** On any stop the gate writes the entry, sets the seat stopped and tells the accountable person. A person reads the run, records a reason and resumes.
7. **Runway.** When the runway vital crosses its band, the direction layer applies R-DIR-21, records it, and removes it the first review after the vital returns to band.

## Measurement and reporting

- **Detection.** Each replay reports crossings expected, crossings detected, and stale gaps detected. The pass condition is 100 percent on both; this is a deterministic test and needs no interval.
- **False alarms.** Over the shadow period and each later quarter, report alarms raised (n), the number labelled not actionable (k), and the proportion with a 95 percent Wilson interval (Wilson, 1927). A suggested ceiling is an upper bound below 0.5: a vital whose alarms are more often useless than useful SHOULD have its band reviewed. With few alarms the interval is wide, and the review is then a judgment by the band owner, recorded.
- **Time to detect.** For each real crossing, report the time between the first out-of-band reading and the alarm. The bound is the cadence; a longer delay is a defect.
- **Run stops.** Report per seat and per week: runs, stops by reason, tokens spent in stopped runs, and median time from stop to resume. A seat stopped repeatedly for the same reason SHOULD prompt a change to its routine.
- **Runway link.** Report each period in which the link was active, the items it boosted, how many of those brought cash in within the runway, and what costly routines were slowed. Over several episodes this gives the evidence to keep, change or drop the factor (RFC-0001).
- **Runway itself.** Report months of runway as cash after what lenders are owed (direction §5) divided by the trailing net monthly outflow, with the window stated. Where a range is given (R-DIR-23), report it as low and high scenarios. A survival curve (Kaplan & Meier, 1958) is appropriate only with a population of firms, for example in pooled field evidence under RFC-0012.

## Alternatives considered

- **No change.** Leave vitals as signals. Set aside: the four gaps in the example are each a way for the guard to fail silently or leak.
- **Treat the watcher as a seat with a held-back set.** Set aside: a watcher makes no judgment, so a judgment test measures nothing; a fixed-rule replay tests the one property that matters.
- **Let a seat restart itself after a run stop once the cause is cleared.** Set aside: a seat that can lift its own stop has no stop (R-AUT-6, R-AUT-10).
- **Let survival mode reorder everything.** Set aside: it invites tunnelling, and obligations are scheduled ahead of ranked work for a reason (R-PRI-2).
- **Leave the runway link to the weekly review.** Workable at a weekly cadence. Set aside because costly routines may run daily, and a week of unadjusted spend near the floor is the loss the link exists to prevent.

## Effect on conformance

- Adds R-MET-5 to R-MET-13 and R-DIR-21 to R-DIR-23. All but R-MET-9 and R-DIR-23 are tested.
- An existing adopter adds the vital fields to any signal it uses to start or stop work, writes one replay fixture per vital, and adds `steps_per_run` and `spend_per_day` to each seat's limits. `migrate` can add the limit fields with the suggested defaults; band owners and audiences must be supplied by people.
- Adoption level 3 ("a tested stop") gains the run-level stops as part of what a tested stop means.
- A template vitals file ships in `templates/` with the fields above and a sample replay fixture.

## Effect on AI-SDLC parity

AI-SDLC has its own cost governance for engineering runs. The run-level stops here SHOULD be described in the bridge (§6) so that an agent acting in both frameworks meets one step cap and one repeat-action rule, and a stop in one is visible in the other's record. No change to AI-SDLC is required.

## Limitations

- **Bands are judgments.** The register makes a band owned and dated; it does not make it right. A wrong band, owned, is still wrong.
- **Replay covers coded behaviour.** It cannot show that the reading source reports the true value. That remains the attestation under R-MET-3 and the source contract in RFC-0002.
- **The repeat-action rule is evadable** by a loop whose arguments vary trivially. The step cap is the backstop.
- **Runway is a projection.** With lumpy revenue and few months of history its error is large, which is why R-DIR-23 asks for the assumption and a range.
- **The 1.5 bound is a reasoned default** with no field data behind it yet.

## Relation to common practice

Engineering teams already run watchers with tests, on-call alert hygiene and circuit breakers. Finance teams already track runway and cut discretionary spend near a floor. This RFC applies both to an organization in which some of the spenders are agents, and adds the two things that setting needs: the alarm itself is governed by the same data classes as everything else, and survival pressure is bounded below obligations and boundaries.

## Evidence

The adopter's first operating-layer component was this watcher, written in its first week. In writing it the owner made four rulings (band owner, alarm audience, test, staleness) and a first-week rule that agents never loop or spend tokens wantonly; each requirement above follows one of them. No measurement from use yet.

**What would show this was a mistake.** If, across adopters, replay fixtures catch no defects that the existing silent-signal flag would not have caught, R-MET-8 is cost without benefit. If the runway link's boosted items bring in no more cash within the runway than unboosted ones over several episodes, R-DIR-21 should be dropped. If run stops fire mostly on legitimate work, the defaults are too tight.

## References

Ashby, W. R. (1956). *An introduction to cybernetics*. Chapman & Hall.

Åström, K. J., & Murray, R. M. (2008). *Feedback systems: An introduction for scientists and engineers*. Princeton University Press.

Beer, S. (1972). *Brain of the firm: The managerial cybernetics of organization*. Allen Lane.

Beer, S. (1979). *The heart of enterprise*. Wiley.

Beyer, B., Jones, C., Petoff, J., & Murphy, N. R. (Eds.). (2016). *Site reliability engineering: How Google runs production systems*. O'Reilly Media.

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Cannon, W. B. (1932). *The wisdom of the body*. W. W. Norton.

Cox, D. R. (1972). Regression models and life-tables. *Journal of the Royal Statistical Society: Series B (Methodological), 34*(2), 187–220. https://doi.org/10.1111/j.2517-6161.1972.tb00899.x

Cyert, R. M., & March, J. G. (1963). *A behavioral theory of the firm*. Prentice-Hall.

Kaplan, E. L., & Meier, P. (1958). Nonparametric estimation from incomplete observations. *Journal of the American Statistical Association, 53*(282), 457–481. https://doi.org/10.1080/01621459.1958.10501452

March, J. G., & Shapira, Z. (1992). Variable risk preferences and the focus of attention. *Psychological Review, 99*(1), 172–183. https://doi.org/10.1037/0033-295X.99.1.172

Mullainathan, S., & Shafir, E. (2013). *Scarcity: Why having too little means so much*. Times Books.

Nygard, M. T. (2018). *Release it! Design and deploy production-ready software* (2nd ed.). Pragmatic Bookshelf.

Page, E. S. (1954). Continuous inspection schemes. *Biometrika, 41*(1–2), 100–115. https://doi.org/10.1093/biomet/41.1-2.100

Shewhart, W. A. (1931). *Economic control of quality of manufactured product*. Van Nostrand.

Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association, 22*(158), 209–212. https://doi.org/10.1080/01621459.1927.10502953

*Note on sources:* references are cited from the author's knowledge of the literature. Check page ranges, DOIs and editions against the publishers' records before the RFC is accepted.
