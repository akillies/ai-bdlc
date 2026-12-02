# The human interface: pace, attention and review

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. The problem

Informative. Agents work faster than people can read. A business that hands routine work to agents does not run short of output. It runs short of attention. The limiting resource becomes the number of good decisions a person can make in a day, and a framework that floods its people with approvals has moved the bottleneck and worn it out.

This section treats human attention as the scarcest thing the business has. It is a matter of human-centred design: the system is fitted to the person, and its pace at the points where people decide is a human pace.

## 2. The stream

1. Everything the business does and decides flows through one stream: events, asks, results, changes in the vital signs (see [operating-rhythm.md](operating-rhythm.md)).
2. Each person MUST be able to tap into the stream at the level they choose: nothing, a daily brief, decisions only, one function, one client, or everything.
3. A person SHOULD be able to tap in through their own agent. A personal agent holds its person's context, preferences and calendar, and is the natural place to filter, order and present what the company brings to them. It acts for its person, as a seat in the role map with that person's permissions and no more (see [scale.md](scale.md) §2).
4. The connections a personal agent uses to read the stream and return decisions MUST be the same governed connections every seat uses, with the same data classes. There is one door.
5. A decision returned through a personal agent MUST be recorded as the person's decision, and the agent MUST NOT decide in the person's place unless that kind of decision has been delegated under [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md).

## 3. Protecting attention

1. Every person SHOULD have an attention budget: a daily limit on decisions requested of them, set with them, visible to them and adjustable by them.
2. Decisions MUST be sorted before they reach a person:

| Class | Treatment |
|---|---|
| Needs you now | A vital sign out of band, or a commitment at risk. Interrupts |
| Needs you today | Held for the brief or a set decision time |
| Needs someone, not necessarily you | Routed to whoever holds the decision in the role map |
| Does not need a person | Handled under silent consent or existing guidance, and reported |

3. Decisions SHOULD be batched by kind, so a person makes ten similar calls in one sitting and not ten separate interruptions.
4. Each decision MUST arrive ready to make: the question, the options, the recommendation and the evidence on one screen, answerable in one action (see [operating-rhythm.md](operating-rhythm.md) §4).
5. The system SHOULD watch for signs of fatigue: approvals that get faster, edits that stop, disclosed test items that are missed (see [people.md](people.md) §4). When it sees them it MUST slow the flow to that person. It MUST NOT treat fast approval as evidence that work is good.
6. Protected time MUST be respected. Outside declared hours, only the first class above may interrupt.
7. The count of decisions asked of each person, and how it changes over time, MUST be visible to that person and to the operating-model owner. A rising count is a defect in the framework's setup.

## 4. Pace

Informative.

1. Machine pace and human pace are different, and the boundary between them should be deliberate. Agents may prepare overnight what a person will decide in the morning. They should not expect the person to keep up in real time.
2. More output is not more value. Work produced faster than the business can review, sell, deliver or absorb is inventory. The priority list ranks by contribution for this reason, and the capacity input includes people's capacity to decide.
3. A person's own agent can carry a skill for this: summarising at the length the person wants, holding low-value items back, saying what can safely be ignored, and stating plainly when the person is being asked for more than a day allows.
4. People need room to think about what nobody asked them. The framework should return time to its people, and a business should check that it has.

## 5. Generative display

A working name for a generative interface for review: the display is composed for the question asked.

Text is a poor medium for reviewing a business. A person deciding on runway, pipeline or workload needs to see it.

1. An implementation at conformance Level 3 or above SHOULD provide a generative display: a person asks a question in their own words, and a view is composed for that question from the business's data.
2. A view is composed from a small set of plain parts (for example a figure, a table, a chart, a timeline, a flow, a map, a list of decisions). The agent chooses and arranges the parts. It does not draw freehand.
3. Every value shown MUST carry where it came from and when, and MUST be traceable to the record. A view MUST NOT show a figure the record does not support.
4. Views read. They do not act. Any change a person makes from a view goes through the same checkpoints as any other action and is recorded under their name.
5. A view SHOULD be disposable and reshapeable: the person can ask for it another way, narrow it, compare it, and discard it. The business's memory is the record, and the view is a way of looking at it.
6. Scenario questions ("what if we take two more retainers?") SHOULD be answerable as views, with each projected path stating its assumptions. Projections MUST be marked as projections.
7. Views MUST respect privacy classes for the person asking.
8. Views SHOULD be accessible: readable by assistive technology and available in a text form.

Informative. The generative display is offered here as a method, independent of any product. Its parts are deliberately few, so that different tools can render the same view and a business is not tied to one.

## 6. Measures

| Measure | Counter-measure |
|---|---|
| Decisions asked per person per day | Decisions made late or by default |
| Time from ask to answer | Reversals of fast decisions |
| Share of decisions handled by guidance without a person | Errors traced to guidance that should have been questioned |
| Hours returned to people | What those hours were spent on |
