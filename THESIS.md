# Thesis

| Status | Version | Date |
|:--|:--|:--|
| Hypothesis | 0.8 | 15 December 2026 |

A hypothesis about where business is going, stated so that it can be tested.

## A company is already a model

A partner reads a proposal and winces. Ask what is wrong with it and the answer covers a fraction of what they know. In most businesses that wince is the whole quality system for sales, for finance, for client work, and it has never been written down.

Strip a company down and what remains is a way of deciding.[^essay] A client asks for something, a competitor moves, the bank balance dips, and out the other side come proposals, prices, invoices and the occasional polite refusal. What makes the firm itself lives in between. Two accounting practices with the same software and the same qualifications are different companies because they decide differently, and their clients can tell.

Polanyi's (1966) line was that we know more than we can tell, and anyone who has run a business can confirm it.

For as long as people did the work, this was tolerable. The knowing and the doing happened in the same head, so nobody had to explain the wince. The person who felt it was the person holding the pen.

## What becomes scarce

I expect that arrangement to end, and the reason is mundane. Most owners carry a list of roles the business needs and has never filled: someone to chase the invoice at 45 days, someone to follow up every quote, someone to read the contract before it renews. I expect agents to take that list first, then the routine share of the roles already filled. Machine intelligence is getting cheap the way electricity got cheap, and I expect a business to decline it about as often as a mill declined the grid. Most firms will adopt agents to lower cost. This framework assumes so and says so plainly, because the people inside these firms already know.

When something becomes abundant, value tends to move to whatever it cannot supply. Once the doing is cheap, what costs money is knowing whether the work is right, and whether it should have gone out at all. The practical question, for anyone running a company, is where judgment goes once the doing is handed off.

It moves to the edge of what the business has already settled. The request for something we have never sold. The refund that sets a precedent. The discount that wins the deal and teaches the market our price is soft. The email that cannot be unsent. Somebody has to answer for each of these, and that somebody has a name. A firm can absorb only as much surprise as it has responses of its own (Ashby, 1956), and the responses are people. Markets will keep producing situations no playbook anticipated.

The line between routine and edge will not hold still. The length of task an agent can finish unaided has been growing quickly, and some of what counts as judgment today will be routine in two years. What does not move is who answers. A client, a regulator, an insurer and a court each want a person who can be asked why, and who carries the consequence. So the durable form of the claim is that answerability moves to the edge, and stays with people, whatever happens to the judgment itself.

## The engineering precedent

Software teams arrived here first. Where agents write much of the code, the engineer's day turns towards saying precisely what is wanted and establishing whether what came back is right. Tests, review and evaluation suites became the job. [AI-SDLC](https://github.com/ai-sdlc-framework/ai-sdlc) sets that discipline out for software delivery, in working detail and in daily use on its own development. It rests on something engineering has spent decades on: making "correct" checkable.

Sales has no test suite. Finance, marketing, client delivery and operations mostly lack one too. Quality in those functions is still the wince. So the question for the rest of the company is how the wince gets written down, case by case, by the people who own it, in a form an agent can be held to. Twenty real proposals, marked good or bad by the partner, with the reason beside each. A standard a newcomer could apply. A check run by something other than the agent that did the work. That is an evaluation. Cases are how tacit knowledge gets written down: through examples, where rules would miss it.

Building them does a second job that may be worth more than the first. It gets the firm's tribal knowledge out of a few heads and onto the record. A business whose judgment is legible can be inspected, improved, valued and handed on, as anyone who has tried to sell a firm that lived in its founder's head will tell you.

## Two frames

A software framework sees the code, the pipeline and the gate. The bank balance, the client who was promised Thursday, the two people who are overloaded and the regulator's deadline sit outside its frame, by design. A draft proposal in that project, which I wrote (RFC-0029, non-normative), places an executive layer above its product, design and engineering triad and defers specifying it. A business framework sees all of that and has no way of knowing whether the thing is ready to ship.

AI-BDLC is written to work alongside AI-SDLC, as one independent candidate for that layer. Its ladder of autonomy is modelled on AI-SDLC's, and it is the one every trade already uses to license an apprentice: watch first, then draft, then act with review, then act alone inside limits, each step earned on counted work and signed by someone who answers for it. Each keeps its own record, and the business record can be exported in the other's audit format. Their vetoes stay deliberately separate. The business may not buy a deadline with a quality gate, and it does not fund engineering past what the business can carry. Where they pull against each other, a named person decides with both records open. A body holds its posture through muscles that pull against each other, and a company can be built the same way. See [spec/ai-sdlc-bridge.md](spec/ai-sdlc-bridge.md).

## The argument in brief

Cost drives adoption, and a framework that avoids saying so loses the trust of the people it describes. As agents take the unfilled and the routine, judgment moves to the edge: the new case, the irreversible act, the trade between values, the accountability. So every function needs evaluations, built from real cases, with a written standard and a scorer separate from the agent being scored ([specification §7](spec/spec.md)). An evaluation is only as good as the standard behind it, which is what the Compass is for. And autonomy is earned in one kind of task at a time and lost at once when the evidence turns ([specification §8](spec/spec.md)). In practice I expect a few high-volume kinds of task to gather the thirty held-back cases an agent needs before it acts alone, and the rest to stay at draft and approve. What the business aims that effort at, across a year, is a separate question with its own short document ([direction](spec/direction.md)).

## What would show the thesis is wrong

Each of these is dated, so that it can be lost.

- By the end of 2028, businesses with no evaluations convert agent use into operating profit as reliably as businesses that have them.
- By the end of 2027, in the firms that publish their records, agreement between an agent and its evaluation set does not predict later complaints, reversals and lost clients.
- By the end of 2027, the upkeep of evaluations costs more than the errors they prevent in most of the small and mid-sized businesses that report it.
- The share of work a person answers for settles near nothing. I expect it to stay above a floor set by the cost of an error. If it falls below five percent of client-facing work by the end of 2028 with no loss of client trust, the claim that answerability stays at the edge is wrong.
- By the end of 2028, businesses running a business framework and an engineering framework together do no better than those running either alone.
- By the end of 2028, no insurer, lender or regulator in Canada or the United States asks a business for per-task evaluations or named approval of agent work. That would mean the outside world does not price what this framework produces.

The studies that would test these points are listed in [docs/research-agenda.md](docs/research-agenda.md).

## On people

An earlier essay of mine put this more starkly: that AI replaces the middle of a company, and that what is left might be a handful of people steering a model. I still think the compression is real. I no longer think the head count is the interesting number. What matters is where people stand once the routine has moved, and whether they got there with their judgment, their standing and their trust in the firm intact. A company can reach the same destination by hollowing itself out or by moving its people to the edge on purpose, and the two firms will not be worth the same.

I expect many of the roles agents take first to be roles nobody holds: the hire a firm could not afford, the six hours a week nobody was ever recruited for. That is not the whole of it. The routine work agents take from filled roles is the work people at the start of a career used to learn on, and firms are already hiring fewer of them. The framework is rails for those agents, and for agents working beside people. Its aim is that people come out of the change stronger: the owner, and the person in each role, holding the judgment nobody else can supply. This version cannot promise that, and the research agenda sets out to test it.

So a business adopting the framework says in advance how it will treat the roles that change, and keeps what the record shows about individuals away from any decision about them. It also owes an apprenticeship. The ladder that licenses an agent is the same ladder that used to train a person, and a firm that hands the bottom rungs to agents has to build another way up: junior people scoring cases beside the person who owns the standard, shadowing decisions at the edge, and taking them over with review. The measure is simple. Each year, some people who did not hold judgment work now do. A named person attests to each of these in the record, and answers for it ([spec/spec.md](spec/spec.md) §12).

## The open question

If a company's way of deciding can be written down well enough for agents to carry it, it can be copied, sold and inherited. Coase (1937) asked why firms exist, and answered that organizing work inside one was cheaper than buying it outside. That arithmetic is being redone. Where does a firm end once its judgment is portable, and who owns what it knows?

[^essay]: Kline, A. (2026, March 10). The company is the model. *The Boundary Layer*. https://alexanderkline.substack.com/p/the-company-is-the-model. This thesis extends that essay, and revises it on the place of people.

Full references are in [docs/references.md](docs/references.md).
