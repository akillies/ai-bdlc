# Contributing

| Status | Version | Date |
|:--|:--|:--|
| Policy | 0.8 | 15 December 2026 |

This project has one maintainer. Issues and proposals are read weekly. Questions about using the framework go to Discussions, where others can answer them too.

AI-BDLC is an open specification. Contributions are welcome from owners, operators, implementers, researchers and people who work alongside agents.

## Ways to contribute

| Contribution | How |
|---|---|
| A question, or a report that something is unclear or wrong | Open an issue |
| A correction to wording, a link or a fact | Open a pull request. Dated facts need a source |
| Field evidence: what happened when you applied a part of the framework | Open an issue labelled `evidence`. Results that contradict the framework are as useful as results that support it |
| A learning from your own practice that goes past the specification | Follow "Learnings from adopters flow upstream" below |
| A pack for a line of business, or a note for a sector or jurisdiction | Open a pull request under `kit/domains/` or `docs/guides/`, naming the jurisdiction, the date checked and the sources |
| A role pack, an evaluation set or a worked example | Open a pull request under `examples/` or `templates/`. Use fictional firms and data |
| A change to a normative requirement | Write an RFC (see below) |

## RFCs

A change to anything marked MUST, SHOULD or MAY, or to a part shared with AI-SDLC, goes through an RFC.

1. Copy [the RFC template](../rfcs/RFC-0000-template.md) to a new numbered file.
2. State the problem, the proposal, the alternatives considered, the effect on conformance, and the effect on [spec/ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) if any.
3. Open a pull request. Discussion happens there.
4. The maintainer accepts, asks for changes or declines, with reasons recorded on the pull request.

## Learnings from adopters flow upstream

A business that runs on AI-BDLC will find places where its practice has gone further than the specification. Those learnings belong here, so every adopter gets them. This is a standing process, not a favour.

1. **Notice it.** When your practice does something the specification does not ask for, or works around something it asks for, write one line: what you do, and which requirement it goes past.
2. **Keep the evidence.** Record what happened, with dates and counts where you have them, and say whether it is running practice or a design not yet measured. Keep your baseline from the day you adopted (RFC-0036).
3. **Make it generic.** Remove client names, personal data, figures you have not chosen to publish and your internal agent names (R-INT-6). Say "one adopter" unless your business has agreed to be named.
4. **File it.** A small learning is an issue labelled `evidence`. A change to a requirement is an RFC, in the template, with "What would show this was a mistake". A seat may draft either one; a person files it (R-INT-5).
5. **Close the loop.** The maintainer answers each learning on its issue or pull request within the weekly read: accepted, merged into an existing RFC, asked to change, or declined with a reason. The adopter records the answer in its own decision log, so it knows whether to keep its own version.

An adopter that is also a contributor still goes through the same steps. Its learnings are reviewed like anyone else's.

## Style

- Plain business English. A business owner with no technical background should be able to read the primer and the examples.
- State what a thing is. Avoid hype, filler and jargon.
- Canadian spelling (organization, authorize, licence as a noun, judgment, catalogue).
- Normative statements use MUST, SHOULD and MAY.
- No real client, employer or personal data, anywhere.
- Name third-party products only where needed, with the date checked.

## Code

The kit uses the standard library only; a change that needs a dependency to run is declined. Before proposing a change to the kit:

```
python3 -m unittest discover kit/tests
ruff format kit && ruff check kit
```

`ruff` is a contributor's tool and is not needed to run the kit. Its settings are in `kit/ruff.toml`. A new module of the core imports only from modules beneath it ([architecture](../kit/ARCHITECTURE.md)).

## Conduct

Be direct about ideas and courteous to people. Critique the work and say what would improve it. Harassment and personal attacks are not accepted.

## Licence

By contributing you agree that your contribution is licensed under the Apache License 2.0, as the rest of the repository is, and you confirm that you have the right to submit it. You keep the copyright in what you contribute.

Do not submit confidential material, or anything belonging to a client or an employer that you are not free to share. Field evidence should be anonymized unless the business has agreed to be named.
