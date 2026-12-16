# Tribal knowledge

| Status | Version | Date |
|:--|:--|:--|
| Informative guide | 0.8 | 15 December 2026 |

Practical guidance that goes with the specification. The requirements that bind are in [spec/spec.md](../../spec/spec.md).

> Not legal advice. This guide describes good practice in general terms. Duties under employment, privacy and other law differ by country and change. Confirm what applies to you with qualified advisers.

## 1. What it is and why it comes first

Every business runs on knowledge nobody wrote down. Which client needs a call before an invoice. Why the firm stopped taking a certain kind of job. Who at the supplier can fix a late order. What the contract says against what the client believes it says. The reason behind a rule that looks pointless to a newcomer.

This is tribal knowledge, a form of tacit knowledge (Polanyi, 1966; see [references](../references.md)): held by people, passed on by working beside them, and lost when they leave. It is what an agent lacks on its first day. An agent given the documents and denied the tribal knowledge will do the documented thing in situations where experienced people know better.

The framework treats tribal knowledge as an asset with named holders. Capturing it is the main work of the pathway's early stages (see [pathway.md](pathway.md)), and it supplies the material for role packs and evaluation sets.

## 2. Kinds

| Kind | Example | Where it goes once captured |
|---|---|---|
| How the work is done in practice | The steps people take that the procedure leaves out | Playbooks |
| Judgment | What makes a proposal feel wrong to an experienced reader | Standards in evaluation sets; guidance in role packs |
| Reasons | Why a rule, a price or a refusal exists | The decision record, attached to the rule |
| Relationships | Who decides at a client, who to call, what they care about | Client and contact records, with their data class (the business keeps classes in its own files; see [security-and-privacy.md](security-and-privacy.md)) |
| History | What was tried, what failed, and what it cost | The decision record and the company memory |
| Exceptions | The cases where the usual way is wrong | Boundary cases in evaluation sets; coverage boundaries |
| Warnings | What must never be done, and what happened the time it was | Must-never-fail cases; absolute checkpoints |

## 3. Register and capture practice

1. A business should keep a register of critical knowledge: for each function, the knowledge the work depends on, which role holds it, how many people can vouch for it, and whether it is written down. The kit does not provide this register. Its `quality` command lists roles held by one person or none, which is a related but different measure.
2. Knowledge the business could not operate without, and that fewer than two people can vouch for, should be flagged against the role and should have a capture plan with a date. The register describes the business's exposure and is used to plan capture.
3. Captured tribal knowledge should record its holder as the source, the date, and a confidence. It enters the company memory as proposed, and becomes settled when the holder or the function owner approves the written version.
4. The written version should be checked with the holder. People know more than they can say on the first attempt, and a transcript is a draft.
5. A rule in the company memory should carry its reason. A rule whose reason nobody can state should be reviewed before an agent is asked to enforce it or permitted to ignore it.
6. When agents and people disagree and the person turns out to be right, the reason should be captured. These moments are where tribal knowledge shows itself.

## 4. How it is captured

Several methods usually work better than one.

- **Edits as evidence.** Every change a person makes to an agent's draft is a piece of knowledge. Ask why, briefly, at the moment of the edit.
- **Working alongside.** An agent at Observer level produces output in its own workspace for comparison with the person's work ([specification](../../spec/spec.md) §8.1). Where its zones allow it to read the work, it can bring questions about what it could not have predicted, stating the purpose, the question, a recommendation and a default ([specification](../../spec/spec.md) R-LRN-1).
- **The last twenty.** Go through a person's last twenty real cases with them and ask what they noticed in each.
- **Stories.** Ask for the time it went badly. People recall warnings as stories, and the story carries the conditions under which the warning applies.
- **Changes to rules and rankings.** Every change to a ranking or a limit should carry a reason (the kit's `set` and `put` commands record who and why). Reasons that recur are unwritten rules.
- **Handoffs.** What the receiver always has to ask the sender is knowledge missing from the handoff contract.
- **Arrivals and departures.** A new hire's questions show what is unwritten. A departure is the last chance to capture it, and capture that starts only then is late.

## 5. The people who hold it

1. Capturing someone's knowledge should be done with them and with their informed agreement ([specification](../../spec/spec.md) R-PPL-5). They should be told beforehand what it will be used for, including that agents will work from it, and should be able to see, correct and add to what was recorded.
2. The contribution should be credited to its holder in the company memory ([specification](../../spec/spec.md) R-PPL-5). With the person's agreement it may also be recognized in their favour. The record may not be used to rate, rank or pay a person ([specification](../../spec/spec.md) R-PPL-3). How captured know-how is owned and kept confidential is a matter of employment contract and law, and should be settled, with advice and with staff or their representatives, before capture starts. Capture may involve personal data about the people involved.
3. A business should not treat captured knowledge as grounds for removing the person who gave it ([specification](../../spec/spec.md) R-PPL-3 limits the record's use in a dismissal to a specific incident or a legal requirement). People who see captured knowledge used against a colleague are likely to stop sharing it.
4. Some knowledge is personal, or concerns other people. Privacy classes apply (see [security-and-privacy.md](security-and-privacy.md)), and holders may decline to record things about individuals.

## 6. Keeping it alive

1. Captured knowledge goes stale. Each entry should have an owner and a review date, and should be re-confirmed when the conditions it describes change.
2. Knowledge that only one person can confirm remains a risk even when written. The register should show how many people can vouch for each critical entry.
3. Judgment at the edge ([specification](../../spec/spec.md) §8) depends on people who still know why, and who go on learning what has not been written yet.

## 7. Measures

These are suggestions. The kit does not compute them, and the business keeps the figures itself.

| Measure | Counter-measure |
|---|---|
| Share of critical knowledge that is written and approved | Share re-confirmed in the last year |
| Critical entries fewer than two people can vouch for | Time experienced staff spend on capture |
| Reasons recorded for rules and rule changes | Agent errors traced to missing context |
