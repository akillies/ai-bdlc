# Tribal knowledge

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

> Not legal advice. This section describes good practice in general terms. Duties under employment, privacy and other law differ by country and change. Confirm what applies to you with qualified advisers.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. What it is and why it comes first

Informative. Every business runs on knowledge nobody wrote down. Which client needs a call before an invoice. Why the firm stopped taking a certain kind of job. Who at the supplier can fix a late order. What the contract says against what the client believes it says. The reason behind a rule that looks pointless to a newcomer.

This is tribal knowledge: held by people, passed on by working beside them, and lost when they leave. It is usually the most valuable thing a business knows, and it is exactly what an agent lacks on its first day. An agent given the documents and denied the tribal knowledge will do the documented thing in the situations where everyone experienced knows better.

The framework treats tribal knowledge as a first-class asset with named holders. Capturing it is the main work of the pathway's early stages (see [pathway.md](pathway.md)), and it is the raw material for role packs and evaluation sets.

## 2. Kinds

| Kind | Example | Where it goes once captured |
|---|---|---|
| How the work is done in practice | The steps people take that the procedure leaves out | Playbooks |
| Judgment | What makes a proposal feel wrong to an experienced reader | Standards in evaluation sets; guidance in role packs |
| Reasons | Why a rule, a price or a refusal exists | The decision record, attached to the rule |
| Relationships | Who decides at a client, who to call, what they care about | Client and contact records, with their data class |
| History | What was tried, what failed, and what it cost | The decision record and the company memory |
| Exceptions | The cases where the usual way is wrong | Boundary cases in evaluation sets; coverage boundaries |
| Warnings | What must never be done, and what happened the time it was | Must-never-fail cases; absolute checkpoints |

## 3. Requirements

1. A conforming business MUST keep a register of critical knowledge: for each function, the knowledge the work depends on, which role holds it, how many people can vouch for it, and whether it is written down.
2. Knowledge the business could not operate without, and that fewer than two people can vouch for, MUST be flagged against the role and SHOULD have a capture plan with a date. The register describes the business's exposure. It is not a list of who can be spared.
3. Captured tribal knowledge MUST record its holder as the source, the date, and a confidence. It enters the company memory as proposed, and becomes settled only when the holder or the function owner approves the written version.
4. The written version MUST be checked with the holder. People know more than they can say on the first attempt, and a transcript is a draft.
5. A rule in the company memory SHOULD carry its reason. A rule whose reason nobody can state SHOULD be reviewed before an agent is asked to enforce it or permitted to ignore it.
6. When agents and people disagree and the person turns out to be right, the reason MUST be captured. These moments are where tribal knowledge shows itself.

## 4. How it is captured

Informative. No single method works. A business SHOULD use several.

- **Edits as evidence.** Every change a person makes to an agent's draft is a piece of knowledge. Ask why, briefly, at the moment of the edit.
- **Working alongside.** An agent at Observer level watches the work and asks questions about what it could not have predicted.
- **The last twenty.** Go through a person's last twenty real cases with them and ask what they noticed in each.
- **Stories.** Ask for the time it went badly. People recall warnings as stories, and the story carries the conditions under which the warning applies.
- **Overrides.** Every override of a rule or a ranking carries a reason. Reasons that recur are unwritten rules.
- **Handoffs.** What the receiver always has to ask the sender is knowledge missing from the handoff contract.
- **Arrivals and departures.** A new hire's questions show what is unwritten. A departure is the last chance to capture it, and is far too late to start.

## 5. The people who hold it

1. Capturing someone's knowledge MUST be done with them and with their informed agreement. They MUST be told beforehand what it will be used for, including that agents will work from it, and they MUST be able to see, correct and add to what was recorded.
2. The contribution MUST be credited to its holder in the company memory, and recognised in how the person is assessed and rewarded. Teaching the business what you know is work. How captured know-how is owned and kept confidential is a matter of employment contract and law, and SHOULD be settled, with advice, and with staff or their representatives, before capture starts. Capture also processes personal data about the people involved.
3. A business MUST NOT treat captured knowledge as grounds for removing the person who gave it (see [people.md](people.md)). A business that does will capture nothing afterwards, because nobody will tell it anything.
4. Some knowledge is personal, or concerns other people. Privacy classes apply (see [security-and-privacy.md](security-and-privacy.md)), and holders MAY decline to record things about individuals.

## 6. Keeping it alive

1. Captured knowledge goes stale. Each entry SHOULD have an owner and a review date, and SHOULD be re-confirmed when the conditions it describes change.
2. Knowledge that only one person can confirm remains a risk even when written. The register SHOULD show how many people can vouch for each critical entry.
3. Writing knowledge down does not replace the people who hold it. Judgment at the edge (see [evaluations.md](evaluations.md) §6) depends on people who still know why, and who go on learning what has not been written yet.

## 7. Measures

| Measure | Counter-measure |
|---|---|
| Share of critical knowledge that is written and approved | Share re-confirmed in the last year |
| Critical entries fewer than two people can vouch for | Time experienced staff spend on capture |
| Reasons recorded for rules and overrides | Agent errors traced to missing context |
